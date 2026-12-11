"""Read-only GCP network configuration auditor and offline portfolio demo."""

import argparse
import ipaddress
import itertools
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

# Global resources use a simple list; regional/zonal resources use aggregatedList.
RESOURCES = {
    "networks": False,
    "subnetworks": True,
    "firewalls": False,
    "routes": False,
    "instances": True,
    "routers": True,
}


def collect_resource(session, project, kind):
    """Fetch all pages from a fixed Google API endpoint using GET only."""
    aggregated = RESOURCES[kind]
    suffix = f"aggregated/{kind}" if aggregated else f"global/{kind}"
    url = f"https://compute.googleapis.com/compute/v1/projects/{project}/{suffix}"
    params = {"returnPartialSuccess": "true"} if aggregated else {}
    items, problems, tokens = [], [], set()
    while True:
        response = session.get(url, params=params, timeout=30, allow_redirects=False)
        if response.status_code != 200:
            raise RuntimeError(f"HTTP {response.status_code}")
        page = response.json()
        # An aggregated list contains a dictionary keyed by region or zone.
        # NO_RESULTS is normal; any other scope warning means incomplete evidence.
        if aggregated:
            for scope, group in page.get("items", {}).items():
                items.extend(group.get(kind, []))
                warning = group.get("warning")
                if warning and warning.get("code") != "NO_RESULTS_ON_PAGE":
                    problems.append(scope)
        else:
            items.extend(page.get("items", []))
        warning = page.get("warning")
        if warning and warning.get("code") != "NO_RESULTS_ON_PAGE":
            problems.append("page warning")
        if page.get("unreachables"):
            problems.append("unreachable scopes")
        token = page.get("nextPageToken")
        if not token:
            return items, problems
        if token in tokens:
            raise RuntimeError("Repeated page token")
        tokens.add(token)
        params["pageToken"] = token


def collect_live(project):
    # ADC supports approved user/workload credentials; no embedded service account keys.
    import google.auth
    from google.auth.transport.requests import AuthorizedSession

    credentials, _ = google.auth.default(
        scopes=["https://www.googleapis.com/auth/compute.readonly"]
    )
    inventory, incomplete = {}, {}
    with AuthorizedSession(credentials) as session:
        for kind in RESOURCES:
            try:
                inventory[kind], problems = collect_resource(session, project, kind)
                if problems:
                    incomplete[kind] = "Some scopes could not be inventoried."
            except Exception:
                # Do not print raw exceptions or response bodies that could reveal secrets.
                inventory[kind] = []
                incomplete[kind] = (
                    "API collection failed; check IAM, API availability and connectivity."
                )
    return inventory, incomplete


def reference(value):
    # Normalize full SelfLink URLs to comparable project-relative resource paths.
    return (
        value.split("/projects/", 1)[-1]
        if "/projects/" in value
        else value.removeprefix("projects/")
    )


def resource_id(item):
    return reference(item.get("selfLink") or item.get("name", "<unnamed>"))


def covers_port(rule, port):
    # In GCP, an omitted TCP port list means all ports; 'all' includes TCP.
    protocol = str(rule.get("IPProtocol", "")).lower()
    if protocol == "all":
        return True
    if protocol not in ("tcp", "6"):
        return False
    if not rule.get("ports"):
        return True
    for value in rule["ports"]:
        bounds = str(value).split("-")
        if int(bounds[0]) <= port <= int(bounds[-1]):
            return True
    return False


