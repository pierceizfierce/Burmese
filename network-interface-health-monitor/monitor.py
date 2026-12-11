"""Analyze normalized IF-MIB counter snapshots; offline by default."""
import argparse
import json
import math
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

COUNTERS = ("in_octets", "out_octets", "in_errors", "out_errors", "in_discards", "out_discards")
VALID_STATES = {"up", "down", "testing", "unknown", "dormant", "not_present", "lower_layer_down"}


def timestamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Snapshot timestamp must have timezone")
    return dt.timestamp()


def number(value, minimum=0):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < minimum:
        raise ValueError("Invalid metric")
    return value


def index(snapshot):
    # Stable identity includes device and interface index. Interface names are
    # checked separately so re-used indexes do not generate misleading deltas.
    result = {}
    for row in snapshot["interfaces"]:
        key = (row["device"], int(row["ifindex"]))
        if key in result:
            raise ValueError("Duplicate interface identity")
        result[key] = row
    return result


def analyze(previous, current, utilization=80, errors=1, discards=10, max_gap=300):
    elapsed = timestamp(current["timestamp"]) - timestamp(previous["timestamp"])
    if elapsed <= 0:
        raise ValueError("Snapshots must be chronological")
    old, new = index(previous), index(current)
    reports = []
    for key in sorted(old.keys() | new.keys()):
        before, after = old.get(key), new.get(key)
        row = {"device": key[0], "ifindex": key[1], "name": (after or before)["name"],
               "metrics": {}, "findings": []}
        def add(status, code, detail):
            row["findings"].append({"status":status, "code":code, "detail":detail})
        if after is None:
            add("UNKNOWN", "MISSING", "Interface absent from current sample; verify collection and inventory.")
        else:
            admin, oper = after["admin"], after["oper"]
            if admin not in VALID_STATES or oper not in VALID_STATES:
                raise ValueError("Invalid interface state")
            if admin == "down":
                add("INFO", "ADMIN_DOWN", "Administratively disabled; expected state must be confirmed.")
            elif admin != "up" or oper == "unknown":
                add("UNKNOWN", "STATE_UNKNOWN", "Administrative or operational state is uncertain.")
            elif oper != "up":
                add("CRITICAL", "LINK_DOWN", "Admin up but operational state is not up; inspect physical/L2 path.")
            if before and before["name"] == after["name"] and before["oper"] != oper:
                add("WARN", "STATE_TRANSITION", "Operational state changed between snapshots; not a measured flap count.")
            # Do not calculate rates across an interface reinitialization, speed
            # change, counter discontinuity, missing baseline or excessive interval.
            if before is None:
                add("UNKNOWN", "NO_BASELINE", "No preceding sample for rate calculation.")
            elif elapsed > max_gap:
                add("UNKNOWN", "SAMPLE_GAP", "Interval exceeds configured maximum.")
            elif before["name"] != after["name"] or before["boot_id"] != after["boot_id"] or before["discontinuity"] != after["discontinuity"]:
                add("UNKNOWN", "COUNTER_RESET", "Identity, boot ID or counter discontinuity changed.")
            else:
                deltas = {}
                for field in COUNTERS:
                    a, b = before["counters"].get(field), after["counters"].get(field)
                    # Never guess whether a decrease was a wrap or a reset.
                    # High-capacity octets are Counter64; errors/discards may be Counter32.
                    if type(a) is not int or type(b) is not int or a < 0 or b < a:
                        add("UNKNOWN", "COUNTER_INVALID", f"{field}: missing, invalid or decreasing counter.")
                    else:
                        deltas[field] = b - a
                speed = number(after["speed_bps"])
                if speed == 0 or speed != before["speed_bps"]:
                    add("UNKNOWN", "SPEED_UNKNOWN", "Interface speed unavailable or changed.")
                else:
                    for direction in ("in", "out"):
                        field = direction + "_octets"
                        if field in deltas:
                            bps = deltas[field] * 8 / elapsed
                            pct = bps / speed * 100
                            row["metrics"][direction + "_bps"] = round(bps, 3)
                            if pct > 100:
                                add("UNKNOWN", "UTILIZATION_INVALID", "Computed utilization exceeds line speed; verify units, interval and counters.")
                            else:
                                row["metrics"][direction + "_utilization_pct"] = round(pct, 3)
                                if pct >= utilization:
                                    add("WARN", "HIGH_UTILIZATION", f"{direction} utilization {pct:.1f}% >= threshold.")
                for field in ("in_errors", "out_errors", "in_discards", "out_discards"):
                    if field in deltas:
                        rate = deltas[field] / elapsed
                        row["metrics"][field + "_per_second"] = round(rate, 3)
                        threshold = errors if "errors" in field else discards
                        if rate >= threshold:
                            add("WARN", "ERROR_RATE" if "errors" in field else "DISCARD_RATE",
                                f"{field}: {rate:.2f}/s >= threshold; inspect interface and queue counters.")
            if not row["findings"]:
                add("HEALTHY", "OK", "No configured threshold or state violation observed.")
        reports.append(row)
    if not reports:
        raise ValueError("No interface inventory in either sample")
    totals = {s:sum(f["status"] == s for r in reports for f in r["findings"])
              for s in ("HEALTHY","INFO","WARN","CRITICAL","UNKNOWN")}
    return {"timestamp":current["timestamp"],"interval_seconds":elapsed,"interfaces":reports,"summary":totals}


