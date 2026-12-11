"""Read Azure VPN gateway BGP peer status without modifying connections."""
from cloud_common import *
def analyze(data,expected):
    peers=rows(data);connected=sum(p.get("state") in {"Connected","Established"} for p in peers)
    healthy=len(peers)>=expected and connected==len(peers)
    return {"peer_count":len(peers),"connected":connected,"healthy":healthy,"limitation":"BGP peer status only; verify IKE/IPsec tunnel state, route advertisements and data plane independently."}
def main():
    p=parser(__doc__);azure_args(p);p.add_argument("--expected-peers",type=int,default=2);a=p.parse_args();az_target(p,a)
    if not 1<=a.expected_peers<=100:p.error("Expected peer count 1-100.")
    try:
        result=analyze(load(a,az_command(a,"vnet-gateway","list-bgp-peer-status") if not a.fixture else []),a.expected_peers);emit(result);return 0 if result["healthy"] else 1
    except Exception:return error()
if __name__=="__main__":raise SystemExit(main())
