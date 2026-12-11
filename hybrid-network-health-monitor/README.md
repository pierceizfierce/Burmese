# Hybrid Network Health Monitor

Python health correlation across Azure VPN Gateway, Google Cloud HA VPN/Cloud Router and an on-premises branch. Separate control-plane status from data-plane probe evidence and monitor redundant paths independently.

```text
      Azure VPN Gateway (ASN 65515)
         /          |         \
  primary       secondary     branch
   IPsec/BGP     IPsec/BGP    IPsec/BGP
       \           /           |
      GCP HA VPN / Cloud Router  On-prem router
      ASN 64514                  ASN 64520
```

Mock networks: Azure 10.20.0.0/16, GCP 10.30.0.0/16, branch 10.10.0.0/16. Peer addresses and named cloud resource variables are fully populated fictional examples in examples/config.json and cloud-config.example.json. No tunnels are provisioned.

## Offline demo

Python 3.11+, standard library only.
```shell
python monitor.py --demo
python monitor.py --demo --format json --output report.json --metrics report.prom
python -m unittest discover -s tests -v
```

Replay six one-minute samples: healthy, confirmed healthy, secondary VPN and BGP fail with 100% probe loss and branch latency/loss rises, faults confirmed, then recovery confirmed. The HA group is degraded, not a claimed outage, when only one member is critical. The supplied demo-metrics.prom captures the fault sample; normal CLI --metrics captures the last sample.

## Continuous/bounded monitoring

```shell
python monitor.py --watch current.json --config examples/config.json --poll-seconds 10 --iterations 60
```

An authorized external collector atomically updates the single current snapshot; each endpoint and probe retains its observation timestamp. Replay uses sample time; watch uses wall time and rejects stale/future observations. Missing or failed reads are UNKNOWN. Default max age 300s, latency 100ms, loss 2%, two distinct samples to confirm a transition. Duplicate/out-of-order timestamps do not count; unknown evidence clears pending confirmations and never signals recovery. Raw health is shown immediately, confirmed transitions are separate. Exit 2 for any unknown or invalid data, 1 for any fault/degradation, 0 otherwise. Historical samples do not represent current health.

## Optional real cloud collection

collect_cloud.py performs only documented status reads. It uses existing Azure CLI identity and Google Application Default Credentials (ADC), with explicit subscription/project and no hardcoded credentials. Install optional dependencies inside a virtual environment.

```shell
python -m pip install -r requirements-live.txt
```

Review and copy examples/cloud-config.example.json to an approved private config. Replace mock resource identities with authorized exact tunnel names, local/remote BGP IPs, subscription, resource group, project and region. Use an approved external file with fresh on-premises endpoint and client probe observations (examples/observations.example.json illustrates the shape). Never use simulated observations as real evidence.

```shell
python collect_cloud.py --live --config approved-cloud-config.json --observations approved-observations.json --output current.json
python monitor.py --watch current.json --config approved-cloud-config.json --iterations 1
```

The collector uses fixed HTTPS endpoints, a 5s connect/20s read timeout, no redirects or raw responses. Azure reads connection tunnelConnectionStatus and uses the documented getBgpPeerStatus POST status action (no configuration change). A 202 pending operation is UNKNOWN; no async polling is implemented. Match exact tunnel and local/remote BGP IP pair. GCP reads vpnTunnels.get status and routers.getRouterStatus for an exact peer and linked tunnel. Request only necessary fields. If some API reads fail, individual endpoint states become unknown. External on-premises endpoint and probe timestamps are not renewed by the cloud collector. The collector creates a new file; an external scheduler may safely rotate that snapshot into the watch path. No live collection was performed.

The example does not include on-premises device API or active probe implementation; consume normalized observations from an approved Cisco/NSX/monitoring system. Do not infer reachability from either gateway alone.

## Prometheus integration

The exported text file uses gauges: hybrid_path_state (0 healthy, 1 degraded, 2 critical, 3 unknown), hybrid_sample_timestamp_seconds (UTC epoch), hybrid_path_latency_ms and hybrid_path_loss_percent. The label is path. Missing numeric observations are omitted. Critical with partial unknown remains critical; report findings identify missing evidence. Use a controlled textfile exporter or approved metric ingestion bridge; no HTTP server is started. For continuous publication an external collector/runner rotates metrics files atomically. The companion Terraform Multi-Cloud Monitoring project renders matching alert rules and a Grafana dashboard.

## References

- [Azure VPN BGP status](https://learn.microsoft.com/rest/api/network-gateway/virtual-network-gateways/get-bgp-peer-status)
- [Azure connection health](https://learn.microsoft.com/en-us/rest/api/network-gateway/virtual-network-gateway-connections/get?view=rest-network-gateway-2025-05-01)
- [GCP VPN tunnel get](https://cloud.google.com/compute/docs/reference/rest/v1/vpnTunnels/get)
- [GCP router runtime status](https://cloud.google.com/compute/docs/reference/rest/v1/routers/getRouterStatus)
- [Prometheus text format](https://prometheus.io/docs/instrumenting/exposition_formats/)

15 offline unit tests passed, including mocked cloud API responses. No live connections, credentials, probe traffic or alert delivery tested.
