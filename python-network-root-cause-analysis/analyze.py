"""Build an incident timeline and rank evidence-backed hypotheses, never claim root cause."""

import argparse, json, sys
from datetime import datetime, timezone
from pathlib import Path

# Explicit hypothesis rules; scores are priority weights, not probabilities.
RULES = {
    "physical_or_underlay": {
        "support": {
            "link_down": 3,
            "interface_errors": 2,
            "bgp_down": 1,
            "probe_failed": 1,
        },
        "counter": {"link_up": 2},
        "next": "Check optic, CRC/drop counters, remote port and underlay reachability.",
    },
    "routing_or_vpn": {
        "support": {
            "bgp_down": 3,
            "route_missing": 3,
            "vpn_down": 2,
            "probe_failed": 1,
        },
        "counter": {"bgp_up": 1, "route_present": 2},
        "next": "Compare expected routes, BGP peers, tunnel status and return path.",
    },
    "security_policy": {
        "support": {"policy_change": 2, "firewall_deny": 3, "probe_failed": 1},
        "counter": {"firewall_allow": 2},
        "next": "Inspect exact flow, rule hit, NAT and approved policy diff.",
    },
    "dns": {
        "support": {"dns_failure": 3, "probe_failed": 1},
        "counter": {"dns_success": 3},
        "next": "Compare client resolver, records and forwarding path.",
    },
    "application": {
        "support": {"backend_unhealthy": 3, "http_503": 2, "tcp_success": 1},
        "counter": {"backend_healthy": 2},
        "next": "Check load balancer probe, listener and application logs.",
    },
}


def timestamp(value):
    t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError("Timezone required")
    return t.timestamp()


def analyze(data):
    start, end = timestamp(data["start"]), timestamp(data["end"])
    if end <= start:
        raise ValueError("Invalid incident window")
    allowed = set(data["path_ids"])
    if not allowed:
        raise ValueError("Empty path scope")
    ids = set()
    ordered = []
    for event in data["events"]:
        ident = event["id"]
        if ident in ids:
            raise ValueError("Duplicate evidence ID")
        ids.add(ident)
        when = timestamp(event["timestamp"])
        # Scope first: unrelated devices, paths and out-of-window events must not
        # contribute to ranking. Preserve explicit evidence IDs for review.
        if event["path"] in allowed and start <= when <= end:
            if not all(
                isinstance(event[k], str) and event[k]
                for k in ("id", "source", "signal", "path")
            ):
                raise ValueError("Invalid event")
            ordered.append((when, event))
    ordered.sort(key=lambda x: (x[0], x[1]["id"]))
    reports = []
    for path in sorted(allowed):
        events = [e for _, e in ordered if e["path"] == path]
        candidates = []
        first_failure = min(
            (
                timestamp(e["timestamp"])
                for e in events
                if e["signal"] == "probe_failed"
            ),
            default=float("inf"),
        )
        for name, rule in RULES.items():
            # Avoid artificially inflating score with repeated telemetry of
            # the same signal; use the first observation per signal.
            supports = {}
            counters = {}
            for e in events:
                signal = e["signal"]
                if (
                    signal == "policy_change"
                    and timestamp(e["timestamp"]) > first_failure
                ):
                    continue  # A later change cannot explain the earlier observed failure.
                if signal in rule["support"]:
                    supports.setdefault(signal, e["id"])
                if signal in rule["counter"]:
                    counters.setdefault(signal, e["id"])
            # A generic symptom alone never proposes a root-cause family.
            if not any(s not in ("probe_failed", "tcp_success") for s in supports):
                continue
            score = sum(rule["support"][s] for s in supports) - sum(
                rule["counter"][s] for s in counters
            )
            candidates.append(
                dict(
                    hypothesis=name,
                    priority_weight=score,
                    supporting_ids=list(supports.values()),
                    counter_observation_ids=list(counters.values()),
                    next_step=rule["next"],
                    status="UNCONFIRMED",
                )
            )
        candidates.sort(key=lambda x: (-x["priority_weight"], x["hypothesis"]))
        # Counter-observations may be recovery after the incident, not a true
        # contradiction. Review timestamps rather than claiming causation.
        reports.append(
            dict(
                path=path,
                timeline=[
                    {k: e[k] for k in ("id", "timestamp", "source", "signal")}
                    for e in events
                ],
                hypotheses=candidates,
                assessment="NEEDS_REVIEW" if candidates else "INSUFFICIENT_EVIDENCE",
            )
        )
    return {
        "incident": data["incident"],
        "paths": reports,
        "ignored_events": len(data["events"]) - len(ordered),
        "note": "Priority weights are triage heuristics, not confidence or root cause. Counter-observations may indicate recovery.",
    }


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--demo", action="store_true")
    g.add_argument("--input", type=Path)
    p.add_argument("--output", type=Path)
    a = p.parse_args(argv)
    try:
        path = Path(__file__).parent / "examples/incident.json" if a.demo else a.input
        if path.stat().st_size > 5_000_000:
            raise ValueError("Input too large")
        report = analyze(json.loads(path.read_text(encoding="utf-8-sig")))
        if a.output:
            with a.output.open("x", encoding="utf-8") as f:
                json.dump(report, f, indent=2)
        print(json.dumps(report, indent=2))
        return (
            2
            if any(p["assessment"] == "INSUFFICIENT_EVIDENCE" for p in report["paths"])
            else 1
        )
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        print("Insufficient or malformed incident evidence.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
