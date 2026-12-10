"""Shared bounded read-only Kubernetes list and EndpointSlice helpers."""
from kube_common import TIMEOUT

def pages(method,*args,**kwargs):
    # A continuation token, not page length, determines whether more objects exist.
    token=None
    seen=set()
    result=[]
    for _ in range(100):
        page=method(*args,limit=100,_continue=token,_request_timeout=TIMEOUT,**kwargs)
        result.extend(page.items or [])
        token=page.metadata._continue
        if not token:
            return result
        if token in seen:
            raise ValueError("Repeated continuation token; incomplete evidence.")
        seen.add(token)
    raise ValueError("Pagination limit reached; incomplete evidence.")

def ready_addresses(slices,service_port=None):
    ready=set()
    for item in slices:
        if service_port is not None:
            # EndpointSlice port name corresponds to Service port name, not targetPort name.
            target = service_port.target_port if service_port.target_port is not None else service_port.port
            matching=any((p.name or "")== (service_port.name or "") and
                (p.protocol or "TCP")== (service_port.protocol or "TCP") and
                p.port is not None and (not isinstance(target,int)
                    or p.port==target) for p in (item.ports or []))
            if not matching:
                continue
        for ep in item.endpoints or []:
            if ep.conditions and ep.conditions.ready is True and ep.conditions.terminating is not True:
                ready.update(ep.addresses or [])
    return ready

def endpoint_slices(discovery,namespace,name):
    return pages(discovery.list_namespaced_endpoint_slice,namespace,
                 label_selector=f"kubernetes.io/service-name={name}")
