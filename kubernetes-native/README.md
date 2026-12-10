# Native Kubernetes Python automation

Actual Kubernetes Python client API integrations for AKS, GKE and other conformant clusters.
The SDK is loaded lazily. Read/write scope is an explicitly supplied namespace and kubeconfig context.
Creation tools default to render; apply needs explicit confirmation. Use a Kubernetes client
release compatible with your cluster API version (the pinned client targets Kubernetes 1.34).

| Project | Goal |
|---|---|
| [Pod Creator](pod_creator/) | Create a constrained standalone Pod |
| [Deployment Manager](deployment_manager/) | Create and scale a rolling Deployment |
| [Service Manager](service_manager/) | Create an internal ClusterIP |
| [Connectivity Analyzer](service_connectivity_analyzer/) | Read a Service and its EndpointSlices |

## Offline tests

```bash
python -B -m unittest -v
python -m pod_creator --namespace atlas-demo --name web
python -m deployment_manager --namespace atlas-demo --name web --replicas 2
python -m service_manager --namespace atlas-demo --name web --selector web
```

The mock tool calls and manifest tests do not need cloud credentials or a Kubernetes cluster.
Install the pinned SDK into a local virtual environment outside the NAS for native use.
The example Roles are namespace-scoped and must be reviewed/bound separately.
Official API reference: https://github.com/kubernetes-client/python

## Batch 2 â€” Cloud networking and Kubernetes operations

| Project | Purpose |
|---|---|
| [Namespace Manager](./namespace_manager/) | Create/read restricted namespace |
| [Node Health Monitor](./node_health_monitor/) | Read node readiness and pressure |
| [CrashLoop Diagnostics](./crashloop_diagnostics/) | Inspect container states and event reasons |

Run all tests with `python -B -m unittest -v` from kubernetes-native (pinned SDK recommended).

## Batch 3 â€” Ingress, service paths, observability and operations

| Project | Purpose |
|---|---|
| [DNS Analyzer](./dns_analyzer/) | CoreDNS, EndpointSlice and optional resolver probes |
| [Network Policy Analyzer](./network_policy_analyzer/) | Model ingress/egress policy intent |
| [Ingress Diagnostics](./ingress_diagnostics/) | Correlate Ingress, Service ports and EndpointSlices |

Batch 3 DNS probes require pinned dnspython in addition to the SDK. The entire unittest suite is still the CI entry point.

## Batch 4 — Hybrid connectivity, diagnostics and operations

- [Resource Utilization Monitor](./resource_utilization_monitor/)
- [Deployment Rollback Manager](./deployment_rollback_manager/)

## Batch 6 — Cloud diagnostics and workload operations

- [Cluster Inventory Reporter](./cluster_inventory_reporter/)
