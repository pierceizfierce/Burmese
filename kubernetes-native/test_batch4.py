from datetime import datetime,timezone
from types import SimpleNamespace as NS
from unittest.mock import MagicMock
import unittest
from resource_utilization_monitor.__main__ import analyze,quantity
from deployment_rollback_manager.__main__ import select_image,patch_body
old="repo.example/web@sha256:"+"a"*64
new="repo.example/web@sha256:"+"b"*64
def deployment():
 return NS(metadata=NS(labels={"managed-by":"atlas-lab"},annotations={"deployment.kubernetes.io/revision":"2"},uid="mock",resource_version="123"),spec=NS(template=NS(spec=NS(containers=[NS(name="web",image=new)]))))
def replica():
 return NS(metadata=NS(owner_references=[NS(uid="mock",kind="Deployment",controller=True)],annotations={"deployment.kubernetes.io/revision":"1"}),spec=NS(template=NS(spec=NS(containers=[NS(name="web",image=old)]))))
class Tests(unittest.TestCase):
 def test_quantity(self):
  self.assertEqual(quantity("500m"),quantity("0.5"));self.assertEqual(quantity("1024Mi"),quantity("1Gi"))
 def test_metric_high(self):
  pod=NS(spec=NS(containers=[NS(name="web",resources=NS(requests={"cpu":"100m","memory":"64Mi"}))]))
  report=analyze(pod,{"timestamp":"2026-01-01T00:00:00Z","containers":[{"name":"web","usage":{"cpu":"95m","memory":"32Mi"}}]},now=datetime(2026,1,1,tzinfo=timezone.utc))
  self.assertFalse(report["healthy"]);self.assertEqual(report["checks"][0]["status"],"HIGH")
 def test_missing_requests(self):
  pod=NS(spec=NS(containers=[NS(name="web",resources=None)]))
  self.assertFalse(analyze(pod,{"timestamp":"2026-01-01T00:00:00Z","containers":[]},now=datetime(2026,1,1,tzinfo=timezone.utc))["healthy"])
 def test_rollback(self):
  self.assertEqual(select_image(deployment(),[replica()],1,"web",new),(0,old))
 def test_wrong_owner(self):
  rs=replica();rs.metadata.owner_references[0].uid="other"
  with self.assertRaises(ValueError):select_image(deployment(),[rs],1,"web",new)
 def test_drift(self):
  with self.assertRaises(ValueError):select_image(deployment(),[replica()],1,"web",old)
 def test_patch(self):
  body=patch_body(deployment(),0,"web",new,old);self.assertEqual(body[0]["op"],"test");self.assertEqual(body[-1]["value"],old)
 def test_sdk_patch_contract(self):
  from kubernetes import client
  api=client.ApiClient();api.call_api=MagicMock()
  client.AppsV1Api(api).patch_namespaced_deployment("web","atlas-demo",patch_body(deployment(),0,"web",new,old),dry_run="All")
  self.assertEqual(api.call_api.call_args.args[4]["Content-Type"],"application/json-patch+json")
  self.assertIn(("dryRun","All"),api.call_api.call_args.args[3])
if __name__=="__main__":unittest.main()
