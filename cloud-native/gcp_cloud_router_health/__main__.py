"""Read GCP Cloud Router BGP peer runtime status."""
from cloud_common import *
def analyze(data,expected):
    peers=data.get("result",{}).get("bgpPeerStatus")
    if not isinstance(peers,list):raise ValueError("Missing BGP status.")
    up=sum(p.get("status")=="UP" for p in peers)
    return {"peer_count":len(peers),"up":up,"healthy":len(peers)>=expected and up==len(peers),"limitation":"BGP runtime evidence only; inspect learned/advertised routes, tunnel status and packet forwarding."}
def main():
    p=parser(__doc__);p.add_argument("--project",type=token);p.add_argument("--region",type=token);p.add_argument("--name",type=token);p.add_argument("--expected-peers",type=int,default=2);a=p.parse_args()
    if not a.fixture and not all((a.project,a.region,a.name)):p.error("Explicit project, region and router required.")
    if not 1<=a.expected_peers<=100:p.error("Expected peers 1-100.")
    try:
        out=analyze(load(a,["gcloud","compute","routers","get-status",a.name,"--project",a.project,"--region",a.region,"--format=json","--quiet"]),a.expected_peers);emit(out);return 0 if out["healthy"] else 1
    except Exception:return error()
if __name__=="__main__":raise SystemExit(main())
