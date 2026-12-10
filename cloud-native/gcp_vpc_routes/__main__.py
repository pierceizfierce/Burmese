"""Read GCP non-dynamic route inventory, filter exact network and destination."""
from cloud_common import *
def analyze(data,project,network,destination):
    expected=f"projects/{project}/global/networks/{network}"
    candidates=[]
    routes=rows(data)
    if len(routes)>=5001:raise ValueError("Inventory limit reached; incomplete evidence.")
    for route in routes:
        if not (route.get("network","")==expected or route.get("network","").endswith("/"+expected)):continue
        try:net=ipaddress.ip_network(route["destRange"],strict=False)
        except (ValueError,KeyError):continue
        if destination in net:
            candidates.append({"prefix":str(net),"priority":route.get("priority"),"tag_restricted":bool(route.get("tags")),"route":route.get("name"),"next_hop_types":[k for k in route if k.startswith("nextHop") and route[k]]})
    candidates.sort(key=lambda r:(-ipaddress.ip_network(r["prefix"]).prefixlen,r["priority"] if isinstance(r["priority"],int) else 65536))
    return {"candidates":candidates,"status":"REVIEW" if candidates else "NO_MATCH","limitation":"Non-dynamic route inventory; Cloud Router dynamic routes, policy-based routes, tags and applicable precedence require separate analysis."}
def main():
    p=parser(__doc__);p.add_argument("--project",required=True,type=token);p.add_argument("--network",required=True,type=token);p.add_argument("--destination",required=True,type=address);a=p.parse_args()
    try:
        cmd=["gcloud","compute","routes","list","--project",a.project,"--format=json","--limit=5001","--quiet"]
        result=analyze(load(a,cmd),a.project,a.network,a.destination);emit(result);return 0 if result["candidates"] else 1
    except Exception:return error()
if __name__=="__main__":raise SystemExit(main())
