# Security

Use only against endpoints you own or are authorized to test. Active TCP, TLS and HTTP traffic may generate logs, alerts, costs or side effects if a server implements HEAD incorrectly. The script does not scan port ranges, discover hosts or retry connections. It tests at most eight resolved socket addresses for one explicit host and port.

Use approved source hosts and respect monitoring and change-control procedures. DNS results may point to different systems; verify the destination and its resolved addresses are within your authorization. No credentials, cookies, authorization headers, proxies or redirects are used.

TLS verification is mandatory in TLS/HTTPS mode. Do not disable it to make a test pass; correct the hostname, certificate or trust configuration. Plain HTTP mode is only for authorized cleartext endpoints and carries no credentials.

Reports contain internal hostnames, IPs, source IPs and timing details. Store in an access-controlled directory and redact before sharing. The tool does not log raw exceptions, response headers, certificates or bodies. Output never overwrites an existing file. No telemetry or upload is included.

The analyzer cannot determine the root cause of a network fault from a single observation. Follow up with approved cloud/network logs, routing and firewall analysis.

Report security issues privately to the repository maintainer; avoid including confidential reports.
