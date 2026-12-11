"""Read a bounded Kubernetes inventory, with cluster-wide Node read and one namespace."""
import argparse
from collections import Counter
from kube_common import api_client,dns_label,emit,report_error
from batch3_common import pages
def analyze(nodes,pods,services,deployments):
    ready=sum(any(c.type=="Ready" and c.status=="True" for c in n.status.conditions or []) for n in nodes)
    phases=Counter(p.status.phase or "Unknown" for p in pods)
    return {"nodes":len(nodes),"ready_nodes":ready,"pod_phases":dict(phases),
            "service_types":dict(Counter(s.spec.type for s in services)),
            "deployments":len(deployments),"ready_deployments":sum((d.status.available_replicas or 0)>=(d.spec.replicas or 0) and d.status.observed_generation==d.metadata.generation for d in deployments),
            "status":"INVENTORY" if nodes else "UNKNOWN","limitation":"Counts and API conditions only, not actual traffic or capacity."}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--namespace",required=True,type=dns_label);p.add_argument("--context",required=True);p.add_argument("--kubeconfig",required=True);a=p.parse_args()
    try:
        with api_client(a) as (sdk,api):
            core=sdk.CoreV1Api(api);apps=sdk.AppsV1Api(api)
            out=analyze(pages(core.list_node),pages(core.list_namespaced_pod,a.namespace),pages(core.list_namespaced_service,a.namespace),pages(apps.list_namespaced_deployment,a.namespace))
        emit(out);return 0 if out["status"]=="INVENTORY" else 1
    except Exception as exc:return report_error(exc)
if __name__=="__main__":raise SystemExit(main())
