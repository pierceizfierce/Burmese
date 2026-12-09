# Interview study guide

## 60-second pitch

I built an active, client-side network diagnostic tool that tests the path from an actual source machine to an authorized destination. It follows DNS, TCP, TLS and HTTP in order and records separate observations for each resolved address. It preserves hostname verification and reports failures without inventing root causes. It complements GCP Network Intelligence Center rather than replacing it, because it shows what an application client sees. I designed the test interfaces so I can demonstrate it entirely offline.

## Explain the code in order

- Imports: socket provides OS networking, ssl handles verified TLS, http.client parses responses, argparse makes the CLI, json gives automation-friendly results.
- resolve uses getaddrinfo rather than just an IPv4 lookup; the returned family and socket address are used together.
- connect creates a socket, sets timeout and establishes the TCP session. Exceptions close the socket.
- elapsed uses a monotonic clock: the measurement is TCP setup time, not ICMP ping.
- analyze drives the checks, accumulates results and skips higher layers if lower-layer prerequisites fail.
- SSL context uses default trust and hostname verification. server_hostname preserves TLS SNI. The certificate expiry calculation compares UTC seconds.
- http_head uses the same connection; Host identifies a virtual host, and the response parser handles status lines and headers.
- demo injects fake sockets and resolver outputs so no network traffic is sent.
- main handles argument validation, JSON output and exit codes.

## Likely interview questions

**Why use the OS resolver instead of directly querying DNS?**
It reproduces client behavior, including hosts files, caching and local resolver policy. It is not proof of an authoritative DNS response.

**What does a TCP timeout tell you?**
The handshake did not complete within the configured timeout. Potential causes include routing, firewall drops, return path issues, guest networking or a server that is not responding. Investigate before declaring root cause.

**Connection refused versus timeout?**
Refusal often indicates a reachable stack rejected the connection, commonly because no listener exists; an intermediate device could also reject it. Timeout is ambiguous.

**How is GCP relevant?**
Run from an approved Compute Engine VM representing the affected client to test the real source path. Compare observations with VPC firewall rules, routes, load balancer logs and Connectivity Tests. This does not require project-wide inventory permissions.

**Why is DNS success not enough?**
An IP address can resolve while the path or listener fails. TLS and HTTP can fail even after TCP succeeds.

**What does SNI do?**
It allows a TLS server to select a certificate for the requested hostname when multiple services share an IP. Hostname verification independently ensures the presented identity matches.

**Does HTTP 403 mean no connectivity?**
No. A response demonstrates HTTP communication; authorization may be the issue. An HTTP 503 also proves a response, but indicates an unsuccessful application result.

**How would you improve this?**
Add approved private-CA configuration, configurable safe HEAD paths, bounded overall deadlines, per-address TLS detail and integration tests in a disposable lab. Keep configuration auditing separate.

## Demo

Run python diagnose.py --demo. Explain why the certificate warning does not indicate an outage today. Show JSON and unit tests. Be honest: mocks demonstrate diagnostic logic, not real GCP connectivity.
