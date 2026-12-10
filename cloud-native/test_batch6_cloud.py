from pathlib import Path
import json,unittest
from gcp_vpn_tunnel_monitor.__main__ import analyze as vpn
from gcp_firewall_auditor.__main__ import analyze as firewall
from azure_gcp_route_comparator.__main__ import analyze as compare
from multicloud_ipam_validator.__main__ import analyze as ipam
from multicloud_network_inventory.__main__ import analyze as inventory
from batch6_common import bounded
root=Path(__file__).parent
def f(n):return json.loads((root/n/"mock.json").read_text())
class Tests(unittest.TestCase):
 def test_vpn(self):self.assertTrue(vpn(f("gcp_vpn_tunnel_monitor"),2)["healthy"])
 def test_vpn_partial(self):self.assertFalse(vpn([{"status":"ESTABLISHED"}],2)["healthy"])
 def test_firewall_risk(self):self.assertEqual(firewall(f("gcp_firewall_auditor"),"atlas-example-lab","atlas-vpc")["status"],"REVIEW")
 def test_firewall_other(self):self.assertEqual(firewall(f("gcp_firewall_auditor"),"atlas-example-lab","other")["status"],"UNKNOWN")
 def test_disabled_rule(self):
  d=f("gcp_firewall_auditor");d[0]["disabled"]=True;self.assertEqual(firewall(d,"atlas-example-lab","atlas-vpc")["status"],"NO_PATTERN_MATCH")
 def test_compare(self):self.assertEqual(compare(f("azure_gcp_route_comparator"),"atlas-example-lab","atlas-vpc")["shared"],["10.90.0.0/16"])
 def test_compare_empty(self):self.assertEqual(compare({"azure":[],"gcp":[]},"p","v")["status"],"UNKNOWN")
 def test_overlap(self):self.assertEqual(ipam(f("multicloud_ipam_validator"))["status"],"OVERLAP")
 def test_clear(self):
  d=f("multicloud_ipam_validator");d["gcp"][0]["ipCidrRange"]="10.70.0.0/16";self.assertEqual(ipam(d)["status"],"CLEAR")
 def test_onprem(self):
  d=f("multicloud_ipam_validator");d["onprem"]=[{"name":"branch","cidr":"10.90.1.0/24"}];self.assertTrue(any("onprem" in x["left"]+x["right"] for x in ipam(d)["overlaps"]))
 def test_inventory(self):self.assertEqual(inventory(f("multicloud_network_inventory"))["address_ranges"],3)
 def test_incomplete(self):
  with self.assertRaises(ValueError):bounded({"value":[],"nextToken":"mock"})
 def test_cap(self):
  with self.assertRaises(ValueError):bounded([{}]*501)
if __name__=="__main__":unittest.main()
