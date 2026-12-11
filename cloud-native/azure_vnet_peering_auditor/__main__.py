"""Audit the directional peering inventory of an explicit Azure VNet."""
from cloud_common import *
def analyze(data):
    peers=rows(data)
    findings=[]
    for p in peers:
        issue=[]
        if p.get("peeringState")!="Connected":issue.append("NOT_CONNECTED")
        if p.get("provisioningState")!="Succeeded":issue.append("PROVISIONING_NOT_SUCCEEDED")
        if p.get("allowGatewayTransit") or p.get("useRemoteGateways"):issue.append("REVIEW_GATEWAY_TRANSIT")
        if p.get("allowForwardedTraffic"):issue.append("REVIEW_FORWARDED_TRAFFIC")
        if issue:findings.append({"name":p.get("name"),"flags":issue})
    return {"peer_count":len(peers),"findings":findings,"status":"REVIEW" if findings else "OK" if peers else "UNKNOWN","limitation":"Directional configuration only; verify reverse peering, effective routes and traffic."}
def main():
    p=parser(__doc__);azure_args(p);a=p.parse_args();az_target(p,a)
    try:
        cmd=["az","network","vnet","peering","list","--subscription",a.subscription,"--resource-group",a.resource_group,"--vnet-name",a.name,"--output","json","--only-show-errors"]
        out=analyze(load(a,cmd));emit(out);return 0 if out["status"]=="OK" else 1
    except Exception:return error()
if __name__=="__main__":raise SystemExit(main())
