"""Correlate normalized VPN/BGP and path probes across Azure, GCP and on-premises."""
import argparse
import json
import math
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

STATE = {"HEALTHY":0,"DEGRADED":1,"CRITICAL":2,"UNKNOWN":3}


def epoch(value):
    dt = datetime.fromisoformat(value.replace("Z","+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Timezone required")
    return dt.timestamp()


def numeric(value, maximum=None):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value < 0 or (maximum is not None and value > maximum):
        raise ValueError("Invalid measurement")
    return value


def by_id(rows):
    result={}
    for row in rows:
        if row["id"] in result:
            raise ValueError("Duplicate telemetry ID")
        result[row["id"]]=row
    return result


def evaluate(config,snapshot,now=None):
    # In replay, evaluate at the sample timestamp; in watch mode use wall time.
    stamp=epoch(snapshot["timestamp"])
    now=stamp if now is None else now
    stale=now-stamp > config["max_age_seconds"] or stamp-now > 5
    observed=by_id(snapshot["paths"])
    expected=by_id(config["paths"])
    paths=[]
    for name, definition in expected.items():
        entry=observed.get(name)
        item={"id":name,"domains":definition["domains"],"findings":[],"metrics":{}}
        def add(status,message):
            item["findings"].append({"status":status,"detail":message})
        if stale or entry is None:
            add("UNKNOWN","Snapshot is stale/future or expected path is missing.")
        else:
            # VPN and BGP are separate control-plane signals. Collectors supply
            # fresh per-endpoint states; one vendor's 'up' is not end-to-end proof.
            endpoints=entry.get("endpoints",{})
            for side in definition["endpoints"]:
                side_data=endpoints.get(side)
                if not side_data:
                    add("UNKNOWN",f"Expected endpoint {side} has no telemetry.")
                    continue
                try:
                    age=now-epoch(side_data["timestamp"])
                    if age > config["max_age_seconds"] or age < -5:
                        add("UNKNOWN",f"{side}: stale or future endpoint evidence.")
                        continue
                    for field, good, bad in (("vpn","up","down"),("bgp","established","down")):
                        state=side_data.get(field)
                        if state==bad:
                            add("CRITICAL",f"{side}: {field.upper()} down.")
                        elif state!=good:
                            add("UNKNOWN",f"{side}: {field.upper()} status unavailable.")
                except (ValueError,TypeError,KeyError,AttributeError):
                    add("UNKNOWN",f"{side}: malformed endpoint timestamp.")
            # Probe results represent separately authorized observations from a
            # client vantage point; this monitor never generates probe traffic.
            probe=entry.get("probe")
            try:
                age=now-epoch(probe["timestamp"])
                if age > config["max_age_seconds"] or age < -5:
                    raise ValueError("Stale probe")
                loss=numeric(probe["loss_percent"],100)
                item["metrics"]["loss_percent"]=loss
                if loss==100:
                    add("CRITICAL","Probe reported complete loss; validate path and responder.")
                elif loss>=config["loss_warn_percent"]:
                    add("DEGRADED","Probe packet loss above threshold.")
                if loss<100:
                    latency=numeric(probe["latency_ms"])
                    item["metrics"]["latency_ms"]=latency
                    if latency>=config["latency_warn_ms"]:
                        add("DEGRADED","Probe round-trip latency above threshold.")
            except (TypeError,ValueError,KeyError,AttributeError):
                add("UNKNOWN","Fresh, valid probe evidence unavailable.")
        # Known failures take precedence; preserve UNKNOWN in findings to avoid
        # interpreting incomplete evidence as healthy/recovered.
        statuses={f["status"] for f in item["findings"]}
        item["status"]=next((s for s in ("CRITICAL","UNKNOWN","DEGRADED") if s in statuses),"HEALTHY")
        paths.append(item)
    if not paths:
        raise ValueError("Expected inventory empty")
    groups=[]
    for group in config["redundancy_groups"]:
        if not group["paths"] or len(set(group["paths"]))!=len(group["paths"]):
            raise ValueError("Invalid redundancy group")
        members=[next(p for p in paths if p["id"]==name) for name in group["paths"]]
        counts={s:sum(p["status"]==s for p in members) for s in STATE}
        # A partially failed redundant group is degraded, not an outage claim.
        status=("CRITICAL" if counts["CRITICAL"]==len(members) else
                "UNKNOWN" if counts["UNKNOWN"] else
                "HEALTHY" if counts["HEALTHY"]==len(members) else "DEGRADED")
        groups.append({"id":group["id"],"status":status,"members":counts})
    return {"timestamp":snapshot["timestamp"],"sample_epoch":stamp,"paths":paths,"groups":groups}


class Debouncer:
    """Confirm transitions after N distinct observations; reset on unknown evidence."""
    def __init__(self, confirmations=2):
        self.confirmations=confirmations
        self.confirmed={}
        self.pending={}
        self.last_stamp=None

    def update(self,report):
        # Clear pending confirmations on missing evidence even for a repeated sample.
        for row in report["paths"]:
            if any(f["status"]=="UNKNOWN" for f in row["findings"]):
                self.pending.pop(row["id"],None)
        if all(any(f["status"]=="UNKNOWN" for f in row["findings"]) for row in report["paths"]):
            return []
        stamp=report["sample_epoch"]
        if self.last_stamp is not None and stamp<=self.last_stamp:
            return []
        self.last_stamp=stamp
        events=[]
        for row in report["paths"]:
            key,status=row["id"],row["status"]
            if any(f["status"]=="UNKNOWN" for f in row["findings"]):
                self.pending.pop(key,None)
                continue  # incomplete observations never trigger recovery
            if self.confirmed.get(key)==status:
                self.pending.pop(key,None)
                continue
            prior,count=self.pending.get(key,(None,0))
            count=count+1 if prior==status else 1
            self.pending[key]=(status,count)
            if count>=self.confirmations:
                previous=self.confirmed.get(key,"UNCONFIRMED")
                self.confirmed[key]=status
                self.pending.pop(key,None)
                events.append({"path":key,"from":previous,"to":status})
        return events


def escape(value):
    return str(value).replace("\\","\\\\").replace("\n","\\n").replace('"','\\"')


def prometheus(report):
    # Prometheus text exposition gauges; unknown status is explicitly 3.
    lines=[]
    for metric in ("state","sample_timestamp_seconds","latency_ms","loss_percent"):
        name = "hybrid_sample_timestamp_seconds" if metric == "sample_timestamp_seconds" else "hybrid_path_" + metric
        lines.append("# TYPE "+name+" gauge")
        for path in report["paths"]:
            label='path="'+escape(path["id"])+'"'
            value = (STATE[path["status"]] if metric=="state" else
                     report["sample_epoch"] if metric=="sample_timestamp_seconds" else path["metrics"].get(metric))
            if value is not None:
                lines.append(f'{name}{{{label}}} {value}')
    return "\n".join(lines)+"\n"


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo",action="store_true")
    group.add_argument("--input",type=Path,help="Replay JSON array of snapshots")
    group.add_argument("--watch",type=Path,help="Poll current JSON snapshot file")
    parser.add_argument("--config",type=Path)
    parser.add_argument("--poll-seconds",type=float,default=10)
    parser.add_argument("--iterations",type=int,default=3)
    parser.add_argument("--format",choices=["text","json"],default="text")
    parser.add_argument("--output",type=Path,help="New JSON report file")
    parser.add_argument("--metrics",type=Path,help="New Prometheus text file for final sample")
    args=parser.parse_args(argv)
    if not (math.isfinite(args.poll_seconds) and args.poll_seconds>0 and 1<=args.iterations<=10000):
        parser.error("Invalid poll settings")
    base=Path(__file__).parent/"examples"
    try:
        config=json.loads((args.config or base/"config.json").read_text(encoding="utf-8-sig"))
        for key in ("max_age_seconds","latency_warn_ms","loss_warn_percent","confirmations"):
            if numeric(config[key])<=0:
                raise ValueError("Invalid threshold")
        if type(config["confirmations"]) is not int or config["loss_warn_percent"]>100:
            raise ValueError("Invalid confirmations or loss threshold")
        tracker=Debouncer(config["confirmations"])
        reports=[]
        if args.watch:
            snapshots=None
            count=args.iterations
        else:
            snapshots=json.loads((base/"snapshots.json" if args.demo else args.input).read_text(encoding="utf-8-sig"))
            count=len(snapshots)
        for i in range(count):
            try:
                snapshot=json.loads(args.watch.read_text(encoding="utf-8-sig")) if args.watch else snapshots[i]
                report=evaluate(config,snapshot,datetime.now(timezone.utc).timestamp() if args.watch else None)
            except (OSError,ValueError,KeyError,TypeError,AttributeError,StopIteration):
                if not args.watch:
                    raise
                # A collector failure is represented as missing data for every expected path.
                report=evaluate(config,{"timestamp":datetime.now(timezone.utc).isoformat(),"paths":[]})
            report["events"]=tracker.update(report)
            reports.append(report)
            if args.format=="json":
                print(json.dumps(report,indent=2))
            else:
                print(report["timestamp"])
                for row in report["paths"]:
                    print(f'[{row["status"]}] {row["id"]}: '+"; ".join(f["detail"] for f in row["findings"]))
                for group_row in report["groups"]:
                    print(f'[{group_row["status"]}] redundancy {group_row["id"]}')
                for event in report["events"]:
                    print(f'  TRANSITION {event["path"]}: {event["from"]} -> {event["to"]}')
            if args.watch and i+1<count:
                time.sleep(args.poll_seconds)
        if not reports:
            raise ValueError("No samples")
        if args.output:
            with args.output.open("x",encoding="utf-8") as f: json.dump(reports,f,indent=2)
        if args.metrics:
            with args.metrics.open("x",encoding="utf-8") as f: f.write(prometheus(reports[-1]))
        if any(f["status"]=="UNKNOWN" for r in reports for p in r["paths"] for f in p["findings"]):
            return 2
        return 1 if any(p["status"]!="HEALTHY" for r in reports for p in r["paths"]) else 0
    except (OSError,ValueError,KeyError,TypeError,AttributeError,StopIteration):
        print("Invalid configuration, telemetry or output path.",file=sys.stderr)
        return 2


if __name__=="__main__":
    raise SystemExit(main())


