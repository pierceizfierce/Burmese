"""Compare one Pod's Metrics API usage to requested CPU/memory."""
from decimal import Decimal
from datetime import datetime,timezone
import re
from kube_common import parser,validate_target,api_client,emit,report_error,TIMEOUT
FACTORS={"":1,"n":Decimal("0.000000001"),"u":Decimal("0.000001"),"m":Decimal("0.001"),"k":1000,"K":1000,"M":10**6,"G":10**9,"T":10**12,"Ki":1024,"Mi":1024**2,"Gi":1024**3,"Ti":1024**4}
def quantity(value):
    m=re.fullmatch(r"([0-9]+(?:[.][0-9]+)?)([A-Za-z]*)",str(value))
    if not m or m[2] not in FACTORS:raise ValueError("Unsupported quantity.")
    return Decimal(m[1])*FACTORS[m[2]]
def analyze(pod,metrics,threshold=90,now=None):
    now=now or datetime.now(timezone.utc)
    ts=datetime.fromisoformat(metrics["timestamp"].replace("Z","+00:00"))
    age=(now-ts).total_seconds()
    usage={c["name"]:c["usage"] for c in metrics.get("containers",[])}
    checks=[]
    for c in pod.spec.containers:
        req=c.resources.requests or {} if c.resources else {}
        for key in ("cpu","memory"):
            try:
                request=quantity(req[key]);used=quantity(usage[c.name][key])
                if request<=0:raise ValueError()
                pct=float(used*100/request)
                status="HIGH" if pct>=threshold else "OK"
            except (KeyError,ValueError,ArithmeticError):
                pct=None;status="UNKNOWN"
            checks.append({"container":c.name,"resource":key,"request_utilization_pct":pct,"status":status})
    healthy=0<=age<=120 and bool(checks) and all(c["status"]=="OK" for c in checks)
    return {"healthy":healthy,"age_seconds":age,"checks":checks,"limitation":"Usage relative to requests, not limits or node capacity; metrics may be stale."}
def main():
    p=parser(__doc__,read_only=True);p.add_argument("--threshold",type=int,default=90);a=p.parse_args();validate_target(a,p,read_only=True)
    if not 1<=a.threshold<=1000:p.error("Threshold must be 1-1000.")
    try:
        with api_client(a) as (sdk,api):
            pod=sdk.CoreV1Api(api).read_namespaced_pod(a.name,a.namespace,_request_timeout=TIMEOUT)
            metrics=sdk.CustomObjectsApi(api).get_namespaced_custom_object("metrics.k8s.io","v1beta1",a.namespace,"pods",a.name,_request_timeout=TIMEOUT)
        report=analyze(pod,metrics,a.threshold);emit(report);return 0 if report["healthy"] else 1
    except Exception as exc:return report_error(exc)
if __name__=="__main__":raise SystemExit(main())
