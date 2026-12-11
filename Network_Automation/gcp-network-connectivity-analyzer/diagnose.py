"""Single-target, authorized network connectivity diagnostics."""

import argparse
import http.client
import ipaddress
import json
import re
import socket
import ssl
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


def elapsed(start):
    # Monotonic clock: wall-clock adjustments cannot distort elapsed measurements.
    return round((time.monotonic() - start) * 1000, 2)


def resolve(host, port):
    # OS resolver respects local DNS configuration, hosts files and caches.
    # SOCK_STREAM limits results to TCP; preserve IPv4/IPv6 socket addresses.
    results = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    return list(
        dict.fromkeys((family, address) for family, _, _, _, address in results)
    )


def connect(family, address, timeout):
    # TCP connect performs a three-way handshake; no application payload is sent.
    sock = socket.socket(family, socket.SOCK_STREAM)
    try:
        sock.settimeout(timeout)
        sock.connect(address)
        return sock
    except BaseException:
        sock.close()
        raise


def error_kind(exc):
    # Avoid printing raw exception text or inferring firewall drops from a timeout.
    if isinstance(exc, ssl.SSLCertVerificationError):
        return "Certificate verification failed"
    if isinstance(exc, TimeoutError):
        return "Operation timed out"
    if isinstance(exc, ConnectionRefusedError):
        return "Connection refused"
    if isinstance(exc, socket.gaierror):
        return "Name resolution failed"
    return type(exc).__name__


def expiry_days(cert):
    # Certificate expiry is UTC; fractional days ensure the threshold is precise.
    return round((ssl.cert_time_to_seconds(cert["notAfter"]) - time.time()) / 86400, 2)


def http_head(sock, host, port, mode):
    # Reuse the exact TCP/TLS connection tested above. Preserve virtual-host
    # routing with the original Host value; never redirect to another target.
    authority = f"[{host}]" if ":" in host else host
    if port != (443 if mode == "https" else 80):
        authority += f":{port}"
    request = f"HEAD / HTTP/1.1\r\nHost: {authority}\r\nConnection: close\r\nUser-Agent: network-diagnostics/1.0\r\n\r\n"
    sock.sendall(request.encode("ascii"))
    # Standard-library parser reads response headers, not the response body.
    with http.client.HTTPResponse(sock, method="HEAD") as response:
        response.begin()
        return response.status


def analyze(
    host,
    port,
    mode,
    timeout=5,
    warn_days=30,
    resolver=resolve,
    connector=connect,
    context_factory=ssl.create_default_context,
    http_probe=http_head,
):
    """Run layered checks; injected functions let tests run without network access."""
    report = {
        "schema_version": 1,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "target": host,
        "port": port,
        "mode": mode,
        "demo": False,
        "findings": [],
    }

    def add(stage, status, detail, address=None, duration_ms=None, next_step=""):
        report["findings"].append(
            dict(
                stage=stage,
                status=status,
                detail=detail,
                address=address,
                duration_ms=duration_ms,
                next_step=next_step,
            )
        )

    def finish():
        report["summary"] = {
            s: sum(f["status"] == s for f in report["findings"])
            for s in ("PASS", "WARN", "FAIL", "SKIP")
        }
        return report

    # Stage 1: resolve the destination once. Test each unique address (max eight)
    # so IPv4/IPv6 or load-balancer differences are not hidden by fallback.
    start = time.monotonic()
    try:
        addresses = resolver(host, port)
        if not addresses:
            raise socket.gaierror("No addresses")
    except OSError as exc:
        add(
            "DNS",
            "FAIL",
            error_kind(exc),
            duration_ms=elapsed(start),
            next_step="Check resolver, DNS records, search suffix and local hosts file.",
        )
        add("TCP", "SKIP", "No resolved address")
        if mode in ("tls", "https"):
            add("TLS", "SKIP", "No TCP connection")
        if mode in ("http", "https"):
            add("HTTP", "SKIP", "No connection")
        return finish()

    add(
        "DNS",
        "PASS",
        f"OS resolver returned {len(addresses)} address(es): "
        + ", ".join(a[0] for _, a in addresses),
        duration_ms=elapsed(start),
    )
    if len(addresses) > 8:
        add("DNS", "WARN", "Only the first eight addresses will be tested.")

    for family, address in addresses[:8]:
        ip = address[0]
        start = time.monotonic()
        try:
            sock = connector(family, address, timeout)
        except OSError as exc:
            add(
                "TCP",
                "FAIL",
                error_kind(exc),
                ip,
                elapsed(start),
                "Check route, return path, firewall, guest OS and listener.",
            )
            if mode in ("tls", "https"):
                add("TLS", "SKIP", "TCP failed", ip)
            if mode in ("http", "https"):
                add("HTTP", "SKIP", "TCP failed", ip)
            continue
        try:
            # Stage 2: record successful TCP setup and the actual local source IP.
            add(
                "TCP",
                "PASS",
                f"Connected from {sock.getsockname()[0]}",
                ip,
                elapsed(start),
            )
            if mode in ("tls", "https"):
                # Stage 3: validate certificate chain and hostname using system trust.
                # Passing the original hostname preserves SNI even on a resolved IP.
                start = time.monotonic()
                try:
                    context = context_factory()
                    context.set_alpn_protocols(
                        ["http/1.1"]
                    ) if mode == "https" else None
                    sock = context.wrap_socket(sock, server_hostname=host)
                    days = expiry_days(sock.getpeercert())
                    add(
                        "TLS",
                        "PASS",
                        f"Verified identity; protocol={sock.version()}",
                        ip,
                        elapsed(start),
                    )
                    add(
                        "CERT",
                        "WARN" if days <= warn_days else "PASS",
                        f"Leaf certificate expires in {days} days",
                        ip,
                        next_step="Coordinate certificate renewal."
                        if days <= warn_days
                        else "",
                    )
                except (OSError, ValueError, KeyError) as exc:
                    add(
                        "TLS",
                        "FAIL",
                        error_kind(exc),
                        ip,
                        elapsed(start),
                        "Check trusted CA chain, hostname, certificate dates and TLS configuration.",
                    )
                    if mode == "https":
                        add("HTTP", "SKIP", "TLS failed", ip)
                    continue
            if mode in ("http", "https"):
                # Stage 4: a HEAD response proves HTTP is answering, not that
                # the entire application is healthy. 3xx/4xx are not TCP failures.
                start = time.monotonic()
                try:
                    code = http_probe(sock, host, port, mode)
                    status = (
                        "PASS"
                        if 200 <= code < 300
                        else "WARN"
                        if 300 <= code < 500
                        else "FAIL"
                    )
                    add(
                        "HTTP",
                        status,
                        f"HEAD / returned HTTP {code}",
                        ip,
                        elapsed(start),
                        "Inspect redirect, authorization, method support or application logs."
                        if status != "PASS"
                        else "",
                    )
                except (OSError, http.client.HTTPException) as exc:
                    add(
                        "HTTP",
                        "FAIL",
                        error_kind(exc),
                        ip,
                        elapsed(start),
                        "Check application protocol, listener and proxy/backend health.",
                    )
        finally:
            # Always close the TCP or wrapped TLS socket, even on errors.
            sock.close()
    return finish()


