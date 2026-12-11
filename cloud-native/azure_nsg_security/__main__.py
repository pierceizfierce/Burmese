"""Inventory potentially broad inbound management permits in effective NIC NSGs."""
from cloud_common import *
def intersects(value):
    try:
        text=str(value)
        if text=="*":return True
        low,_,high=text.partition("-")
        return any(int(low)<=p<=int(high or low) for p in (22,3389))
    except ValueError:return False
def analyze(data):
    findings=[];groups=rows(data)
    for group in groups:
        for rule in group.get("effectiveSecurityRules") or []:
            if rule.get("direction")!="Inbound" or rule.get("access")!="Allow":continue
            source=rule.get("sourceAddressPrefix") or []
            if isinstance(source,str):source=[source]
            ports=rule.get("destinationPortRange") or []
            if isinstance(ports,str):ports=[ports]
            if any(s in {"*","Internet","0.0.0.0/0","::/0"} for s in source) and any(intersects(p) for p in ports) and rule.get("protocol") in ("Tcp","TCP","All","*"):
                findings.append({"rule":rule.get("name"),"priority":rule.get("priority"),"risk":"broad inbound management permit"})
    return {"status":"REVIEW" if findings else "NO_PATTERN_MATCH" if groups else "UNKNOWN","groups":len(groups),"findings":findings,"limitation":"Heuristic inventory, not effective flow evaluation; earlier deny rules and multiple NSGs may change outcome."}
def main():
    p=parser(__doc__);azure_args(p);a=p.parse_args();az_target(p,a)
    try:
        result=analyze(load(a,az_command(a,"nic","list-effective-nsg") if not a.fixture else []));emit(result);return 0 if result["status"]=="NO_PATTERN_MATCH" else 1
    except Exception:return error()
if __name__=="__main__":raise SystemExit(main())
