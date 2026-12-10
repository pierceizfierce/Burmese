from pathlib import Path
import json,unittest
from azure_vnet_peering_auditor.__main__ import analyze as peering
from azure_expressroute_diagnostics.__main__ import analyze as express
from azure_network_watcher_next_hop.__main__ import analyze as hop
from azure_firewall_log_analyzer.__main__ import analyze as logs,firewall_id
from azure_private_dns_troubleshooter.__main__ import analyze as dns
from gcp_cloud_router_health.__main__ import analyze as router
root=Path(__file__).parent
def f(n):return json.loads((root/n/"mock.json").read_text())
class Tests(unittest.TestCase):
 def test_peering(self):self.assertEqual(peering(f("azure_vnet_peering_auditor"))["status"],"REVIEW")
 def test_empty_peering(self):self.assertEqual(peering([])["status"],"UNKNOWN")
 def test_express(self):self.assertTrue(express(f("azure_expressroute_diagnostics"))["healthy"])
 def test_express_missing(self):self.assertFalse(express({})["healthy"])
 def test_hop(self):self.assertEqual(hop(f("azure_network_watcher_next_hop"))["next_hop_type"],"VirtualAppliance")
 def test_blackhole(self):self.assertEqual(hop({"nextHopType":"None"})["status"],"NO_ROUTE_OR_UNKNOWN")
 def test_logs(self):self.assertEqual(logs(f("azure_firewall_log_analyzer"))["protocol_counts"][0]["denied"],12)
 def test_log_table(self):
  self.assertEqual(logs({"tables":[{"columns":[{"name":"Protocol"},{"name":"Total"},{"name":"Denied"}],"rows":[["TCP",5,2]]}]})["protocol_counts"][0]["denied"],2)
 def test_empty_logs(self):self.assertEqual(logs([])["status"],"NO_EVIDENCE")
 def test_invalid_counts(self):
  with self.assertRaises(ValueError):logs([{"Protocol":"TCP","Total":1,"Denied":2}])
 def test_dns(self):
  d=f("azure_private_dns_troubleshooter");self.assertTrue(dns(d,d["links"][0]["virtualNetwork"]["id"])["healthy"])
 def test_dns_wrong_vnet(self):self.assertFalse(dns(f("azure_private_dns_troubleshooter"),"other")["healthy"])
 def test_router(self):self.assertFalse(router(f("gcp_cloud_router_health"),2)["healthy"])
 def test_router_healthy(self):self.assertTrue(router({"result":{"bgpPeerStatus":[{"status":"UP"},{"status":"UP"}]}},2)["healthy"])
if __name__=="__main__":unittest.main()
