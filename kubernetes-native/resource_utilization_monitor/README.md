# Kubernetes Resource Utilization Monitor

Read one Pod and metrics.k8s.io/v1beta1 PodMetrics, normalize CPU/memory quantities and compare utilization to resource requests. Missing requests or unsupported quantities are UNKNOWN; stale timestamps fail. Metrics Server/authorized API required. From kubernetes-native: `python -m resource_utilization_monitor --namespace atlas-demo --name web --context atlas-lab --kubeconfig /private/kubeconfig`. Threshold is illustrative; request usage is not limit utilization or node health.
