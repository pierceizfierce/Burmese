# Kubernetes CrashLoop Diagnostics


   Reads exactly one Pod in an explicit namespace. Reports app, init and ephemeral
container states, restart counts, prior termination reasons and exit codes.
Distinguishes current CrashLoopBackOff/image pull failures from healthy Pods with
historical restarts and successfully completed Jobs. Optional --include-events
requests event reasons by Pod UID, not raw message bodies or logs. Pagination is
bounded and repeated tokens fail safely. No exec, secrets access or repair.
Example: `python -m crashloop_diagnostics --namespace atlas-demo --name web --context atlas-lab --kubeconfig /private/kubeconfig --include-events`.
Exit 0 ready/completed (possibly with restart history), 1 current failure/not ready,
2 API failure. Investigate actual cause with approved observability/log tools separately.

   ## Testing and prerequisites

   From the shared kubernetes-native directory:

   ```bash
   python -m pip install -r requirements.txt
   python -B -m unittest -v test_batch2
   ```

   SDK client is pinned; verify compatibility with your Kubernetes server release.
   Live commands require the appropriate dedicated Role or ClusterRole; examples
   are not automatically bound. Install dependencies in an isolated local venv.
