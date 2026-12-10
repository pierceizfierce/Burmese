# Kubernetes Network Policy Analyzer


   Examines standard Kubernetes NetworkPolicies for one named Pod-to-Pod
flow, using both namespaces, Pod labels and selected policies. Models
additive allow rules, no isolation when no applicable policy, ingress and
egress intersection, namespace/pod selectors, matchExpressions, protocol,
numeric ranges and named destination container ports. Returns ALLOW, DENY
or UNKNOWN. ipBlock and hostNetwork are handled conservatively because
plugin/NAT behavior varies; no claim of actual reachability. CNI-specific
policies, service meshes, node traffic exemptions and actual enforcement
are not evaluated. Named ports without a unique resolved target yield UNKNOWN.
Example:
`python -m network_policy_analyzer --source-namespace atlas-client --source-pod client --destination-namespace atlas-demo --destination-pod web --port 8080 --protocol TCP --context atlas-lab --kubeconfig /private/kubeconfig`.
Requires get Pods and list policies in each namespace plus get those namespace
labels (cluster-scoped read). This is a model of configured intent,
not an authorization decision or replacement for a packet probe.

   ## Offline tests
   From kubernetes-native (isolated environment):
   ```bash
   python -m pip install -r requirements.txt
   python -B -m unittest -v test_batch3
   ```
   Exit codes: 0 favorable modeled evidence (or successful query), 1 unfavorable/
   uncertain evidence, 2 invalid input or API failure. Synthetic fixtures and
   mocked SDK/DNS transport do not connect to a cluster.
