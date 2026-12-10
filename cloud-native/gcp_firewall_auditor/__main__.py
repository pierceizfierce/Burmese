"""Identify broad public ingress management allow patterns in VPC firewall rules."""
from cloud_common import *
from batch6_common import bounded
def port_risk(p):
    try:
        lo,_,hi=str(p).partition("-");return any(int(lo)<=x<=int(hi or lo) for x in (22,3389))
    except ValueError:return False
def analyze(data,project,network):
    suffix=f"projects/{project}/global/networks/{network}"
    selected=[x for x in bounded(data) if str(x.get("network","")).endswith("/"+suffix) or x.get("network")==suffix]
    findings=[]
    for rule in selected:
        if rule.get("disabled") or rule.get("direction")!="INGRESS":continue
        # Omitted source ranges/tags/service accounts default to all IPv4 sources.
        ranges=rule.get("sourceRanges") or []
        broad=any(x in ("0.0.0.0/0","::/0") for x in ranges) or not (ranges or rule.get("sourceTags") or rule.get("sourceServiceAccounts"))
        risky=any(a.get("IPProtocol")=="all" or (a.get("IPProtocol") in ("tcp","6") and (not a.get("ports") or any(port_risk(p) for p in a["ports"]))) for a in rule.get("allowed",[]))
        if broad and risky:findings.append({"name":rule.get("name"),"risk":"PUBLIC_MANAGEMENT_ALLOW_PATTERN","priority":rule.get("priority")})
    return {"rule_count":len(selected),"findings":findings,"status":"REVIEW" if findings else "NO_PATTERN_MATCH" if selected else "UNKNOWN","limitation":"Heuristic, not effective firewall decision; hierarchical/global policies, targets and priority require separate analysis."}
def main():
    p=parser(__doc__);p.add_argument("--project",required=True,type=token);p.add_argument("--network",required=True,type=token);a=p.parse_args()
    try:
        out=analyze(load(a,["gcloud","compute","firewall-rules","list","--project",a.project,"--limit=501","--format=json","--quiet"]),a.project,a.network);emit(out);return 0 if out["status"]=="NO_PATTERN_MATCH" else 1
    except Exception:return error()
if __name__=="__main__":raise SystemExit(main())