def audit(inventory, project, incomplete=None, mode="offline"):
    """Evaluate configuration evidence without claiming effective reachability."""
    incomplete = dict(incomplete or {})
    report = dict(
        schema_version=1,
        timestamp=datetime.now(timezone.utc).isoformat(),
        project=project,
        mode=mode,
        findings=[],
        inventory={},
    )

    def add(check, severity, resource, evidence, recommendation=""):
        report["findings"].append(
            dict(
                check=check,
                severity=severity,
                resource=resource,
                evidence=evidence,
                recommendation=recommendation,
            )
        )

    # Missing data must never be interpreted as a clean audit.
    for kind in RESOURCES:
        if kind not in inventory:
            incomplete[kind] = "Missing inventory category."
        if kind in incomplete:
            add("collection", "UNKNOWN", kind, incomplete[kind])
        report["inventory"][kind] = []

    for network in inventory.get("networks", []):
        ident = resource_id(network)
        report["inventory"]["networks"].append(
            dict(id=ident, auto_create_subnetworks=network.get("autoCreateSubnetworks"))
        )
        if network.get("autoCreateSubnetworks"):
            add(
                "auto-mode",
                "LOW",
                ident,
                "Auto-mode VPC",
                "Review planned CIDRs before hybrid connectivity.",
            )

    # Collect primary and secondary IPv4/IPv6 CIDRs. Compare across DIFFERENT
    # VPCs: overlap is a potential interconnection conflict, not inherently wrong.
    ranges = []
    for subnet in inventory.get("subnetworks", []):
        ident = resource_id(subnet)
        network = reference(subnet.get("network", ""))
        cidrs = [
            subnet.get("ipCidrRange"),
            subnet.get("internalIpv6Prefix"),
            subnet.get("externalIpv6Prefix"),
        ]
        cidrs += [s.get("ipCidrRange") for s in subnet.get("secondaryIpRanges", [])]
        report["inventory"]["subnetworks"].append(
            dict(id=ident, network=network, cidrs=[c for c in cidrs if c])
        )
        for cidr in filter(None, cidrs):
            try:
                ranges.append(
                    (ident, network, ipaddress.ip_network(cidr, strict=False))
                )
            except ValueError:
                add("cidr", "UNKNOWN", ident, f"Invalid prefix: {cidr}")
        # This field describes only Compute-managed logging, not inherited
        # Network Management API flow log configurations.
        enabled = subnet.get("logConfig", {}).get(
            "enable", subnet.get("enableFlowLogs")
        )
        if enabled is not True:
            add(
                "flow-logs",
                "MEDIUM",
                ident,
                "Compute-managed subnet flow logging not indicated as enabled",
                "Check effective Network Management flow log configurations before enabling anything.",
            )

    for (a, net_a, prefix_a), (b, net_b, prefix_b) in itertools.combinations(ranges, 2):
        if (
            net_a
            and net_b
            and net_a != net_b
            and prefix_a.version == prefix_b.version
            and prefix_a.overlaps(prefix_b)
        ):
            add(
                "overlap",
                "MEDIUM",
                f"{a} / {b}",
                f"{prefix_a} overlaps {prefix_b} across VPCs",
                "Review address allocation before peering, VPN, migration or merging networks.",
            )

    for rule in inventory.get("firewalls", []):
        ident = resource_id(rule)
        report["inventory"]["firewalls"].append(
            dict(
                id=ident,
                network=reference(rule.get("network", "")),
                priority=rule.get("priority", 1000),
                direction=rule.get("direction", "INGRESS"),
                disabled=rule.get("disabled", False),
            )
        )
        # Ignore disabled rules, deny-only rules and egress. We assess candidate
        # ingress exposure, not precedence, targets, hierarchical policies or routing.
        if (
            rule.get("disabled")
            or rule.get("direction", "INGRESS") != "INGRESS"
            or not rule.get("allowed")
        ):
            continue
        sources = rule.get("sourceRanges", [])
        if (
            not sources
            and not rule.get("sourceTags")
            and not rule.get("sourceServiceAccounts")
        ):
            sources = [
                "0.0.0.0/0"
            ]  # documented default for unspecified ingress sources
        public = []
        for value in sources:
            try:
                if ipaddress.ip_network(value, strict=False).prefixlen == 0:
                    public.append(value)
            except ValueError:
                add("firewall", "UNKNOWN", ident, "Invalid source CIDR.")
        if not public:
            continue
        try:
            ports = [
                str(p)
                for p in (22, 3389)
                if any(covers_port(a, p) for a in rule["allowed"])
            ]
        except ValueError:
            add("firewall", "UNKNOWN", ident, "Invalid allowed port range.")
            continue
        if ports:
            add(
                "public-management",
                "HIGH",
                ident,
                f"Any-source {', '.join(public)} ALLOW can match TCP {', '.join(ports)}",
                "Verify effective rules and target scope; restrict management access to approved sources.",
            )
        if any(str(a.get("IPProtocol", "")).lower() == "all" for a in rule["allowed"]):
            add(
                "public-all",
                "HIGH",
                ident,
                "Any-source all-protocol ALLOW",
                "Review necessity and effective policy.",
            )

    for route in inventory.get("routes", []):
        # Inventory only: a default route is not automatically a security defect.
        hops = {k: v for k, v in route.items() if k.startswith("nextHop")}
        report["inventory"]["routes"].append(
            dict(
                id=resource_id(route),
                destination=route.get("destRange"),
                network=reference(route.get("network", "")),
                priority=route.get("priority"),
                next_hops=hops,
            )
        )

    for vm in inventory.get("instances", []):
        ident = resource_id(vm)
        # Look at every NIC, not just nic0; external IP does not prove inbound access.
        addresses = []
        for nic in vm.get("networkInterfaces", []):
            for config in nic.get("accessConfigs", []) + nic.get(
                "ipv6AccessConfigs", []
            ):
                addresses.extend(
                    v for v in (config.get("natIP"), config.get("externalIpv6")) if v
                )
        report["inventory"]["instances"].append(dict(id=ident, external_ips=addresses))
        if addresses:
            add(
                "external-ip",
                "MEDIUM",
                ident,
                f"Configured external addresses: {', '.join(addresses)}",
                "Verify business need and effective firewall; consider approved private access and Cloud NAT.",
            )

    for router in inventory.get("routers", []):
        # NAT configuration is inventory, not proof of translation or live BGP state.
        report["inventory"]["routers"].append(
            dict(
                id=resource_id(router),
                network=reference(router.get("network", "")),
                nat_configs=[
                    {
                        "name": n.get("name"),
                        "type": n.get("type"),
                        "source_subnet_mode": n.get("sourceSubnetworkIpRangesToNat"),
                    }
                    for n in router.get("nats", [])
                ],
            )
        )
    report["summary"] = {
        s: sum(f["severity"] == s for f in report["findings"])
        for s in ("HIGH", "MEDIUM", "LOW", "UNKNOWN")
    }
    report["complete"] = not incomplete and not report["summary"]["UNKNOWN"]
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true")
    group.add_argument("--input", type=Path, help="Offline normalized inventory JSON")
    group.add_argument(
        "--project", help="Explicit GCP project ID for live read-only API collection"
    )
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--output", type=Path, help="New JSON report; never overwrites")
    args = parser.parse_args(argv)
    try:
        if args.project:
            if not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]|[0-9]+", args.project):
                parser.error("Use a valid project ID or project number")
            inventory, incomplete = collect_live(args.project)
            report = audit(inventory, args.project, incomplete, "live")
        else:
            path = (
                Path(__file__).parent / "examples" / "demo-inventory.json"
                if args.demo
                else args.input
            )
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or not all(
                isinstance(v, list) and all(isinstance(x, dict) for x in v)
                for v in data.values()
            ):
                raise ValueError(
                    "Expected mapping of resource types to arrays of objects"
                )
            report = audit(
                data,
                "synthetic-demo" if args.demo else "offline-input",
                mode="demo" if args.demo else "offline",
            )
        encoded = json.dumps(report, indent=2)
        if args.output:
            with args.output.open("x", encoding="utf-8") as file:
                file.write(encoded + "\n")
    except Exception:
        print(
            "Audit could not complete. Check input, credentials, dependencies or output path.",
            file=sys.stderr,
        )
        return 2
    if args.format == "json":
        print(encoded)
    else:
        print(f"GCP audit: {report['project']} ({report['mode']})")
        for kind, items in report["inventory"].items():
            print(f"  {kind}: {len(items)} collected")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['check']}: {f['resource']} - {f['evidence']}")
            if f["recommendation"]:
                print(f"  Next: {f['recommendation']}")
        print("Summary:", report["summary"], "| Complete:", report["complete"])
    return 2 if not report["complete"] else 1 if report["findings"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
