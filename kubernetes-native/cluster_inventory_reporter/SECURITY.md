# Security — Kubernetes Cluster Inventory Reporter

Explicit trusted kubeconfig and TLS. Use cluster-wide read-only node permission only if approved and namespace-scoped lists for workloads. No raw inventory stored; bind reviewed Role/ClusterRole separately. Azure RBAC-enabled AKS requires corresponding Azure role.
