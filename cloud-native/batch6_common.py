"""Shared bounded cloud inventory helpers. No writes or default subscription."""
from cloud_common import *
def bounded(data):
    if isinstance(data,dict) and any(data.get(k) for k in ("nextLink","nextToken","nextPageToken")):raise ValueError("Incomplete inventory.")
    result=rows(data)
    if len(result)>=501:raise ValueError("Inventory exceeds lab limit; narrow scope.")
    return result
def pair_args(p):
    p.add_argument("--subscription",type=token);p.add_argument("--project",type=token)
def require_pair(p,a):
    if not a.fixture and not (a.subscription and a.project):p.error("Explicit Azure subscription and GCP project required.")
def inventories(a):
    if a.fixture:return load(a,[])
    return {"azure":load(a,["az","network","vnet","list","--subscription",a.subscription,"--max-items","501","--output","json","--only-show-errors"]),
            "gcp":load(a,["gcloud","compute","networks","subnets","list","--project",a.project,"--limit=501","--format=json","--quiet"])}
def ranges(data):
    result=[]
    for v in bounded(data["azure"]):
        for cidr in v.get("addressSpace",{}).get("addressPrefixes",[]):result.append(("azure",v["name"],ipaddress.ip_network(cidr,strict=True)))
    for s in bounded(data["gcp"]):
        for cidr in [s["ipCidrRange"],*[x["ipCidrRange"] for x in s.get("secondaryIpRanges",[])]]:
            result.append(("gcp",s["name"],ipaddress.ip_network(cidr,strict=True)))
    if len(result)>2000:raise ValueError("Address inventory exceeds lab limit.")
    return result
