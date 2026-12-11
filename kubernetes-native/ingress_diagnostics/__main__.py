"""Correlate Ingress routes with Service ports and ready EndpointSlices."""
from kube_common import parser,validate_target,api_client,emit,report_error,TIMEOUT
from batch3_common import endpoint_slices,ready_addresses

def backends(ingress):
    refs=[]
    def add(backend,host,path):
        # Resource backends require controller-specific evaluation; never pretend they are Services.
        svc=getattr(backend,"service",None)
        if svc is None:
            refs.append({"host":host,"path":path,"service":None,"port":None})
        else:
            refs.append({"host":host,"path":path,"service":svc.name,
                         "port":svc.port.number if svc.port.number is not None else svc.port.name})
    if ingress.spec.default_backend:add(ingress.spec.default_backend,None,"default")
    for rule in ingress.spec.rules or []:
        if rule.http:
            for path in rule.http.paths or []:add(path.backend,rule.host,path.path)
    return refs

def backend_evidence(service,slices,ref):
    if service.spec.type=="ExternalName" or service.spec.publish_not_ready_addresses:
        return {"status":"UNKNOWN","ready_addresses":0}
    port=next((p for p in service.spec.ports or [] if ref==p.port or ref==p.name),None)
    if port is None:return {"status":"MISSING_SERVICE_PORT","ready_addresses":0}
    count=len(ready_addresses(slices,port))
    return {"status":"READY_ENDPOINTS" if count else "NO_READY_ENDPOINTS","ready_addresses":count}

def summarize(ingress,routes):
    lb=getattr(ingress.status,"load_balancer",None)
    addresses=len([x for x in getattr(lb,"ingress",None) or [] if x.ip or x.hostname])
    tls_hosts=[host for t in ingress.spec.tls or [] if t.secret_name for host in t.hosts or []]
    return {"ingress":ingress.metadata.name,"ingress_class":ingress.spec.ingress_class_name,
            "assigned_addresses":addresses,"tls_hosts_configured":tls_hosts,
            "routes":routes,"healthy_backend_evidence":bool(routes) and all(r["status"]=="READY_ENDPOINTS" for r in routes),
            "limitation":"No TLS Secret contents, DNS, certificate, controller health or actual traffic tested."}

def main():
    p=parser(__doc__,read_only=True)
    p.add_argument("--check-class",action="store_true",help="Read named IngressClass (requires extra cluster-scoped permission).")
    a=p.parse_args();validate_target(a,p,read_only=True)
    try:
        with api_client(a) as (sdk,api):
            core=sdk.CoreV1Api(api);net=sdk.NetworkingV1Api(api);disc=sdk.DiscoveryV1Api(api)
            ingress=net.read_namespaced_ingress(a.name,a.namespace,_request_timeout=TIMEOUT)
            cache={};routes=[]
            for ref in backends(ingress):
                name=ref["service"]
                if name is None:
                    routes.append(dict(ref,status="UNKNOWN_RESOURCE_BACKEND"));continue
                if name not in cache:
                    try:
                        svc=core.read_namespaced_service(name,a.namespace,_request_timeout=TIMEOUT)
                        cache[name]=(svc,endpoint_slices(disc,a.namespace,name))
                    except Exception as exc:
                        if getattr(exc,"status",None)!=404:raise
                        cache[name]=None
                if cache[name] is None:result={"status":"MISSING_SERVICE","ready_addresses":0}
                else:
                    svc,slices=cache[name]
                    result=backend_evidence(svc,slices,ref["port"])
                routes.append(dict(ref,**result))
            report=summarize(ingress,routes)
            if a.check_class and ingress.spec.ingress_class_name:
                cls=net.read_ingress_class(ingress.spec.ingress_class_name,_request_timeout=TIMEOUT)
                report["controller"]=cls.spec.controller
        emit(report)
        return 0 if report["healthy_backend_evidence"] else 1
    except Exception as exc:return report_error(exc)
if __name__=="__main__":raise SystemExit(main())
