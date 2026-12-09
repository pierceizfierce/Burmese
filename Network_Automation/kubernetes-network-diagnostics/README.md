# Kubernetes Network Diagnostics

A small Python command-line toolkit for investigating Kubernetes service connectivity on AKS and GKE without modifying the cluster. Designed as a cloud/network engineering portfolio project.

## Quick start (offline)

Python 3.11+; no packages, cluster or cloud account needed for the demo.

```shell
python diagnose.py --demo --namespace demo
python diagnose.py --demo --namespace demo --format json --output report-demo.json
python -m unittest discover -s tests -v
```

The synthetic demo intentionally returns exit code 1: the API pod is not ready and its service has no ready endpoint. The DNS objects and web service appear ready. This is not a real cluster.

## Live use

Prerequisites: a reachable Kubernetes API, a trusted kubeconfig, working provider authentication, TLS verification and authorized list permissions. For AKS, configure the organization-approved Azure identity and credential flow; for GKE, configure the approved Google identity and authentication plugin. The toolkit does not acquire cloud credentials or configure clusters.

Create a virtual environment and install the official SDK:
```shell
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
kubectl config get-contexts
python diagnose.py --context YOUR_CONTEXT --namespace YOUR_NAMESPACE --format json --output report.json
```

Use the exact context name, not a guessed cluster name. Optionally specify --kubeconfig PATH. Match the Python client major version to the Kubernetes server minor version using the official compatibility matrix; the dependency range targets recent clusters, not every AKS/GKE version. Verify cloud-specific auth and permissions before live use.

DNS defaults: kube-system namespace, kube-dns service, k8s-app=kube-dns pod label. Override using --dns-namespace, --dns-service and --dns-selector if the cluster uses another setup. Node-local DNS or other implementations may require different checks. --timeout sets the read timeout per request (connection timeout is five seconds); credential plugins and multiple API pages can increase total runtime.

## What it checks

| Check | API | Interpretation |
|---|---|---|
| Nodes | CoreV1Api.list_node | Ready condition, cluster scope |
| Pods | CoreV1Api.list_namespaced_pod | Running and Ready, with completed/terminating pods informational |
| Services | CoreV1Api.list_namespaced_service | Namespace-local Service inventory |
| Backends | DiscoveryV1Api.list_namespaced_endpoint_slice | Join slices by service-name label; count advertised ready, non-terminating endpoints |
| DNS | Same pod/service/slice calls in DNS namespace | DNS component and backend readiness, not query success |
| Policies | NetworkingV1Api.list_namespaced_network_policy | Names, selectors, types and rule counts; not an enforcement simulation |

ExternalName services are informational. Headless and selectorless services may have manually managed or intentionally absent slices; investigate warnings in context. Endpoint counts are entries rather than unique addresses (dual-stack or duplicate slices may inflate them). A missing endpoint ready condition is treated as ready per API semantics; terminating endpoints are excluded conservatively. publishNotReadyAddresses can override the readiness signal.

## Design

CLI -> explicit context client -> paginated read-only API adapter -> diagnostic rules -> structured findings -> text/JSON.

The adapter normalizes SDK objects to Kubernetes JSON field names. The rule engine accepts a fetch function, which makes it easy to test with synthetic data. Failed reads produce UNKNOWN rather than pretending resources are absent. Other independent checks continue. The list operations are separate observations, not an atomic snapshot.

Each report has schema version, UTC timestamp, context, namespace, findings and status totals. Findings include check, status, resource, evidence and next step. Exit codes: 0 = no warnings/unknowns, 1 = warnings, 2 = incomplete checks, initialization or argument/output failure. INFO is inventory, not a health assertion. Output files are created exclusively and existing files are never overwritten.

## Troubleshooting workflow

1. Check node readiness and scheduling before investigating higher layers.
2. Examine Pod Ready status and the Service's EndpointSlice membership.
3. If DNS objects are unhealthy, investigate DNS configuration and availability.
4. Review policy inventory on source and destination namespaces separately.
5. With follow-up authorization, validate actual DNS queries, application ports, CNI, cloud routes, NSGs/firewalls, NAT, load balancers and packet flow.

A PASS means only the observed object meets this rule. It does not prove network reachability. This tool does not exec, create probes, inspect secrets, retrieve logs, capture traffic, test DNS queries, evaluate effective policy, or remediate. It does not check host link errors or underlay routing. Missing policies do not imply an insecure or open network; other controls may apply.

## Permissions

See rbac/example.yaml for a human-reviewed Kubernetes-native RBAC template. Replace the identity and namespace placeholders; adjust DNS namespace if needed. The node list permission is cluster-wide; other permissions are namespace scoped. A platform administrator must map the actual authenticated identity and verify the provider's authorization model, including Azure RBAC for Kubernetes where enabled. Do not apply this example unchanged. No manifest has been deployed.

## Repository layout

- diagnose.py: CLI, API adapter, findings engine and offline demo
- tests/: unit tests
- rbac/: least-privilege example
- SECURITY.md: threat model and safe operating practices
- INTERVIEW.md: study guide and talking points
- .github/workflows/tests.yml: offline test workflow (runs only after repository publication)

## Official references

- [Official Kubernetes Python SDK and version matrix](https://github.com/kubernetes-client/python)
- [Generated Python API method inventory](https://github.com/kubernetes-client/python/blob/master/kubernetes/README.md)
- [Explicit context client example](https://github.com/kubernetes-client/python/blob/master/examples/multiple_clusters.py)
- [EndpointSlice semantics](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/)
- [EndpointSlice API](https://kubernetes.io/docs/reference/kubernetes-api/discovery/endpoint-slice-v1/)
- [DNS troubleshooting](https://kubernetes.io/docs/tasks/administer-cluster/dns-debugging-resolution/)
- [NetworkPolicy](https://kubernetes.io/docs/concepts/services-networking/network-policies/)
- [RBAC](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)

Validation: local offline tests and demo only. No AKS or GKE live validation has been performed.
