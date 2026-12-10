"""Read effective NIC routes and identify longest-prefix candidates."""
from cloud_common import *
def analyze(data,destination):
    candidates=[]
    for row in rows(data):
        if row.get("state")!="Active":continue
        prefixes=row.get("addressPrefix") or []
        if isinstance(prefixes,str):prefixes=[prefixes]
        for prefix in prefixes:
            try:net=ipaddress.ip_network(prefix,strict=False)
            except ValueError:continue
            if destination in net:
                candidates.append((net.prefixlen,{"prefix":str(net),"source":row.get("source"),"next_hop":row.get("nextHopType"),"next_hop_ips":row.get("nextHopIpAddress",[])}))
    best=max((n for n,_ in candidates),default=-1)
    selected=[r for n,r in candidates if n==best]
    return {"status":"CANDIDATES" if selected else "NO_MATCH","candidates":selected,"limitation":"Longest-prefix evidence only; route source precedence, special platform routes and actual forwarding require review."}
def main():
    p=parser(__doc__);azure_args(p);p.add_argument("--destination",required=True,type=address);a=p.parse_args();az_target(p,a)
    try:
        result=analyze(load(a,az_command(a,"nic","show-effective-route-table") if not a.fixture else []),a.destination);emit(result);return 0 if result["candidates"] else 1
    except Exception:return error()
if __name__=="__main__":raise SystemExit(main())
