# Security — Kubernetes Namespace Manager

Use an explicit trusted kubeconfig path and context with TLS verification.
Only a credential plugin already trusted by the operator may run. Do not
store credentials or kubeconfigs in this repository. RBAC examples are not
applied automatically; bind the minimum role to the intended identity under
approved control. Azure RBAC-enabled AKS requires the corresponding Azure
authorization model. Do not commit operational reports. API responses and
names may expose internal details. Unit tests use synthetic data and mocked
HTTP transport; no cluster was contacted.

Namespace creation is cluster-scoped. Kubernetes RBAC cannot restrict create by resourceNames; an admission allowlist and administrator approval should govern new namespaces.
