"""Read Kubernetes Node conditions with bounded pagination; no node modification or metrics scraping."""
import argparse
from kube_common import api_client, emit, report_error, TIMEOUT

def assess(node):
    status=getattr(node,"status",None)
    conditions={c.type:c.status for c in (getattr(status,"conditions",None) or [])}
    issues=[]
    if conditions.get("Ready")!="True":
        issues.append("Ready="+conditions.get("Ready","Missing"))
    # Missing pressure evidence is unknown, not healthy.
    for key in ("MemoryPressure","DiskPressure","PIDPressure"):
        state=conditions.get(key,"Missing")
        if state!="False":
            issues.append(f"{key}={state}")
    # NetworkUnavailable may not be reported by every CNI; treat true/unknown as a concern.
    if conditions.get("NetworkUnavailable") in ("True","Unknown"):
        issues.append("NetworkUnavailable="+conditions["NetworkUnavailable"])
    return {"node":node.metadata.name,"healthy":not issues,"issues":issues,
            "cordoned":getattr(node.spec,"unschedulable",False) is True}

def collect(core):
    token=None
    rows=[]
    seen=set()
    for _ in range(100):
        page=core.list_node(limit=100,_continue=token,_request_timeout=TIMEOUT)
        rows.extend(assess(node) for node in page.items or [])
        token=page.metadata._continue
        if not token:
            return rows
        if token in seen:
            raise ValueError("Repeated pagination token; incomplete node evidence.")
        seen.add(token)
    raise ValueError("Node pagination limit exceeded; incomplete evidence.")

def summarize(rows):
    return {"node_count":len(rows),"healthy_nodes":sum(r["healthy"] for r in rows),
            "cordoned_nodes":sum(r["cordoned"] for r in rows),
            "healthy":bool(rows) and all(r["healthy"] for r in rows),"nodes":rows,
            "limitation":"Conditions only; no CPU/memory usage or packet tests."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--context",required=True)
    p.add_argument("--kubeconfig",required=True)
    a=p.parse_args()
    try:
        with api_client(a) as (sdk,api):
            report=summarize(collect(sdk.CoreV1Api(api)))
        emit(report)
        return 0 if report["healthy"] else 1
    except Exception as exc:
        return report_error(exc)

if __name__=="__main__":
    raise SystemExit(main())
