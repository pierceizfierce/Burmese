"""Inspect FMC ACP rules using explicit scope, TLS and read-only API calls."""

import argparse, getpass, ipaddress, json, re, sys, uuid
from pathlib import Path
from urllib.parse import urlsplit


def audit(rules):
    findings = []

    def add(i, code, status, detail):
        findings.append(dict(rule_index=i, code=code, status=status, detail=detail))

    if not rules:
        add(None, "EMPTY", "UNKNOWN", "No access rules returned")
    for i, rule in enumerate(rules):
        if rule.get("enabled") is False:
            continue
        action = rule.get("action")
        if action not in ("ALLOW", "TRUST", "BLOCK", "BLOCK_RESET", "MONITOR"):
            add(i, "ACTION", "UNKNOWN", "Unsupported rule action")
            continue
        if action not in ("ALLOW", "TRUST"):
            continue
        source = rule.get("sourceNetworks") or {}
        ports = rule.get("destinationPorts") or {}
        # Expanded FMC rule fields may include literal values or object refs.
        # Do not treat an unresolved object reference as equivalent to ANY.
        literals = source.get("literals", [])
        if source.get("objects") or ports.get("objects"):
            add(
                i,
                "OBJECT_REFERENCE",
                "UNKNOWN",
                "Resolve network/port objects and groups before effective evaluation",
            )
        unrestricted = not source.get("objects") and not literals
        for literal in literals:
            try:
                if ipaddress.ip_network(literal["value"], strict=False).prefixlen == 0:
                    unrestricted = True
            except (ValueError, KeyError):
                add(i, "NETWORK_LITERAL", "UNKNOWN", "Unsupported network literal")
        if unrestricted:
            if not ports.get("objects") and not ports.get("literals"):
                add(
                    i,
                    "BROAD_ALLOW",
                    "HIGH",
                    "Allow/trust candidate has unrestricted source and destination ports",
                )
            else:
                add(
                    i,
                    "ANY_SOURCE",
                    "WARN",
                    "Unrestricted source; verify target zones, policy order and business need",
                )
        if not rule.get("logBegin") and not rule.get("logEnd"):
            add(i, "LOGGING", "WARN", "No begin/end connection logging indicated")
        if action == "TRUST":
            add(i, "TRUST", "WARN", "Trust action requires inspection-bypass review")
    return findings


def authority(value):
    u = urlsplit(value)
    if (
        u.scheme != "https"
        or not u.hostname
        or u.username
        or u.password
        or u.path not in ("", "/")
        or u.query
        or u.fragment
    ):
        raise ValueError("Use an HTTPS FMC authority only")
    return value.rstrip("/")


def page_list(session, base, path, verify=True):
    # Never follow server-provided next URLs with authentication headers.
    # Reconstruct same-origin requests using the documented offset/limit.
    output = []
    seen = set()
    offset = 0
    for _ in range(100):
        response = session.get(
            base + path,
            params={"expanded": "true", "limit": 100, "offset": offset},
            timeout=(5, 30),
            verify=verify,
            allow_redirects=False,
        )
        if response.status_code != 200:
            raise RuntimeError("Read failed")
        data = response.json()
        items = data.get("items", [])
        if not isinstance(items, list):
            raise ValueError("Invalid items")
        for item in items:
            ident = item["id"]
            if ident in seen:
                raise ValueError("Duplicate page item")
            seen.add(ident)
            output.append(item)
        paging = data.get("paging", {})
        if not paging.get("next"):
            if isinstance(paging.get("count"), int) and len(output) < paging["count"]:
                raise ValueError("Incomplete pagination")
            if not paging and len(items) >= 100:
                raise ValueError("Paging metadata absent")
            return output
        if not items:
            raise ValueError("Pagination stalled")
        offset += len(items)
    raise ValueError("Pagination bound exceeded")


def collect(session, base, domain, policy, username, password, verify=True):
    domain = str(uuid.UUID(domain))
    policy = str(uuid.UUID(policy))
    base = authority(base)
    if verify is False:
        raise ValueError("TLS verification required")
    # Auth POST creates an API session, not an FMC policy change.
    auth = session.post(
        base + "/api/fmc_platform/v1/auth/generatetoken",
        auth=(username, password),
        timeout=(5, 20),
        verify=verify,
        allow_redirects=False,
    )
    if auth.status_code not in (200, 204) or not auth.headers.get(
        "X-auth-access-token"
    ):
        raise RuntimeError("Authentication failed")
    session.headers.update(
        {
            "X-auth-access-token": auth.headers["X-auth-access-token"],
            "Accept": "application/json",
        }
    )
    root = f"/api/fmc_config/v1/domain/{domain}"
    rules = page_list(
        session, base, root + f"/policy/accesspolicies/{policy}/accessrules", verify
    )
    # Object inventory counts, not raw object payloads, are included in the report.
    inventory = {}
    for kind in ("networks", "hosts", "networkgroups"):
        try:
            inventory[kind] = len(
                page_list(session, base, root + "/object/" + kind, verify)
            )
        except Exception:
            inventory[kind] = None
    return rules, inventory


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--demo", action="store_true")
    g.add_argument("--input", type=Path)
    g.add_argument("--live", action="store_true")
    p.add_argument("--manager")
    p.add_argument("--domain")
    p.add_argument("--policy")
    p.add_argument("--username")
    p.add_argument("--ca-file", type=Path)
    p.add_argument("--output", type=Path)
    a = p.parse_args(argv)
    try:
        inventory = {}
        if a.live:
            if not all((a.manager, a.domain, a.policy, a.username)):
                p.error("Explicit manager/domain/policy/user required")
            import requests

            with requests.Session() as session:
                rules, inventory = collect(
                    session,
                    a.manager,
                    a.domain,
                    a.policy,
                    a.username,
                    getpass.getpass("FMC password: "),
                    str(a.ca_file) if a.ca_file else True,
                )
        else:
            path = (
                Path(__file__).parent / "examples/mock-acp.json" if a.demo else a.input
            )
            rules = json.loads(path.read_text(encoding="utf-8-sig"))["items"]
        findings = audit(rules)
        for key, value in inventory.items():
            if value is None:
                findings.append(
                    dict(
                        rule_index=None,
                        code="INVENTORY",
                        status="UNKNOWN",
                        detail="Object inventory incomplete: " + key,
                    )
                )
        report = {
            "rules_reviewed": len(rules),
            "inventory_counts": inventory,
            "findings": findings,
        }
        if a.output:
            with a.output.open("x", encoding="utf-8") as f:
                json.dump(report, f, indent=2)
        print(json.dumps(report, indent=2))
        return (
            2
            if any(x["status"] == "UNKNOWN" for x in findings)
            else 1
            if findings
            else 0
        )
    except Exception:
        print(
            "FMC authentication, collection or input failed; inspect authorized connectivity and permissions.",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
