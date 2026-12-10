# Kubernetes Cluster Inventory Reporter

Read cluster-wide Node readiness and one explicitly named namespace's Pod phases, service types and Deployment availability. Bounded continuation tokens, no raw logs, Secrets or writes. Example: `python -m cluster_inventory_reporter --namespace atlas-demo --context atlas-lab --kubeconfig /private/kubeconfig`. Use pinned SDK and `python -B -m unittest -v test_batch6`. Counts are not resource utilization or traffic proof.
