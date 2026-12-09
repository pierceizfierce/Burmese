# Security

## Trust boundary

Run locally with a trusted kubeconfig and an authorized least-privilege identity. Kubeconfig can reference executable credential plugins, so never load files from untrusted sources. Plugins can authenticate to external services or maintain local credential caches. The application uses persist_config=False and rejects insecure TLS/HTTP for Kubernetes API requests; it does not disable verification.

## Least privilege

Only list operations are used. Node inventory is cluster scoped; pods, services, EndpointSlices and NetworkPolicies are scoped to the chosen namespace. DNS inventory requires additional list access in the configured DNS namespace. List access exposes full resource objects to the process, even though reports project only selected fields. Kubernetes RBAC cannot generally restrict list access to individual pod labels. Avoid broad cluster-admin, wildcards, secrets, pod exec, port forwarding and write verbs.

Review rbac/example.yaml before any use; granting bindings itself changes access and requires approval. Use an existing read-only user or group wherever possible. Revocation is an administrator action: remove only the dedicated approved bindings after confirming they are not shared.

## Data handling

Reports contain resource names, context, namespace, policy selectors and health information, which may disclose internal architecture. Keep reports locally protected, redact before sharing, and never commit real kubeconfig files, tokens or reports. The tool does not print raw API exceptions or dump complete API objects. No external telemetry or upload is implemented. Output inherits local filesystem permissions, so choose a protected directory.

## Failure and limitations

Forbidden, timeout and other read errors become UNKNOWN, never a clean bill of health. API results are point-in-time and may differ from actual dataplane behavior. Read-only calls still consume API capacity; use reasonable execution frequency. Dependency versions are bounded but not fully locked; review dependencies and patch versions before production use.

Report suspected vulnerabilities privately to the repository maintainer before posting details publicly. Do not include credentials or production reports.
