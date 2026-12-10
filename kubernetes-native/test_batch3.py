"""Batch 3 offline tests. SDK transport and DNS responses are mocked."""
from types import SimpleNamespace as NS
from unittest.mock import MagicMock,patch
import unittest
import argparse
from batch3_common import pages,ready_addresses
from dns_analyzer import __main__ as dns_tool
from network_policy_analyzer import __main__ as np
from ingress_diagnostics import __main__ as ing
try:
    import dns.message
    import dns.rrset
    import dns.query
    import dns.rcode
    import dns.exception
    has_dns=True
except ImportError:has_dns=False
try:
    from kubernetes import client
except ImportError:client=None

def port(name,number,target,protocol="TCP"):
    return NS(name=name,port=number,target_port=target,protocol=protocol)
def slice_(name,number,protocol="TCP",ready=True,terminating=False):
    return NS(ports=[NS(name=name,port=number,protocol=protocol)],
              endpoints=[NS(conditions=NS(ready=ready,terminating=terminating),addresses=["192.0.2.10"])])
def svc(ports,kind="ClusterIP",publish=False):
    return NS(spec=NS(type=kind,ports=ports,publish_not_ready_addresses=publish))
def pod_ready(ready=True):
    return NS(metadata=NS(deletion_timestamp=None),status=NS(conditions=[NS(type="Ready",status="True" if ready else "False")]))

class SharedTests(unittest.TestCase):
    def test_token_not_page_length(self):
        f=MagicMock(side_effect=[NS(items=[],metadata=NS(_continue="next")),NS(items=[1],metadata=NS(_continue=None))])
        self.assertEqual(pages(f,"atlas-demo"),[1])
        self.assertEqual(f.call_args.kwargs["_continue"],"next")
    def test_repeated_token(self):
        f=MagicMock(return_value=NS(items=[],metadata=NS(_continue="repeat")))
        with self.assertRaises(ValueError):pages(f)
    def test_endpoint_port_matching(self):
        self.assertEqual(ready_addresses([slice_("web",8081)],port("web",80,8080)),set())
        self.assertEqual(ready_addresses([slice_("web",8080)],port("web",80,8080)),{"192.0.2.10"})
    def test_terminating_endpoint(self):
        self.assertFalse(ready_addresses([slice_("web",8080,terminating=True)]))

class DNSTests(unittest.TestCase):
    def test_complete_evidence(self):
        service=svc([port("dns",53,53,"UDP"),port("dns-tcp",53,53)])
        report=dns_tool.summarize(service,[pod_ready()],[slice_("dns",53,"UDP"),slice_("dns-tcp",53)])
        self.assertTrue(report["healthy_api_evidence"])
    def test_missing_tcp_endpoint_not_healthy(self):
        service=svc([port("dns",53,53,"UDP"),port("dns-tcp",53,53)])
        self.assertFalse(dns_tool.summarize(service,[pod_ready()],[slice_("dns",53,"UDP")])["healthy_api_evidence"])
    def test_unready_pod(self):
        service=svc([port("dns",53,53,"UDP"),port("dns-tcp",53,53)])
        self.assertFalse(dns_tool.summarize(service,[pod_ready(False)],[slice_("dns",53,"UDP"),slice_("dns-tcp",53)])["healthy_api_evidence"])
    def test_fqdn(self):
        self.assertEqual(dns_tool.fqdn("web.atlas-demo.svc.cluster.local"),"web.atlas-demo.svc.cluster.local.")
        with self.assertRaises(argparse.ArgumentTypeError):dns_tool.fqdn("web")
    @unittest.skipUnless(has_dns,"Install dnspython for DNS contract test")
    def test_success_tcp_fallback(self):
        response=dns.message.make_response(dns.message.make_query("web.example.com.","A"))
        response.answer.append(dns.rrset.from_text("web.example.com.",60,"IN","A","192.0.2.10"))
        with patch("dns.query.udp_with_fallback",return_value=(response,True)) as query:
            report=dns_tool.dns_probe("192.0.2.53","web.example.com.","A")
        self.assertTrue(report["healthy"]);self.assertEqual(report["transport"],"TCP")
        self.assertEqual(query.call_args.args[1],"192.0.2.53")
    @unittest.skipUnless(has_dns,"Install dnspython for DNS contract test")
    def test_nxdomain(self):
        response=dns.message.make_response(dns.message.make_query("web.example.com.","A"))
        response.set_rcode(dns.rcode.NXDOMAIN)
        with patch("dns.query.udp_with_fallback",return_value=(response,False)):
            self.assertFalse(dns_tool.dns_probe("192.0.2.53","web.example.com.","A")["healthy"])
    @unittest.skipUnless(has_dns,"Install dnspython for DNS contract test")
    def test_timeout(self):
        with patch("dns.query.udp_with_fallback",side_effect=dns.exception.Timeout):
            self.assertFalse(dns_tool.dns_probe("192.0.2.53","web.example.com.","A")["healthy"])

def pod(namespace,label,hostnetwork=False):
    return {"metadata":{"namespace":namespace,"labels":{"app":label}},
            "spec":{"host_network":hostnetwork,"containers":[{"ports":[{"name":"http","protocol":"TCP","container_port":8080}]}]}}
def policy(namespace,direction,rules,selector=None):
    spec={"pod_selector":selector or {},"policy_types":[direction],direction.lower():rules}
    return {"metadata":{"namespace":namespace},"spec":spec}
def flow(source,dest,source_policies=None,dest_policies=None,number=8080,protocol="TCP"):
    return np.analyze(source,dest,{"team":"frontend"},{"team":"backend"},source_policies or [],dest_policies or [],number,protocol)
