"""Read-only AWS ELBv2 and Azure Load Balancer evidence correlator."""

import argparse, json, math, sys
from datetime import datetime, timezone
from pathlib import Path


def epoch(value):
    d = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if d.tzinfo is None:
        raise ValueError("Timezone required")
    return d.timestamp()


def diagnose(data, max_age=300):
    findings = []

    def add(status, resource, detail):
        findings.append(dict(status=status, resource=resource, detail=detail))

    asof = epoch(data["as_of"])
    aws = data.get("aws")
    if aws is not None:
        # Listener inventory does not prove DNS, TLS or client reachability.
        ports = {x["Port"] for x in aws["listeners"]}
        for port in aws["expected_ports"]:
            add(
                "PASS" if port in ports else "FAIL",
                "aws-listener",
                f"Expected listener {port} "
                + ("present" if port in ports else "missing"),
            )
        groups = aws["target_groups"]
        if not groups:
            add("UNKNOWN", "aws-target-groups", "No groups returned")
        for group in groups:
            label = group["name"]
            if group.get("error") or not group.get("targets"):
                add("UNKNOWN", label, "Target health unavailable or empty")
                continue
            for target in group["targets"]:
                state = target.get("TargetHealth", {}).get("State")
                reason = target.get("TargetHealth", {}).get("Reason")
                # Only known reason codes are exposed, not arbitrary descriptions.
                hint = {
                    "Target.Timeout": "Check probe listener, security groups, routing and timeout",
                    "Target.ResponseCodeMismatch": "Check probe path, expected HTTP codes and application",
                    "Target.FailedHealthChecks": "Inspect probe, listener and backend logs",
                    "Target.NotInUse": "Check listener rules and enabled zones",
                }.get(reason, "Review target registration and probe evidence")
                status = (
                    "PASS"
                    if state == "healthy"
                    else "FAIL"
                    if state == "unhealthy"
                    else "WARN"
                    if state in ("initial", "draining", "unused")
                    else "UNKNOWN"
                )
                add(
                    status,
                    label + ":" + str(target["Target"]["Id"]),
                    "Target state="
                    + str(state)
                    + ("; " + hint if status != "PASS" else ""),
                )
    azure = data.get("azure")
    if azure is not None:
        # Compare exact expected metric dimension tuples. A series aggregated
        # across backends must not masquerade as per-backend health.
        expected = azure["expected_series"]
        metrics = [
            m
            for m in azure["metrics"]["value"]
            if m["name"]["value"] == "DipAvailability"
        ]
        series = [s for m in metrics for s in m.get("timeseries", [])]
        if not expected:
            add("UNKNOWN", "azure", "No expected backend inventory")
        for dimensions in expected:
            matches = []
            for s in series:
                actual = {
                    v["name"]["value"]: v["value"] for v in s.get("metadatavalues", [])
                }
                if actual == dimensions:
                    matches.append(s)
            label = (
                "azure-backend:"
                + dimensions["BackendIPAddress"]
                + ":"
                + dimensions["BackendPort"]
            )
            if len(matches) != 1:
                add("UNKNOWN", label, "Missing or ambiguous exact probe series")
                continue
            points = [
                p for p in matches[0].get("data", []) if p.get("average") is not None
            ]
            if not points:
                add("UNKNOWN", label, "No probe data")
                continue
            point = max(points, key=lambda p: epoch(p["timeStamp"]))
            age = asof - epoch(point["timeStamp"])
            value = point["average"]
            if (
                age < -5
                or age > max_age
                or isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or not 0 <= value <= 100
            ):
                add("UNKNOWN", label, "Stale or invalid probe metric")
                continue
            status = "FAIL" if value == 0 else "WARN" if value < 100 else "PASS"
            add(
                status,
                label,
                f"Observed probe success {value}% over metric sample; check probe port/path and NSG when degraded",
            )
    if not findings:
        add("UNKNOWN", "collection", "No supported load balancer evidence")
    return {
        "findings": findings,
        "summary": {
            s: sum(f["status"] == s for f in findings)
            for s in ("PASS", "WARN", "FAIL", "UNKNOWN")
        },
    }


def collect_aws(client, arn, expected_ports):
    # Explicit resource scope; pagination avoids silently missing groups/listeners.
    listeners = [
        x
        for p in client.get_paginator("describe_listeners").paginate(
            LoadBalancerArn=arn
        )
        for x in p["Listeners"]
    ]
    groups = []
    for page in client.get_paginator("describe_target_groups").paginate(
        LoadBalancerArn=arn
    ):
        for group in page["TargetGroups"]:
            try:
                health = client.describe_target_health(
                    TargetGroupArn=group["TargetGroupArn"]
                )["TargetHealthDescriptions"]
                groups.append(dict(name=group["TargetGroupName"], targets=health))
            except Exception:
                groups.append(dict(name=group["TargetGroupName"], error=True))
    return {
        "as_of": datetime.now(timezone.utc).isoformat(),
        "aws": {
            "listeners": listeners,
            "expected_ports": expected_ports,
            "target_groups": groups,
        },
    }


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--demo", action="store_true")
    g.add_argument("--input", type=Path)
    g.add_argument("--live-aws", action="store_true")
    p.add_argument("--profile")
    p.add_argument("--region")
    p.add_argument("--arn")
    p.add_argument("--expected-port", type=int, default=443)
    p.add_argument("--output", type=Path)
    a = p.parse_args(argv)
    try:
        if a.live_aws:
            if not (a.profile and a.region and a.arn and 1 <= a.expected_port <= 65535):
                p.error(
                    "Explicit profile, region, load balancer ARN and valid port required"
                )
            import boto3
            from botocore.config import Config

            session = boto3.Session(profile_name=a.profile, region_name=a.region)
            client = session.client(
                "elbv2",
                config=Config(
                    connect_timeout=5,
                    read_timeout=20,
                    retries={"max_attempts": 2, "mode": "standard"},
                ),
            )
            data = collect_aws(client, a.arn, [a.expected_port])
        else:
            path = Path(__file__).parent / "examples/demo.json" if a.demo else a.input
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        result = diagnose(data)
        if a.output:
            with a.output.open("x", encoding="utf-8") as f:
                json.dump(result, f, indent=2)
        for row in result["findings"]:
            print(f"[{row['status']}] {row['resource']}: {row['detail']}")
        return (
            2
            if result["summary"]["UNKNOWN"]
            else 1
            if result["summary"]["WARN"] or result["summary"]["FAIL"]
            else 0
        )
    except Exception:
        print(
            "Collection, input or report failed; verify credentials, permissions and input.",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
