import unittest
from types import SimpleNamespace as NS
from unittest.mock import MagicMock
from cluster_inventory_reporter.__main__ import analyze
class Tests(unittest.TestCase):
 def test_empty(self):self.assertEqual(analyze([],[],[],[])["status"],"UNKNOWN")
 def test_ready(self):
  n=NS(status=NS(conditions=[NS(type="Ready",status="True")]))
  p=NS(status=NS(phase="Running"));s=NS(spec=NS(type="ClusterIP"))
  d=NS(status=NS(available_replicas=2,observed_generation=3),spec=NS(replicas=2),metadata=NS(generation=3))
  out=analyze([n],[p],[s],[d]);self.assertEqual(out["ready_nodes"],1);self.assertEqual(out["ready_deployments"],1)
 def test_stale_deployment(self):
  d=NS(status=NS(available_replicas=2,observed_generation=2),spec=NS(replicas=2),metadata=NS(generation=3))
  self.assertEqual(analyze([],[],[],[d])["ready_deployments"],0)
 def test_sdk_contract(self):
  from kubernetes import client
  transport=MagicMock();client.CoreV1Api(transport).list_node(limit=100,_continue="next",_request_timeout=(5,30))
  self.assertIn(("continue","next"),transport.call_api.call_args.args[3])
if __name__=="__main__":unittest.main()
