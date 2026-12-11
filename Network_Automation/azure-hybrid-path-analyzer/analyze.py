"""Offline Azure/GCP/on-premises effective-route snapshot analyzer."""

import argparse
import ipaddress
import itertools
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def select_route(routes, destination):
    # Given already-normalized active forwarding routes, longest prefix wins.
    # Equal-length different next hops are ambiguous (possible ECMP); never guess.
    ip = ipaddress.ip_address(destination)
    matches = []
    for route in routes:
        prefix = ipaddress.ip_network(route["prefix"])
        if route.get("active", True) and prefix.version == ip.version and ip in prefix:
            matches.append((prefix.prefixlen, route))
    if not matches:
        return []
    longest = max(length for length, _ in matches)
    return [r for length, r in matches if length == longest]


def trace(topology, start, destination):
    # A node is a logical forwarding decision point, not necessarily a physical
    # router. Follow known next hops; stop on ambiguity, loops or missing evidence.
    nodes = topology["nodes"]
    path, decisions = [], []
    current = start
    while current not in path:
        if current not in nodes:
            return dict(
                status="UNKNOWN",
                path=path,
                decisions=decisions,
                reason="Unknown next hop",
            )
        path.append(current)
        node = nodes[current]
        choices = select_route(node["routes"], destination)
        if not choices:
            return dict(
                status="FAIL",
                path=path,
                decisions=decisions,
                reason="No active matching route",
            )
        hops = {r["next"] for r in choices}
        if len(hops) != 1:
            return dict(
                status="UNKNOWN",
                path=path,
                decisions=decisions,
                reason="Equal-prefix next hops; ECMP or unresolved selection",
            )
        route = choices[0]
        hop = route["next"]
        decisions.append(
            dict(
                node=current,
                prefix=route["prefix"],
                next=hop,
                origin=route.get("origin", "unknown"),
            )
        )
        if hop == "drop":
            return dict(
                status="FAIL",
                path=path,
                decisions=decisions,
                reason="Explicit discard route",
            )
        if hop == "local":
            # Local delivery is accepted only if the IP belongs to that node.
            owned = any(
                ipaddress.ip_address(destination) in ipaddress.ip_network(p)
                for p in node.get("owned", [])
            )
            return dict(
                status="PASS" if owned else "UNKNOWN",
                path=path,
                decisions=decisions,
                reason="Destination subnet reached"
                if owned
                else "Local route ownership unverified",
            )
        # A modeled VPN adjacency must be established and encrypted. This is
        # snapshot evidence only, not cryptographic negotiation or a live probe.
        links = [l for l in topology["links"] if {l["a"], l["b"]} == {current, hop}]
        if len(links) != 1:
            return dict(
                status="UNKNOWN",
                path=path,
                decisions=decisions,
                reason="Missing or ambiguous link evidence",
            )
        link = links[0]
        if link["state"] != "up":
            return dict(
                status="FAIL",
                path=path,
                decisions=decisions,
                reason="Modeled link down",
            )
        if (
            nodes.get(hop, {}).get("domain") != node["domain"]
            and link.get("encrypted") is not True
        ):
            return dict(
                status="FAIL",
                path=path,
                decisions=decisions,
                reason="Cross-domain link lacks required encryption",
            )
        current = hop
    return dict(status="FAIL", path=path, decisions=decisions, reason="Routing loop")