def emit(report, as_json):
    if as_json:
        print(json.dumps(report, indent=2))
    else:
        print(f'Interval: {report["interval_seconds"]:.0f}s | {report["timestamp"]}')
        for row in report["interfaces"]:
            for finding in row["findings"]:
                print(f'[{finding["status"]}] {row["device"]}/{row["name"]}: {finding["detail"]}')
        print("Summary:", report["summary"])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo",action="store_true")
    mode.add_argument("--input",type=Path,help="JSON array of chronological snapshots")
    mode.add_argument("--watch",type=Path,help="Poll a collector-owned JSON array")
    parser.add_argument("--poll-seconds",type=float,default=10)
    parser.add_argument("--iterations",type=int,default=3)
    parser.add_argument("--utilization",type=float,default=80)
    parser.add_argument("--errors",type=float,default=1)
    parser.add_argument("--discards",type=float,default=10)
    parser.add_argument("--max-gap",type=float,default=300)
    parser.add_argument("--format",choices=["text","json"],default="text")
    parser.add_argument("--output",type=Path,help="New JSON report file (one-shot only)")
    args = parser.parse_args(argv)
    if not (0 < args.utilization <= 100 and all(math.isfinite(x) and x > 0 for x in
            (args.errors,args.discards,args.max_gap,args.poll_seconds)) and 1 <= args.iterations <= 10000):
        parser.error("Invalid thresholds or polling settings")
    if args.watch and args.output:
        parser.error("--output is one-shot only")
    path = Path(__file__).parent/"examples/snapshots.json" if args.demo else args.input or args.watch
    reports, last = [], None
    try:
        for attempt in range(args.iterations if args.watch else 1):
            try:
                samples = json.loads(path.read_text(encoding="utf-8-sig"))
                if len(samples) < 2:
                    raise ValueError("Need two samples")
                if args.watch:
                    # Do not count the same collector sample twice. A stale
                    # file is unknown, not healthy even if the last state was up.
                    age = datetime.now(timezone.utc).timestamp() - timestamp(samples[-1]["timestamp"])
                    if age > args.max_gap or age < -5:
                        raise ValueError("Stale or future sample")
                    pairs = [(samples[-2],samples[-1])] if samples[-1]["timestamp"] != last else []
                else:
                    pairs = zip(samples,samples[1:])
                for before, after in pairs:
                    report = analyze(before,after,args.utilization,args.errors,args.discards,args.max_gap)
                    reports.append(report)
                    emit(report,args.format=="json")
                    last = after["timestamp"]
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                if not args.watch:
                    raise
                print("[UNKNOWN] Collection unavailable, stale or malformed.",file=sys.stderr)
                reports.append({"summary":{"UNKNOWN":1}})
            if args.watch and attempt+1 < args.iterations:
                time.sleep(args.poll_seconds)
        if args.output:
            with args.output.open("x",encoding="utf-8") as file:
                json.dump(reports,file,indent=2)
        if not reports or any(r["summary"].get("UNKNOWN") for r in reports):
            return 2
        return 1 if any(r["summary"].get("WARN") or r["summary"].get("CRITICAL") for r in reports) else 0
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        print("Invalid telemetry input or output path.",file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
