"""Read one Pod's container state and optional event reasons; never read logs or exec."""
from collections import Counter
from kube_common import parser, validate_target, api_client, emit, report_error, TIMEOUT

FAILURE_REASONS={"CrashLoopBackOff","ImagePullBackOff","ErrImagePull","CreateContainerConfigError",
                 "CreateContainerError","RunContainerError","InvalidImageName","OOMKilled"}

def container_summary(item,kind):
    state=getattr(item,"state",None)
    waiting=getattr(state,"waiting",None)
    terminated=getattr(state,"terminated",None)
    running=getattr(state,"running",None)
    last=getattr(getattr(item,"last_state",None),"terminated",None)
    return {"name":item.name,"kind":kind,"ready":item.ready is True,
            "restart_count":item.restart_count or 0,
            "state":"waiting" if waiting else "terminated" if terminated else "running" if running else "unknown",
            "reason":getattr(waiting,"reason",None) or getattr(terminated,"reason",None),
            "exit_code":getattr(terminated,"exit_code",None),
            "last_termination_reason":getattr(last,"reason",None),
            "last_exit_code":getattr(last,"exit_code",None)}

def analyze(pod):
    s=pod.status
    rows=[]
    for attr,kind in (("init_container_statuses","init"),("container_statuses","app"),
                      ("ephemeral_container_statuses","ephemeral")):
        rows.extend(container_summary(c,kind) for c in (getattr(s,attr,None) or []))
    active=[r for r in rows if r["kind"]!="ephemeral"]
    conditions={c.type:c.status for c in (s.conditions or [])}
    current_failure=any(r["reason"] in FAILURE_REASONS or
                        (r["state"]=="terminated" and r["exit_code"] not in (None,0))
                        for r in active)
    history=any(r["restart_count"]>0 for r in active)
    # Succeeded Jobs legitimately have terminated containers; historical restarts are not a current crash.
    if s.phase=="Succeeded":
        result="COMPLETED"
    elif s.phase=="Failed" or current_failure:
        result="CURRENT_FAILURE"
    elif (conditions.get("Ready")!="True" or not any(r["kind"]=="app" for r in active)
          or any(not r["ready"] for r in active if r["kind"]=="app")):
        result="NOT_READY"
    else:
        result="READY_WITH_RESTART_HISTORY" if history else "READY"
    return {"pod":pod.metadata.name,"phase":s.phase,"status":result,
            "containers":rows,"limitation":"Status and event reasons only; no logs, exec, or reachability proof."}

def event_reasons(core,namespace,pod_uid):
    if not pod_uid:
        raise ValueError("Pod UID missing; cannot safely scope event query.")
    token=None
    seen=set()
    counts=Counter()
    # UID field selector prevents unrelated namespace events from being reported.
    for _ in range(20):
        page=core.list_namespaced_event(namespace,field_selector=f"involvedObject.uid={pod_uid}",
                                        limit=100,_continue=token,_request_timeout=TIMEOUT)
        counts.update(event.reason or "Unknown" for event in page.items or [])
        token=page.metadata._continue
        if not token:
            return dict(counts)
        if token in seen:
            raise ValueError("Repeated event pagination token.")
        seen.add(token)
    raise ValueError("Event pagination limit exceeded.")

def main():
    p=parser(__doc__,read_only=True)
    p.add_argument("--include-events",action="store_true",help="Opt-in event reason counts; no event message bodies.")
    a=p.parse_args()
    validate_target(a,p,read_only=True)
    try:
        with api_client(a) as (sdk,api):
            core=sdk.CoreV1Api(api)
            pod=core.read_namespaced_pod(a.name,a.namespace,_request_timeout=TIMEOUT)
            report=analyze(pod)
            if a.include_events:
                report["event_reasons"]=event_reasons(core,a.namespace,pod.metadata.uid)
        emit(report)
        return 0 if report["status"] in {"READY","READY_WITH_RESTART_HISTORY","COMPLETED"} else 1
    except Exception as exc:
        return report_error(exc)

if __name__=="__main__":
    raise SystemExit(main())
