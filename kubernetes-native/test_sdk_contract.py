"""Verify generated SDK methods against the real pinned client, with mock HTTP transport."""
import importlib.util
import unittest
from unittest.mock import MagicMock
try:
    from kubernetes import client
except ImportError:
    client = None

@unittest.skipUnless(client is not None, "Optional installed Kubernetes SDK required")
class SDKContractTests(unittest.TestCase):
    def test_generated_api_accepts_dry_run(self):
        api = MagicMock()
        core = client.CoreV1Api(api)
        apps = client.AppsV1Api(api)
        core.create_namespaced_pod("atlas-demo", {}, dry_run="All", _request_timeout=(5,30))
        core.create_namespaced_service("atlas-demo", {}, dry_run="All", _request_timeout=(5,30))
        apps.create_namespaced_deployment("atlas-demo", {}, dry_run="All", _request_timeout=(5,30))
        apps.patch_namespaced_deployment_scale("web","atlas-demo",{},dry_run="All",_request_timeout=(5,30))
        self.assertEqual(api.call_api.call_count,4)
        for call in api.call_api.call_args_list:
            self.assertIn(("dryRun","All"), call.args[3])

    def test_endpoint_slice_pagination_contract(self):
        api = MagicMock()
        client.DiscoveryV1Api(api).list_namespaced_endpoint_slice(
            "atlas-demo", label_selector="kubernetes.io/service-name=web",
            limit=100,_continue="mock-next",_request_timeout=(5,30))
        self.assertIn(("continue","mock-next"),api.call_api.call_args.args[3])
        self.assertIn(("limit",100),api.call_api.call_args.args[3])

    def test_insecure_kubeconfig_rejected_before_api_use(self):
        import tempfile
        import json
        from pathlib import Path
        from types import SimpleNamespace
        import kube_common
        config = {
            "apiVersion":"v1","kind":"Config",
            "clusters":[{"name":"mock","cluster":{"server":"https://192.0.2.10","insecure-skip-tls-verify":True}}],
            "contexts":[{"name":"atlas-lab","context":{"cluster":"mock","user":"mock"}}],
            "current-context":"atlas-lab","users":[{"name":"mock","user":{}}],
        }
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "mock-kubeconfig.json"
            path.write_text(json.dumps(config),encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"insecure"):
                with kube_common.api_client(SimpleNamespace(kubeconfig=str(path),context="atlas-lab")):
                    self.fail("Insecure client was constructed")

if __name__ == "__main__":
    unittest.main()
