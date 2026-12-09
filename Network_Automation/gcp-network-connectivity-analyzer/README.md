# GCP Network Connectivity Analyzer

A Python CLI that tests the actual application path from the machine running it to an authorized destination. Useful for GCP Compute Engine, on-premises, VPN-connected networks and load balancer frontends, as well as Azure and other clouds.

## Why build this if GCP already has Connectivity Tests?

Google Cloud Network Intelligence Center analyzes network configuration and supports live data-plane analysis for some paths. This project complements it by testing the operating system's actual name resolution, TCP handshake, TLS identity and HTTP response from the specific client vantage point. It neither replaces Google tooling nor claims to locate a failing router or firewall.

## Quick start

Python 3.11+; standard library only. No pip installation or GCP credentials required.

```shell
python diagnose.py --demo
python diagnose.py --demo --format json
python -m unittest discover -s tests -v
```

The demo uses reserved example addresses and simulated connections; it never opens a network socket. Its deliberate certificate expiry warning produces exit code 1.

## Live example (authorized destinations only)

Replace the example host with a destination you have permission to test.

```shell
python diagnose.py --host app.example.test --mode https --port 443
python diagnose.py --host app.example.test --mode tcp --port 22
python diagnose.py --host app.example.test --mode https --format json --output report.json
```

Run on an approved source VM or workstation to represent the affected path. No deployment, firewall changes or GCP IAM are required by the script itself. Access to a source VM is separate.

Options: --mode tcp/tls/http/https; --port (required for tcp; other defaults 443/80); --timeout 0.1-60 seconds; --warn-days 0-365 (default 30); --format text/json; --output new JSON file.

## How the code works

1. resolve(): OS name resolution with getaddrinfo. Results may originate from cache or hosts files, not necessarily a DNS query. IP literals are supported.
2. connect(): opens a TCP socket to each resolved address (up to eight). Timing is connect duration, not ICMP RTT or packet loss. A failed handshake can have multiple causes.
3. TLS: secure default trust store and hostname verification; preserves the original hostname for SNI. Checks leaf certificate expiry only after verification succeeds.
4. http_head(): sends a single HEAD / HTTP/1.1 request on the established connection, preserving Host. Does not follow redirects, read a response body or send credentials.
5. analyze(): orchestrates stages, skips dependent checks after failures, reports independent address results and guarantees sockets close.
6. main(): parses arguments and prints or saves the report. Each finding contains stage, status, address, detail, timing and suggested next step.

The comments in diagnose.py explain the networking logic and the Python implementation. Dependency injection lets the same rules run against synthetic sockets during tests.

## Interpretation

| Status | Meaning |
|---|---|
| PASS | This specific observation passed |
| WARN | Investigate (e.g. certificate near expiry, HTTP redirect or 403) |
| FAIL | Requested observation failed (e.g. TCP refused or HTTP 503) |
| SKIP | A prerequisite failed |

Exit status: 0 no warnings or failures; 1 warnings; 2 failures or invalid arguments/output errors. An HTTP 403 proves a response was received but does not prove the application is usable. A 405 may simply indicate HEAD is unsupported. A certificate warning is not a TCP failure. A timeout is not proof of firewall filtering.

## Scope and limits

- Direct TCP only, no HTTP proxy integration, ICMP, traceroute, UDP or packet capture.
- HTTP/1.1 HEAD on root path, not HTTP/2-only services or authenticated transactions.
- Per-socket operation timeout, not wall-clock deadline; OS name resolution and a slow stream of response headers can take longer.
- Up to eight unique resolved socket addresses, one connection per address, no repeated sampling. Partial failures remain visible.
- TLS uses system trust; no certificate validation bypass. Private CA environments must have approved trust configured. No explicit live revocation test.
- No route/firewall configuration inspection, bandwidth measurements or automated remediation.
- Reports are sensitive and must be reviewed before sharing.

## Troubleshooting on GCP

If TCP fails, inspect the source VM routing and guest firewall, relevant VPC firewall policies, destination listener and return path. Compare with Network Intelligence Center Connectivity Tests and approved logging. If TCP passes but TLS fails, inspect the certificate trust chain, hostname/SNI and listener TLS configuration. If HTTP returns 503, investigate application or load balancer backend health; no single status establishes root cause.

## Official references

- [Python socket](https://docs.python.org/3/library/socket.html)
- [Python ssl](https://docs.python.org/3/library/ssl.html)
- [Python http.client](https://docs.python.org/3/library/http.client.html)
- [Google Cloud Connectivity Tests overview](https://docs.cloud.google.com/network-intelligence-center/docs/connectivity-tests/concepts/overview)

## Validation

Offline unit tests and synthetic demo only; no external endpoint probed and no cloud resources deployed or published. The included example JSON is synthetic. GitHub Actions is provided for later use, not executed remotely.
