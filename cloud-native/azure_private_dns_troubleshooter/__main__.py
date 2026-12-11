"""Check Azure private DNS VNet links and a named A record."""
from cloud_common import *
def analyze(data,vnet):
    links=[l for l in rows(data["links"]) if str(l.get("virtualNetwork",{}).get("id","")).lower()==vnet.lower()]
    link_ready=len(links)==1 and links[0].get("virtualNetworkLinkState")=="Completed" and links[0].get("provisioningState")=="Succeeded"
    records=data["record"].get("aRecords") or []
    valid=bool(records) and all(isinstance(ipaddress.ip_address(record["ipv4Address"]),ipaddress.IPv4Address) for record in records)
    return {"link_ready":link_ready,"a_record_count":len(records),"healthy":link_ready and valid,"limitation":"Zone/link/record evidence; validate resolver forwarding, client DNS and actual resolution independently."}
def main():
    p=parser(__doc__);azure_args(p);p.add_argument("--record",required=True,type=token);p.add_argument("--vnet-id",required=True);a=p.parse_args();az_target(p,a)
    try:
        if a.fixture:data=load(a,[])
        else:
            common=["--subscription",a.subscription,"--resource-group",a.resource_group,"--zone-name",a.name,"--output","json","--only-show-errors"]
            data={"links":load(a,["az","network","private-dns","link","vnet","list",*common]),"record":load(a,["az","network","private-dns","record-set","a","show",*common,"--name",a.record])}
        out=analyze(data,a.vnet_id);emit(out);return 0 if out["healthy"] else 1
    except Exception:return error()
if __name__=="__main__":raise SystemExit(main())