class PolicyTests(unittest.TestCase):
    def setUp(self):self.src=pod("front","client");self.dst=pod("back","web")
    def test_unisolated(self):self.assertEqual(flow(self.src,self.dst)["status"],np.ALLOW)
    def test_default_deny(self):
        self.assertEqual(flow(self.src,self.dst,dest_policies=[policy("back","Ingress",[])])["status"],np.DENY)
    def test_namespace_and_pod_selector(self):
        rule={"_from":[{"namespace_selector":{"match_labels":{"team":"frontend"}},"pod_selector":{"match_labels":{"app":"client"}}}],"ports":[{"port":8080}]}
        self.assertEqual(flow(self.src,self.dst,dest_policies=[policy("back","Ingress",[rule])])["status"],np.ALLOW)
        self.assertEqual(flow(pod("front","wrong"),self.dst,dest_policies=[policy("back","Ingress",[rule])])["status"],np.DENY)
    def test_pod_selector_is_same_namespace_only(self):
        rule={"_from":[{"pod_selector":{"match_labels":{"app":"client"}}}]}
        self.assertEqual(flow(self.src,self.dst,dest_policies=[policy("back","Ingress",[rule])])["status"],np.DENY)
    def test_egress_must_also_allow(self):
        self.assertEqual(flow(self.src,self.dst,source_policies=[policy("front","Egress",[])],dest_policies=[policy("back","Ingress",[{}])])["status"],np.DENY)
    def test_policies_are_additive(self):
        self.assertEqual(flow(self.src,self.dst,dest_policies=[policy("back","Ingress",[]),policy("back","Ingress",[{}])])["status"],np.ALLOW)
    def test_ipblock_uncertain(self):
        rule={"_from":[{"ip_block":{"cidr":"192.0.2.0/24"}}]}
        self.assertEqual(flow(self.src,self.dst,dest_policies=[policy("back","Ingress",[rule])])["status"],np.UNKNOWN)
    def test_named_port(self):
        self.assertEqual(flow(self.src,self.dst,dest_policies=[policy("back","Ingress",[{"ports":[{"port":"http"}]}])])["status"],np.ALLOW)
        self.assertEqual(flow(self.src,self.dst,dest_policies=[policy("back","Ingress",[{"ports":[{"port":"unknown"}]}])])["status"],np.UNKNOWN)
    def test_range_protocol(self):
        rule={"ports":[{"port":8000,"end_port":8100,"protocol":"TCP"}]}
        self.assertEqual(flow(self.src,self.dst,dest_policies=[policy("back","Ingress",[rule])])["status"],np.ALLOW)
        self.assertEqual(flow(self.src,self.dst,dest_policies=[policy("back","Ingress",[rule])],protocol="UDP")["status"],np.DENY)
    def test_hostnetwork_unknown(self):
        self.assertEqual(flow(pod("front","client",True),self.dst)["status"],np.UNKNOWN)
    def test_match_expressions(self):
        self.assertTrue(np.selector_matches({"match_expressions":[{"key":"x","operator":"DoesNotExist"},{"key":"app","operator":"In","values":["client"]}]},{"app":"client"}))

class IngressTests(unittest.TestCase):
    def test_named_service_port(self):
        service=svc([port("http",80,8080)])
        self.assertEqual(ing.backend_evidence(service,[slice_("http",8080)],"http")["status"],"READY_ENDPOINTS")
    def test_missing_port(self):
        self.assertEqual(ing.backend_evidence(svc([port("http",80,8080)]),[],81)["status"],"MISSING_SERVICE_PORT")
    def test_no_ready_endpoints(self):
        self.assertEqual(ing.backend_evidence(svc([port("http",80,8080)]),[slice_("http",8080,ready=False)],80)["status"],"NO_READY_ENDPOINTS")
    def test_external_name_unknown(self):
        self.assertEqual(ing.backend_evidence(svc([],kind="ExternalName"),[],80)["status"],"UNKNOWN")
    def test_route_default_and_resource(self):
        http=NS(paths=[NS(path="/",backend=NS(service=NS(name="web",port=NS(number=80,name=None))))])
        resource=NS(service=None)
        ingress=NS(spec=NS(default_backend=resource,rules=[NS(host="web.example.com",http=http)]))
        self.assertEqual(ing.backends(ingress),[{"host":None,"path":"default","service":None,"port":None},{"host":"web.example.com","path":"/","service":"web","port":80}])

@unittest.skipUnless(client is not None,"Install pinned Kubernetes SDK")
class SDKTests(unittest.TestCase):
    def test_api_methods(self):
        transport=MagicMock();core=client.CoreV1Api(transport);net=client.NetworkingV1Api(transport)
        core.list_namespaced_pod("atlas-demo",label_selector="k8s-app=kube-dns",limit=100,_continue="next",_request_timeout=(5,30))
        net.list_namespaced_network_policy("atlas-demo",limit=100,_continue="next",_request_timeout=(5,30))
        net.read_namespaced_ingress("web","atlas-demo",_request_timeout=(5,30))
        self.assertEqual(transport.call_api.call_count,3)
    def test_sdk_ingress_peer_serialization(self):
        rule=client.V1NetworkPolicyIngressRule(_from=[client.V1NetworkPolicyPeer(pod_selector=client.V1LabelSelector(match_labels={"app":"client"}))])
        data=rule.to_dict()
        self.assertEqual(data["_from"][0]["pod_selector"]["match_labels"],{"app":"client"})
if __name__=="__main__":unittest.main()
