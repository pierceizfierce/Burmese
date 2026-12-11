# Security

Default demo is offline. Optional cloud collection requires explicit --live, a private approved configuration and existing least-privilege identity. Azure use Microsoft.Network/connections/read and Microsoft.Network/virtualNetworkGateways/getBgpPeerStatus/action scoped to necessary resources; verify provider registration and authorization details against Azure RBAC. The status POST is an operational read action; Reader alone may not permit it. GCP use compute.vpnTunnels.get and compute.routers.get with compute.readonly scope. Do not grant broad contributor or owner solely to monitor. Never use real service account keys or VPN PSKs in source.

Cloud responses can contain sensitive configuration including keys. Only project status fields, never print raw responses or exceptions. Requests use TLS verification, fixed public-cloud API hosts, no redirects; credential libraries handle authentication. No mutations, resets, routes, packet capture or automatic remediation. Restrict collector egress and scope; schedule reasonable frequency and backoff in production.

On-prem and probe observations must come from approved sources. Stale/missing telemetry is UNKNOWN, never a recovery event. Protect snapshots, metrics and reports against tampering and disclosure. Use authenticated monitoring ingestion and restrict Grafana/Prometheus access. Store reports in protected directories; avoid committing real config or credentials. Use approved external notification channels rather than embedding webhooks.

Mock tests do not prove live API behavior or actual failover. Verify in an authorized lab before production.
