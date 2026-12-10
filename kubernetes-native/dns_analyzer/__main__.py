"""Correlate Kubernetes DNS control-plane evidence and optionally query one approved resolver."""
import argparse
import ipaddress
import re
from kube_common import api_client, dns_label, emit, report_error, TIMEOUT
from batch3_common import pages, endpoint_slices, ready_addresses

def summarize(service,pods,slices):
    ready_pods=sum(p.metadata.deletion_timestamp is None and
        any(c.type=="Ready" and c.status=="True" for c in (p.status.conditions or []))
        for p in pods)
    ports={(p.port,p.protocol or "TCP") for p in service.spec.ports or []}
    supporting=set()
    for port in service.spec.ports or []:
        if port.port==53 and ready_addresses(slices,port):
            supporting.add(port.protocol or "TCP")
    healthy=bool(pods) and ready_pods==len(pods) and {(53,"UDP"),(53,"TCP")}<=ports and {"UDP","TCP"}<=supporting and not service.spec.publish_not_ready_addresses
    return {"dns_pods":len(pods),"ready_dns_pods":ready_pods,"dns_ports_present":{p for p in ("UDP","TCP") if (53,p) in ports}=={"UDP","TCP"},
            "protocols_with_ready_endpoints":sorted(supporting),"healthy_api_evidence":healthy,
            "limitation":"API readiness is not DNS resolution or a Pod-perspective data-plane test."}

def fqdn(value):
    value=value.rstrip(".")
    if len(value)>253 or not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:[.][A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+",value):
        raise argparse.ArgumentTypeError("Supply an explicit fully qualified DNS name.")
    return value+"."

def dns_probe(resolver_ip,name,record_type):
    # Use the explicitly chosen IP; never consult the operator's default resolver.
    import dns.message
    import dns.query
    import dns.rcode
    import dns.rdatatype
    query=dns.message.make_query(name,record_type)
    try:
        response,used_tcp=dns.query.udp_with_fallback(query,resolver_ip,timeout=3)
        count=sum(len(rrset) for rrset in response.answer if rrset.rdtype==dns.rdatatype.from_text(record_type))
        rcode=dns.rcode.to_text(response.rcode())
        return {"rcode":rcode,"answer_count":count,"transport":"TCP" if used_tcp else "UDP",
                "healthy":rcode=="NOERROR" and count>0,"perspective":"operator host, not an in-cluster Pod"}
    except Exception:
        return {"healthy":False,"status":"query_failed_or_timed_out","perspective":"operator host"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--context",required=True);p.add_argument("--kubeconfig",required=True)
    p.add_argument("--namespace",type=dns_label,default="kube-system")
    p.add_argument("--name",type=dns_label,default="kube-dns",help="DNS Service name")
    p.add_argument("--pod-selector",default="k8s-app=kube-dns")
    p.add_argument("--resolver-ip",type=lambda x:str(ipaddress.ip_address(x)))
    p.add_argument("--query",type=fqdn)
    p.add_argument("--record-type",choices=("A","AAAA"),default="A")
    a=p.parse_args()
    if bool(a.resolver_ip)!=bool(a.query):p.error("Optional DNS probe requires both resolver IP and FQDN.")
    try:
        with api_client(a) as (sdk,api):
            core=sdk.CoreV1Api(api)
            service=core.read_namespaced_service(a.name,a.namespace,_request_timeout=TIMEOUT)
            pods=pages(core.list_namespaced_pod,a.namespace,label_selector=a.pod_selector)
            slices=endpoint_slices(sdk.DiscoveryV1Api(api),a.namespace,a.name)
        report=summarize(service,pods,slices)
        if a.resolver_ip:
            report["probe"]=dns_probe(a.resolver_ip,a.query,a.record_type)
        emit(report)
        return 0 if report["healthy_api_evidence"] and report.get("probe",{}).get("healthy",True) else 1
    except Exception as exc:return report_error(exc)

if __name__=="__main__":raise SystemExit(main())
