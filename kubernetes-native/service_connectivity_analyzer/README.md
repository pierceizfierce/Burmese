# Kubernetes Service Connectivity Analyzer


Read one Service and list its EndpointSlices by service-name label. Report unique ready endpoints while explicitly separating readiness evidence from actual packet forwarding.

## Quick start

Run from the parent `kubernetes-native` directory. For offline tests, no SDK is required.
For live API operations, install the pinned SDK in an isolated environment:
```bash
python -m pip install -r requirements.txt
python -m service_connectivity_analyzer --namespace atlas-demo --name web --context atlas-lab --kubeconfig /your/private/kubeconfig
```

For a live read, use the command above with your real trusted path and context.

## Behavior and constraints

Read-only API inspection; 100-item pages, bounded pagination and request timeout. It does not exec into Pods, query DNS or send a probe; a ready endpoint is not proof of reachability. ExternalName and publishNotReadyAddresses get distinct non-success results.

Exit codes: 0 accepted/ready, 1 diagnostic non-ready result, 2 input/API failure.
The mock/unit suite is run via `python -B -m unittest -v` in the parent directory.
No real cluster was accessed for this project.

See [security](SECURITY.md), [RBAC example](rbac-role.example.yaml).
