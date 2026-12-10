"""Restore a reviewed prior container image from an owned Deployment ReplicaSet."""
import re
from kube_common import parser,api_client,emit,report_error,TIMEOUT
from batch3_common import pages

def select_image(deployment,sets,revision,container,expected_current):
    if (deployment.metadata.labels or {}).get("managed-by")!="atlas-lab":raise ValueError("Not lab-owned.")
    current_revision=(deployment.metadata.annotations or {}).get("deployment.kubernetes.io/revision")
    if current_revision==str(revision):raise ValueError("Revision already current.")
    matches=[]
    for rs in sets:
        owned=any(o.uid==deployment.metadata.uid and o.kind=="Deployment" and o.controller is True for o in rs.metadata.owner_references or [])
        if owned and (rs.metadata.annotations or {}).get("deployment.kubernetes.io/revision")==str(revision):matches.append(rs)
    if len(matches)!=1:raise ValueError("Missing or ambiguous owned revision.")
    old=[c.image for c in matches[0].spec.template.spec.containers if c.name==container]
    current=[(i,c.image) for i,c in enumerate(deployment.spec.template.spec.containers) if c.name==container]
    if len(old)!=1 or len(current)!=1 or current[0][1]!=expected_current:raise ValueError("Container or expected image mismatch.")
    if old[0]==expected_current or not re.search(r"@sha256:[0-9a-f]{64}$",old[0]):raise ValueError("Prior image must be an immutable distinct digest.")
    return current[0][0],old[0]
def patch_body(deployment,index,container,current,old):
    path=f"/spec/template/spec/containers/{index}"
    return [{"op":"test","path":"/metadata/resourceVersion","value":deployment.metadata.resource_version},
            {"op":"test","path":path+"/name","value":container},{"op":"test","path":path+"/image","value":current},
            {"op":"replace","path":path+"/image","value":old}]
def main():
    p=parser(__doc__,read_only=True)
    p.add_argument("--mode",choices=("inspect","dry-run","apply"),default="inspect")
    p.add_argument("--revision",type=int,required=True);p.add_argument("--container",required=True)
    p.add_argument("--expected-current-image",required=True);p.add_argument("--confirm-context");p.add_argument("--confirm-revision",type=int)
    a=p.parse_args()
    if not a.kubeconfig or not a.context or a.namespace=="default" or a.namespace.startswith("kube-") or a.revision<1:p.error("Explicit non-system scope and positive revision required.")
    if not re.search(r"@sha256:[0-9a-f]{64}$",a.expected_current_image):p.error("Expected current image must be an immutable digest.")
    if a.mode=="apply" and (a.confirm_context!=a.context or a.confirm_revision!=a.revision):p.error("Confirm context and revision.")
    try:
        with api_client(a) as (sdk,api):
            apps=sdk.AppsV1Api(api)
            dep=apps.read_namespaced_deployment(a.name,a.namespace,_request_timeout=TIMEOUT)
            labels=dep.spec.selector.match_labels or {}
            if not labels or dep.spec.selector.match_expressions:raise ValueError("Only simple nonempty selectors supported.")
            sets=pages(apps.list_namespaced_replica_set,a.namespace,label_selector=",".join(f"{k}={v}" for k,v in labels.items()))
            index,old=select_image(dep,sets,a.revision,a.container,a.expected_current_image)
            if a.mode!="inspect":
                apps.patch_namespaced_deployment(a.name,a.namespace,patch_body(dep,index,a.container,a.expected_current_image,old),
                    dry_run="All" if a.mode=="dry-run" else None,_request_timeout=TIMEOUT)
        emit({"status":"reviewed" if a.mode=="inspect" else "accepted","revision":a.revision,"prior_image":old,"limitation":"Image-only rollback; rollout and application availability must be independently verified."});return 0
    except Exception as exc:return report_error(exc)
if __name__=="__main__":raise SystemExit(main())
