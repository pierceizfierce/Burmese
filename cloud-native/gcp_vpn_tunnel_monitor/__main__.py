"""Read explicitly named GCP tunnel states; never emit shared-secret fields."""
from cloud_common import *
def analyze(data,expected):
    tunnels=rows(data);established=sum(t.get("status")=="ESTABLISHED" for t in tunnels)
    return {"tunnel_count":len(tunnels),"established":established,"healthy":len(tunnels)==expected and established==expected,"limitation":"IPsec status only, not BGP, failover or packet delivery."}
def main():
    p=parser(__doc__);p.add_argument("--project",type=token);p.add_argument("--region",type=token);p.add_argument("--name",type=token,action="append");a=p.parse_args()
    if not a.fixture and not (a.project and a.region and a.name):p.error("Explicit project, region and tunnel names required.")
    if a.name and (len(a.name)!=len(set(a.name)) or len(a.name)>10):p.error("Use 1-10 distinct tunnel names.")
    try:
        data=load(a,[]) if a.fixture else [load(a,["gcloud","compute","vpn-tunnels","describe",name,"--project",a.project,"--region",a.region,"--format=json","--quiet"]) for name in a.name]
        out=analyze(data,len(a.name) if a.name else 2);emit(out);return 0 if out["healthy"] else 1
    except Exception:return error()
if __name__=="__main__":raise SystemExit(main())
