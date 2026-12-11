"""Compare explicit DNS resolver views; live queries are opt-in."""

import argparse, ipaddress, json, math, re, sys, time
from pathlib import Path

TYPES = {"A", "AAAA", "CNAME", "PTR"}


def normalize(value, kind):
    if kind in ("A", "AAAA"):
        a = ipaddress.ip_address(value)
        if a.version != (4 if kind == "A" else 6):
            raise ValueError("Address family")
        return str(a)
    name = value.lower().rstrip(".")
    if (
        not name
        or len(name) > 253
        or not all(
            re.fullmatch(r"[a-z0-9_-]{1,63}", p.replace("-", "_"))
            for p in name.split(".")
        )
    ):
        raise ValueError("Invalid DNS name")
    return name + "."


def validate(config):
    if not 1 <= len(config["queries"]) <= 100:
        raise ValueError("Bound query count")
    for name, ip in config["resolvers"].items():
        ipaddress.ip_address(ip)
    ids = set()
    for q in config["queries"]:
        if (
            q["id"] in ids
            or q["resolver"] not in config["resolvers"]
            or q["type"] not in TYPES
        ):
            raise ValueError("Invalid query")
        ids.add(q["id"])
        normalize(q["name"], "CNAME")
        if not q["expected"]:
            raise ValueError("Expected answer required")
        for value in q["expected"]:
            normalize(value, q["type"])


def evaluate(config, reader):
    validate(config)
    rows = []
    for q in config["queries"]:
        try:
            response = reader(q, config["resolvers"][q["resolver"]])
            state = response["state"]
            timing = response.get("ms")
            if timing is not None and (
                isinstance(timing, bool)
                or not isinstance(timing, (int, float))
                or timing < 0
                or not math.isfinite(timing)
            ):
                raise ValueError("Invalid response time")
            if state != "NOERROR":
                status = "FAIL" if state in ("NXDOMAIN", "NODATA") else "UNKNOWN"
                detail = {
                    "NXDOMAIN": "Resolver reports name absent",
                    "NODATA": "No requested record type returned",
                    "TIMEOUT": "Resolver timed out; check route, firewall and service",
                    "SERVFAIL": "Resolver failure; inspect forwarding or DNSSEC",
                }.get(state, "Resolver evidence unavailable")
            else:
                actual = {normalize(x, q["type"]) for x in response["answers"]}
                expected = {normalize(x, q["type"]) for x in q["expected"]}
                status = "PASS" if actual == expected else "FAIL"
                detail = (
                    "Expected resolver view matches"
                    if status == "PASS"
                    else "Resolver view differs from approved expected answers"
                )
                if (
                    status == "PASS"
                    and response.get("ms") is not None
                    and response["ms"] >= config.get("warn_ms", 200)
                ):
                    status = "WARN"
                    detail = "Expected answer but query latency above threshold"
            rows.append(
                dict(
                    id=q["id"],
                    resolver=q["resolver"],
                    name=q["name"],
                    type=q["type"],
                    status=status,
                    detail=detail,
                    state=state,
                    answers=response.get("answers", []),
                    cname_chain=response.get("cname_chain", []),
                    ms=response.get("ms"),
                )
            )
        except Exception:
            rows.append(
                dict(
                    id=q["id"],
                    status="UNKNOWN",
                    detail="Malformed response or collection error",
                )
            )
    return rows


def live_reader(q, ip):
    # No operating-system/default/public resolver fallback. dnspython handles
    # DNS message parsing and TCP fallback when a UDP response is truncated.
    import dns.resolver
    import dns.exception
    import dns.rdatatype

    resolver = dns.resolver.Resolver(configure=False)
    resolver.nameservers = [ip]
    resolver.timeout = 2
    resolver.lifetime = 5
    start = time.monotonic()
    try:
        answer = resolver.resolve(
            normalize(q["name"], "CNAME"), q["type"], search=False
        )
        chain = [
            str(r.target)
            for rr in answer.response.answer
            if rr.rdtype == dns.rdatatype.CNAME
            for r in rr
        ]
        result = dict(
            state="NOERROR", answers=[r.to_text() for r in answer], cname_chain=chain
        )
    except dns.resolver.NXDOMAIN:
        result = dict(state="NXDOMAIN")
    except dns.resolver.NoAnswer:
        result = dict(state="NODATA")
    except dns.exception.Timeout:
        result = dict(state="TIMEOUT")
    except dns.resolver.NoNameservers:
        result = dict(state="RESOLVER_ERROR")
    result["ms"] = round((time.monotonic() - start) * 1000, 2)
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--demo", action="store_true")
    g.add_argument("--live", action="store_true")
    p.add_argument("--config", type=Path)
    p.add_argument("--output", type=Path)
    a = p.parse_args(argv)
    base = Path(__file__).parent / "examples"
    try:
        if a.live and not a.config:
            p.error("Live requires explicit approved config")
        config = json.loads(
            (a.config or base / "config.json").read_text(encoding="utf-8-sig")
        )
        if a.live:
            import dns.resolver

            reader = live_reader
        else:
            mock = json.loads((base / "responses.json").read_text(encoding="utf-8-sig"))
            reader = lambda q, ip: mock[q["id"]]
        rows = evaluate(config, reader)
        if a.output:
            with a.output.open("x", encoding="utf-8") as f:
                json.dump(rows, f, indent=2)
        for r in rows:
            print(f"[{r['status']}] {r['id']}: {r['detail']}")
        return (
            2
            if any(r["status"] == "UNKNOWN" for r in rows)
            else 1
            if any(r["status"] != "PASS" for r in rows)
            else 0
        )
    except (OSError, ValueError, KeyError, TypeError, ImportError):
        print("Invalid config, missing dependency or output failure.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
