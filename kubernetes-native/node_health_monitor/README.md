# Kubernetes Node Health Monitor


   Uses the official list_node API with bounded pagination, timeout and repeated-token
detection. Evaluates Ready, MemoryPressure, DiskPressure, PIDPressure and
NetworkUnavailable when reported. Missing critical conditions fail closed; cordon
is recorded separately and is not inherently a node failure. Empty inventory
is not healthy. This is a read-only cluster-wide inventory, not metrics scraping.
Example: `python -m node_health_monitor --context atlas-lab --kubeconfig /private/kubeconfig`.
Exit 0 all assessed nodes healthy; 1 missing/unhealthy evidence; 2 API failure.
No CPU/memory telemetry, packet tests or automatic node drain/repair.

   ## Testing and prerequisites

   From the shared kubernetes-native directory:

   ```bash
   python -m pip install -r requirements.txt
   python -B -m unittest -v test_batch2
   ```

   SDK client is pinned; verify compatibility with your Kubernetes server release.
   Live commands require the appropriate dedicated Role or ClusterRole; examples
   are not automatically bound. Install dependencies in an isolated local venv.
