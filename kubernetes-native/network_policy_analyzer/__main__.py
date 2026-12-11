"""Evaluate standard NetworkPolicy intent for an explicit Pod-to-Pod flow."""
import argparse
from kube_common import api_client,dns_label,port,emit,report_error,TIMEOUT
from batch3_common import pages

ALLOW,DENY,UNKNOWN="ALLOW","DENY","UNKNOWN"

def selector_matches(selector,labels):
    if selector is None:return True
    labels=labels or {}
    for key,value in (selector.get("match_labels") or {}).items():
        if labels.get(key)!=value:return False
    for expression in selector.get("match_expressions") or []:
        key,op=expression["key"],expression["operator"]
        values=expression.get("values") or []
        present=key in labels
        if op=="In" and (not present or labels[key] not in values):return False
        if op=="NotIn" and present and labels[key] in values:return False
        if op=="Exists" and not present:return False
        if op=="DoesNotExist" and present:return False
        if op not in {"In","NotIn","Exists","DoesNotExist"}:raise ValueError("Unsupported selector operator.")
    return True

def or_states(states):
    return ALLOW if ALLOW in states else UNKNOWN if UNKNOWN in states else DENY

def and_states(a,b):
    return DENY if DENY in (a,b) else UNKNOWN if UNKNOWN in (a,b) else ALLOW

def peer_match(peer,pod,ns_labels,policy_namespace):
    # NAT and plugin-specific Pod IP treatment make ipBlock ambiguous for Pod-to-Pod flows.
    if peer.get("ip_block") is not None:return UNKNOWN
    ps=peer.get("pod_selector"); ns=peer.get("namespace_selector")
    if ps is None and ns is None:return UNKNOWN
    if ns is not None and not selector_matches(ns,ns_labels):return DENY
    if ns is None and pod["metadata"]["namespace"]!=policy_namespace:return DENY
    return ALLOW if selector_matches(ps,pod["metadata"].get("labels")) else DENY

def port_match(rule_port,target,number,protocol):
    if (rule_port.get("protocol") or "TCP")!=protocol:return DENY
    value=rule_port.get("port")
    if value is None:return ALLOW
    if isinstance(value,int):
        return ALLOW if value<=number<=(rule_port.get("end_port") or value) else DENY
    # Named ports are resolved against the destination Pod's declared ports.
    matched=[p.get("container_port") for c in target["spec"].get("containers") or []
             for p in c.get("ports") or [] if p.get("name")==value and (p.get("protocol") or "TCP")==protocol]
    if not matched or len(set(matched))!=1:return UNKNOWN
    return ALLOW if number in matched else DENY

def direction(policies,selected,peer,peer_ns_labels,target,number,protocol,kind):
    chosen=[]
    for policy in policies:
        spec=policy["spec"]
        types=spec.get("policy_types") or (["Ingress","Egress"] if spec.get("egress") else ["Ingress"])
        if kind in types and selector_matches(spec.get("pod_selector"),selected["metadata"].get("labels")):
            chosen.append(policy)
    if not chosen:return ALLOW,0  # Direction is not isolated by standard NetworkPolicy.
    outcomes=[]
    field="from" if kind=="Ingress" else "to"
    for policy in chosen:
        for rule in policy["spec"].get(kind.lower()) or []:
            peers=rule.get(field) or rule.get("_from") or []
            port_rules=rule.get("ports") or []
            peer_state=or_states([peer_match(p,peer,peer_ns_labels,policy["metadata"]["namespace"]) for p in peers]) if peers else ALLOW
            port_state=or_states([port_match(p,target,number,protocol) for p in port_rules]) if port_rules else ALLOW
            outcomes.append(and_states(peer_state,port_state))
    return or_states(outcomes),len(chosen)

def analyze(source,destination,source_ns_labels,dest_ns_labels,source_policies,dest_policies,number,protocol):
    if source["spec"].get("host_network") or destination["spec"].get("host_network"):
        return {"status":UNKNOWN,"reason":"hostNetwork behavior is CNI-specific"}
    ingress,ni=direction(dest_policies,destination,source,source_ns_labels,destination,number,protocol,"Ingress")
    egress,ne=direction(source_policies,source,destination,dest_ns_labels,destination,number,protocol,"Egress")
    return {"status":and_states(ingress,egress),"ingress":ingress,"egress":egress,
            "ingress_policies":ni,"egress_policies":ne,
            "limitation":"Standard policy intent only; CNI enforcement, NAT, external policies, packet path and application are not verified."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--context",required=True);p.add_argument("--kubeconfig",required=True)
    for field in ("source-namespace","source-pod","destination-namespace","destination-pod"):
        p.add_argument("--"+field,type=dns_label,required=True)
    p.add_argument("--port",type=port,required=True)
    p.add_argument("--protocol",choices=("TCP","UDP","SCTP"),default="TCP")
    a=p.parse_args()
    try:
        with api_client(a) as (sdk,api):
            core=sdk.CoreV1Api(api); net=sdk.NetworkingV1Api(api)
            src=core.read_namespaced_pod(a.source_pod,a.source_namespace,_request_timeout=TIMEOUT).to_dict()
            dst=core.read_namespaced_pod(a.destination_pod,a.destination_namespace,_request_timeout=TIMEOUT).to_dict()
            ns_names={a.source_namespace,a.destination_namespace}
            labels={n:core.read_namespace(n,_request_timeout=TIMEOUT).metadata.labels or {} for n in ns_names}
            policies={n:[x.to_dict() for x in pages(net.list_namespaced_network_policy,n)] for n in ns_names}
        report=analyze(src,dst,labels[a.source_namespace],labels[a.destination_namespace],policies[a.source_namespace],policies[a.destination_namespace],a.port,a.protocol)
        emit(report)
        return 0 if report["status"]==ALLOW else 1
    except Exception as exc:return report_error(exc)
if __name__=="__main__":raise SystemExit(main())
