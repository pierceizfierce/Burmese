# Kubernetes Ingress Diagnostics


   Reads one Ingress and correlates rule/default Service backend references,
named or numeric Service ports and ready EndpointSlices with port matching.
Reuses reads for duplicate backend Services, distinguishes missing Services,
missing ports, no ready endpoints and unknown custom resource backends.
Reports configured TLS hosts without reading Secret data and count of
controller-assigned addresses, not certificate or reachability proof.
Optional --check-class reads the IngressClass controller field; it requires
extra cluster-scoped permission. Healthy backend evidence does not imply
assigned LB address or TLS/DNS success.
Example: `python -m ingress_diagnostics --namespace atlas-demo --name atlas-web --context atlas-lab --kubeconfig /private/kubeconfig --check-class`.
Verify DNS, TLS SNI, controller reconciliation and data-plane traffic independently.

   ## Offline tests
   From kubernetes-native (isolated environment):
   ```bash
   python -m pip install -r requirements.txt
   python -B -m unittest -v test_batch3
   ```
   Exit codes: 0 favorable modeled evidence (or successful query), 1 unfavorable/
   uncertain evidence, 2 invalid input or API failure. Synthetic fixtures and
   mocked SDK/DNS transport do not connect to a cluster.