def analyze(topology, baseline=None):
    # Separate the two directions: stateful firewalls must see both directions
    # according to the declared policy, even when both routes are valid.
    report = dict(
        schema_version=1,
        mode="offline",
        timestamp=datetime.now(timezone.utc).isoformat(),
        findings=[],
        flows=[],
    )

    def add(check, severity, detail):
        report["findings"].append(dict(check=check, severity=severity, detail=detail))

    networks = [
        (name, ipaddress.ip_network(prefix))
        for name, node in topology["nodes"].items()
        for prefix in node.get("owned", [])
    ]
    for (a, p), (b, q) in itertools.combinations(networks, 2):
        if a != b and p.version == q.version and p.overlaps(q):
            add(
                "overlap",
                "WARN",
                f"{a} {p} overlaps {b} {q}; verify intended address ownership",
            )

    for session in topology["bgp"]:
        # Compare received advertisements with exact permitted prefixes.
        # This intentionally flags unexpected more-specifics, including leaks.
        allowed = {str(ipaddress.ip_network(p)) for p in session["allowed_prefixes"]}
        received = {str(ipaddress.ip_network(p)) for p in session["received_prefixes"]}
        if session["state"] != "established":
            add("bgp", "FAIL", f"{session['name']}: snapshot session not established")
        for prefix in sorted(received - allowed):
            add(
                "route-leak",
                "WARN",
                f"{session['name']}: unexpected advertisement {prefix}",
            )
        for prefix in sorted(allowed - received):
            add(
                "missing-prefix",
                "WARN",
                f"{session['name']}: expected advertisement absent {prefix}",
            )

    for flow in topology["flows"]:
        source, destination = flow["source"], flow["destination"]
        for endpoint, node_name in (
            (source, flow["source_node"]),
            (destination, flow["destination_node"]),
        ):
            if not any(
                ipaddress.ip_address(endpoint) in ipaddress.ip_network(p)
                for p in topology["nodes"][node_name].get("owned", [])
            ):
                raise ValueError("Flow endpoint is not owned by its declared node")
        forward = trace(topology, flow["source_node"], destination)
        reverse = trace(topology, flow["destination_node"], source)
        report["flows"].append(
            dict(
                name=flow["name"],
                source=source,
                destination=destination,
                port=flow["port"],
                protocol=flow["protocol"],
                forward=forward,
                reverse=reverse,
            )
        )
        for direction, result in (("forward", forward), ("reverse", reverse)):
            if result["status"] != "PASS":
                add(
                    "path",
                    result["status"],
                    f"{flow['name']}: {direction}: {result['reason']}",
                )
        # A firewall policy requires explicit traversal on both directions.
        # Do not infer that all asymmetric routing breaks TCP.
        for firewall in flow["required_firewalls"]:
            if forward["status"] == reverse["status"] == "PASS":
                if firewall not in forward["path"] or firewall not in reverse["path"]:
                    add(
                        "firewall-traversal",
                        "FAIL",
                        f"{flow['name']}: {firewall} missing from one or both modeled directions",
                    )
            else:
                add(
                    "firewall-traversal",
                    "UNKNOWN",
                    f"{flow['name']}: cannot verify {firewall} on incomplete path",
                )

    if baseline is not None:
        # Compare normalized route tuples, not textual JSON formatting.
        def route_set(snapshot):
            return {
                (
                    node,
                    str(ipaddress.ip_network(r["prefix"])),
                    r["next"],
                    r.get("origin", "unknown"),
                )
                for node, data in snapshot["nodes"].items()
                for r in data["routes"]
                if r.get("active", True)
            }

        before, after = route_set(baseline), route_set(topology)
        for route in sorted(before - after):
            add("route-removed", "WARN", " | ".join(route))
        for route in sorted(after - before):
            add("route-added", "WARN", " | ".join(route))
    report["summary"] = {
        s: sum(f["severity"] == s for f in report["findings"])
        for s in ("FAIL", "WARN", "UNKNOWN")
    }
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    examples = Path(__file__).parent / "examples"
    try:
        path = examples / "current.json" if args.demo else args.input
        baseline = args.baseline or (examples / "baseline.json" if args.demo else None)
        report = analyze(
            json.loads(path.read_text(encoding="utf-8")),
            json.loads(baseline.read_text(encoding="utf-8")) if baseline else None,
        )
        encoded = json.dumps(report, indent=2)
        if args.output:
            with args.output.open("x", encoding="utf-8") as f:
                f.write(encoded + "\n")
    except (OSError, ValueError, KeyError, TypeError):
        print("Invalid snapshot or output path; see README.", file=sys.stderr)
        return 2
    if args.format == "json":
        print(encoded)
    else:
        for flow in report["flows"]:
            print(
                f"{flow['name']}: {flow['source']} -> {flow['destination']}:{flow['port']}"
            )
            for direction in ("forward", "reverse"):
                result = flow[direction]
                print(
                    f"  [{result['status']}] {direction}: {' -> '.join(result['path'])} ({result['reason']})"
                )
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['check']}: {f['detail']}")
        print("Summary:", report["summary"])
    return 2 if report["summary"]["UNKNOWN"] else 1 if report["findings"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
