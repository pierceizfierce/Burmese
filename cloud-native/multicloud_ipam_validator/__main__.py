"""Find cross-domain CIDR overlaps in Azure/GCP and optional on-prem IPAM evidence."""
from batch6_common import *
def analyze(data):
    entries=ranges(data)
    onprem=data.get("onprem",[])
    if not isinstance(onprem,list) or len(onprem)>500:raise ValueError("Invalid on-prem scope.")
    entries.extend(("onprem",x["name"],ipaddress.ip_network(x["cidr"],strict=True)) for x in onprem)
    findings=[]
    # Sort intervals; compare only ranges whose start lies inside the current range.
    ordered=sorted(entries,key=lambda x:(x[2].version,int(x[2].network_address)))
    for i,(domain,name,net) in enumerate(ordered):
        for other,other_name,candidate in ordered[i+1:]:
            if candidate.version!=net.version or candidate.network_address>net.broadcast_address:break
            if domain!=other and net.overlaps(candidate):
                findings.append({"left":f"{domain}:{name}:{net}","right":f"{other}:{other_name}:{candidate}"})
                if len(findings)>1000:raise ValueError("Too many overlaps; narrow scope.")
    domains={d for d,_,_ in entries}
    return {"ranges":len(entries),"overlaps":findings,"status":"OVERLAP" if findings else "CLEAR" if {"azure","gcp"}<=domains else "UNKNOWN","limitation":"Cross-domain inventory only; peering/NAT/intent and completeness require owner review."}
def main():
    p=parser(__doc__);pair_args(p);p.add_argument("--onprem-file",type=Path);a=p.parse_args();require_pair(p,a)
    try:
        data=inventories(a)
        if a.onprem_file:data["onprem"]=json.loads(a.onprem_file.read_text(encoding="utf-8"))
        out=analyze(data);emit(out);return 0 if out["status"]=="CLEAR" else 1
    except Exception:return error()
if __name__=="__main__":raise SystemExit(main())
