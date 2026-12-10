# Security — Kubernetes Service Connectivity Analyzer

Use an existing restricted lab namespace and a trusted kubeconfig file.
The explicit kubeconfig context may invoke a credential plugin; inspect it before use.
TLS verification is mandatory; do not disable certificate checks. Create/write tools
require exact context confirmation and default to offline manifest rendering.
The example Role is not installed or bound automatically. Ask a cluster administrator
to review it and bind it only to the intended operator identity. For Azure RBAC
for Kubernetes authorization, assign a correspondingly scoped Azure Kubernetes
Service RBAC role rather than assuming the Kubernetes Role alone grants access.
Do not commit a kubeconfig, credentials, tokens or reports containing sensitive data.
Review image provenance, vulnerabilities and immutable digest; the synthetic image
reference is deliberately not pullable. Never use this automation against production
without approved change control and scope.
