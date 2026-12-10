import ipaddress,json,unittest
from pathlib import Path
from unittest.mock import patch,MagicMock
from types import SimpleNamespace as NS
import cloud_common as c
from azure_effective_routes.__main__ import analyze as routes
from azure_nsg_security.__main__ import analyze as nsg
from azure_vpn_health.__main__ import analyze as vpn
from gcp_vpc_routes.__main__ import analyze as gcp
root=Path(__file__).parent
def fixture(n):return json.loads((root/n/"mock.json").read_text())
class CloudTests(unittest.TestCase):
 def test_longest_prefix(self):
  self.assertEqual(routes(fixture("azure_effective_routes"),ipaddress.ip_address("10.90.10.1"))["candidates"][0]["prefix"],"10.90.10.0/24")
 def test_no_match(self):self.assertEqual(routes([],ipaddress.ip_address("192.0.2.1"))["status"],"NO_MATCH")
 def test_inactive(self):
  self.assertFalse(routes([{"state":"Invalid","addressPrefix":["0.0.0.0/0"]}],ipaddress.ip_address("192.0.2.1"))["candidates"])
 def test_nsg(self):self.assertEqual(nsg(fixture("azure_nsg_security"))["status"],"REVIEW")
 def test_empty_nsg(self):self.assertEqual(nsg([])["status"],"UNKNOWN")
 def test_vpn(self):self.assertFalse(vpn(fixture("azure_vpn_health"),2)["healthy"])
 def test_vpn_healthy(self):self.assertTrue(vpn([{"state":"Connected"},{"state":"Connected"}],2)["healthy"])
 def test_gcp_exact_scope(self):
  self.assertTrue(gcp(fixture("gcp_vpc_routes"),"atlas-example-lab","atlas-vpc",ipaddress.ip_address("10.90.10.1"))["candidates"])
  self.assertFalse(gcp(fixture("gcp_vpc_routes"),"atlas-example-lab","other",ipaddress.ip_address("10.90.10.1"))["candidates"])
 def test_fixture_skips_cli(self):
  with patch("cloud_common.subprocess.run") as run:c.load(NS(fixture=root/"azure_vpn_health/mock.json"),[]);run.assert_not_called()
 def test_cli_error(self):
  with patch("cloud_common.subprocess.run",return_value=MagicMock(returncode=1)):
   with self.assertRaises(RuntimeError):c.load(NS(fixture=None),["az","network"])
if __name__=="__main__":unittest.main()
