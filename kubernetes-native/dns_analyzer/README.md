# Kubernetes DNS Analyzer


   Correlates kube-dns Service TCP/UDP port 53, CoreDNS Pods selected by
k8s-app=kube-dns and ready EndpointSlices with per-port matching. Default
namespace is kube-system but explicit overrides support different add-ons.
Optional operator-host DNS probe uses an explicitly supplied resolver IP
and FQDN, A/AAAA query and UDP-to-TCP fallback; no default resolver, no exec.
Example API diagnostic:
`python -m dns_analyzer --context atlas-lab --kubeconfig /private/kubeconfig`.
To run a separately authorized DNS packet probe, add --resolver-ip and --query,
e.g. 192.0.2.53 and web.atlas-demo.svc.cluster.local (documentation-only values).
DNS from a WSL host may not reach cluster DNS; run from an approved client
network and use an in-Pod test to validate Pod-specific search path/ndots
and NetworkPolicy independently. A healthy API report alone is not DNS success.

   ## Offline tests
   From kubernetes-native (isolated environment):
   ```bash
   python -m pip install -r requirements.txt
   python -B -m unittest -v test_batch3
   ```
   Exit codes: 0 favorable modeled evidence (or successful query), 1 unfavorable/
   uncertain evidence, 2 invalid input or API failure. Synthetic fixtures and
   mocked SDK/DNS transport do not connect to a cluster.
