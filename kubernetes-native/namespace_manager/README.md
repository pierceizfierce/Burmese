# Kubernetes Namespace Manager


   Creates a dedicated namespace with restricted Pod Security enforce/warn/audit
labels pinned to a reviewed Kubernetes minor release. Defaults to manifest render,
supports targeted read, server-side dry-run and explicit create. No namespace delete,
overwrite or automatic update. Existing namespaces produce a create conflict.
Example: `python -m namespace_manager --name atlas-demo`.
For live use add --mode read or --mode dry-run and explicit --kubeconfig and --context.
For live create require --mode apply --confirm-context matching the context.
Check the selected Pod Security version against the cluster. Explicitly denied
creation of default and kube-* namespaces.

   ## Testing and prerequisites

   From the shared kubernetes-native directory:

   ```bash
   python -m pip install -r requirements.txt
   python -B -m unittest -v test_batch2
   ```

   SDK client is pinned; verify compatibility with your Kubernetes server release.
   Live commands require the appropriate dedicated Role or ClusterRole; examples
   are not automatically bound. Install dependencies in an isolated local venv.
