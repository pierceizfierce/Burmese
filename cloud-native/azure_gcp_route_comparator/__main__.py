"""Compare exact normalized active Azure NIC and static/subnet/peering GCP prefixes."""
from cloud_common import *
from batch6_common import bounded
def analyze(data,project,network):
    az=set();gcp=set();suffix=f"projects/{project}/global/networks/{network}"
    for row in bounded(data["azure"]):
        if row.get("state")!="Active":continue
        values=row.get("addressPrefix") or []
        for prefix in ([values] if isinstance(values,str) else values):az.add(str(ipaddress.ip_network(prefix,strict=False)))
    for row in bounded(data["gcp"]):
        n=row.get("network","")
        if n==suffix or n.endswith("/"+suffix):gcp.add(str(ipaddress.ip_network(row["destRange"],strict=False)))
    return {"shared":sorted(az&gcp),"azure_only":sorted(az-gcp),"gcp_only":sorted(gcp-az),"status":"REVIEW" if az or gcp else "UNKNOWN","limitation":"Exact prefixes, not equivalent reachability. Excludes GCP dynamic and policy routes; no next-hop or route-precedence equivalence claim."}
def main():
    p=parser(__doc__);azure_args(p);p.add_argument("--project",required=True,type=token);p.add_argument("--network",required=True,type=token);a=p.parse_args();az_target(p,a)
    try:
        data=load(a,[]) if a.fixture else {"azure":load(a,az_command(a,"nic","show-effective-route-table")),"gcp":load(a,["gcloud","compute","routes","list","--project",a.project,"--limit=501","--format=json","--quiet"])}
        out=analyze(data,a.project,a.network);emit(out);return 0 if out["status"]=="REVIEW" else 1
    except Exception:return error()
if __name__=="__main__":raise SystemExit(main())