def demo():
    # Synthetic sockets exercise the same diagnostic logic without opening a socket.
    class DemoSocket:
        def getsockname(self):
            return ("192.0.2.100", 54321)

        def close(self):
            pass

        def version(self):
            return "TLSv1.3"

        def getpeercert(self):
            return {
                "notAfter": time.strftime(
                    "%b %d %H:%M:%S %Y GMT", time.gmtime(time.time() + 12 * 86400)
                )
            }

    class DemoContext:
        def set_alpn_protocols(self, protocols):
            pass

        def wrap_socket(self, sock, server_hostname):
            return sock

    report = analyze(
        "app.example.test",
        443,
        "https",
        resolver=lambda h, p: [(socket.AF_INET, ("192.0.2.10", p))],
        connector=lambda *args: DemoSocket(),
        context_factory=DemoContext,
        http_probe=lambda *args: 200,
    )
    report["demo"] = True
    # Fake execution timings have no network meaning.
    for f in report["findings"]:
        f["duration_ms"] = None
    return report


def valid_host(value):
    # Accept only a hostname or IP literal, never a URL, path or header injection.
    try:
        return str(ipaddress.ip_address(value))
    except ValueError:
        try:
            value = value.encode("idna").decode("ascii")
        except UnicodeError:
            raise argparse.ArgumentTypeError("Invalid hostname") from None
        if len(value) <= 253 and all(
            re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", part)
            for part in value.rstrip(".").split(".")
        ):
            return value
        raise argparse.ArgumentTypeError("Provide a hostname or IP, not a URL")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--demo", action="store_true", help="Offline simulated HTTPS check"
    )
    parser.add_argument("--host", type=valid_host)
    parser.add_argument("--port", type=int)
    parser.add_argument(
        "--mode", choices=["tcp", "tls", "http", "https"], default="https"
    )
    parser.add_argument("--timeout", type=float, default=5)
    parser.add_argument("--warn-days", type=int, default=30)
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--output", type=Path, help="New JSON file; never overwrites")
    args = parser.parse_args(argv)
    if args.demo and (args.host or args.port is not None):
        parser.error("Demo does not accept live targets")
    if not args.demo and not args.host:
        parser.error("--host is required for live checks")
    port = (
        args.port
        if args.port is not None
        else {"tcp": None, "tls": 443, "http": 80, "https": 443}[args.mode]
    )
    if not args.demo and (port is None or not 1 <= port <= 65535):
        parser.error("Specify a port from 1 to 65535 (required in TCP mode)")
    if not 0.1 <= args.timeout <= 60 or not 0 <= args.warn_days <= 365:
        parser.error("Timeout must be 0.1-60 seconds; warn-days 0-365")
    report = (
        demo()
        if args.demo
        else analyze(args.host, port, args.mode, args.timeout, args.warn_days)
    )
    encoded = json.dumps(report, indent=2)
    if args.output:
        try:
            with args.output.open("x", encoding="utf-8") as file:
                file.write(encoded + "\n")
        except OSError:
            print("Cannot create report; choose a new writable path.", file=sys.stderr)
            return 2
    if args.format == "json":
        print(encoded)
    else:
        print(
            f"{'OFFLINE DEMO | ' if report['demo'] else ''}Target: {report['target']}:{report['port']}"
        )
        for f in report["findings"]:
            timing = f" ({f['duration_ms']} ms)" if f["duration_ms"] is not None else ""
            print(
                f"[{f['status']}] {f['stage']} {f['address'] or ''}: {f['detail']}{timing}"
            )
            if f["next_step"]:
                print(f"  Next: {f['next_step']}")
        print("Summary:", report["summary"])
    return 2 if report["summary"]["FAIL"] else 1 if report["summary"]["WARN"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
