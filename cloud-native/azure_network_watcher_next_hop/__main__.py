"""Query Azure Network Watcher for a single approved VM route decision."""
from cloud_common import *
def analyze(data):
    hop=data.get("nextHopType")
    return {"next_hop_type":hop,"next_hop_ip":data.get("nextHopIpAddress"),"status":"REVIEW" if hop and hop!="None" else "NO_ROUTE_OR_UNKNOWN","limitation":"Next-hop evidence, not firewall or bidirectional application reachability."}
def main():
    p=parser(__doc__);azure_args(p);p.add_argument("--source",required=True,type=address);p.add_argument("--destination",required=True,type=address);p.add_argument("--nic",type=token);a=p.parse_args();az_target(p,a)
    if a.source.version!=4 or a.destination.version!=4:p.error("IPv4 inputs required.")
    try:
        cmd=["az","network","watcher","show-next-hop","--vm",a.name,"--subscription",a.subscription,"--resource-group",a.resource_group,"--source-ip",str(a.source),"--dest-ip",str(a.destination),"--output","json","--only-show-errors"]
        if a.nic:cmd+=["--nic",a.nic]
        out=analyze(load(a,cmd));emit(out);return 0 if out["status"]=="REVIEW" else 1
    except Exception:return error()
if __name__=="__main__":raise SystemExit(main())
