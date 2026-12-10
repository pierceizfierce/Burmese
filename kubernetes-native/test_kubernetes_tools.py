"""Offline unit tests: no kubeconfig, network requests, or cloud credentials."""
import argparse
from contextlib import contextmanager
import io
from types import SimpleNamespace as NS
import unittest
from unittest.mock import MagicMock, patch
from contextlib import redirect_stdout
import kube_common as common
from pod_creator.__main__ import manifest as pod_manifest
from deployment_manager.__main__ import manifest as deploy_manifest, scale
from service_manager.__main__ import manifest as service_manifest
from service_connectivity_analyzer.__main__ import analyze, collect

def args(**overrides):
    base = dict(name="web", namespace="atlas-demo", image="registry.example.invalid/web:v1",
                port=8080, replicas=2, selector="web", target_port=8080,
                mode="render", context="lab", confirm_context="lab", kubeconfig="safe")
    base.update(overrides)
    return NS(**base)

class ManifestTests(unittest.TestCase):
    def test_pod_security(self):
        spec = pod_manifest(args())["spec"]
        self.assertFalse(spec["automountServiceAccountToken"])
        self.assertTrue(spec["securityContext"]["runAsNonRoot"])
        self.assertEqual(spec["securityContext"]["seccompProfile"]["type"], "RuntimeDefault")
        self.assertEqual(spec["containers"][0]["securityContext"]["capabilities"]["drop"], ["ALL"])

    def test_rolling_deployment_selector(self):
        spec = deploy_manifest(args())["spec"]
        self.assertEqual(spec["replicas"], 2)
        self.assertEqual(spec["selector"]["matchLabels"], spec["template"]["metadata"]["labels"])
        self.assertEqual(spec["strategy"]["rollingUpdate"]["maxUnavailable"], 0)

    def test_service_only_internal(self):
        spec = service_manifest(args(port=80))["spec"]
        self.assertEqual(spec["type"], "ClusterIP")
        self.assertEqual(spec["selector"]["app"], "web")
        self.assertEqual(spec["ports"][0]["targetPort"], 8080)

    def test_validation(self):
        for value in ("UPPER", "-bad", "a/b"):
            with self.assertRaises(argparse.ArgumentTypeError):
                common.dns_label(value)
        for bad in ("0", "65536"):
            with self.assertRaises(argparse.ArgumentTypeError):
                common.port(bad)
        with self.assertRaises(argparse.ArgumentTypeError):
            common.replicas("11")

    def test_apply_requires_confirmation(self):
        p = MagicMock()
        common.validate_target(args(mode="apply", confirm_context="other"), p)
        p.error.assert_called()

    def test_unknown_digest_rejected(self):
        p = MagicMock()
        common.validate_target(args(mode="dry-run"), p)
        p.error.assert_called()

    def test_render_no_api(self):
        with patch("kube_common.api_client") as client, redirect_stdout(io.StringIO()):
            self.assertEqual(common.create(args(), pod_manifest(args()), "CoreV1Api", "create_namespaced_pod"), 0)
            client.assert_not_called()

    def test_create_dry_run(self):
        sdk = MagicMock()
        api = MagicMock()
        sdk.CoreV1Api.return_value.create_namespaced_pod.return_value = NS(metadata=NS(name="web"))
        @contextmanager
        def fake(_):
            yield sdk, api
        with patch("kube_common.api_client", fake), redirect_stdout(io.StringIO()):
            self.assertEqual(common.create(args(mode="dry-run"), pod_manifest(args()), "CoreV1Api", "create_namespaced_pod"), 0)
        call = sdk.CoreV1Api.return_value.create_namespaced_pod.call_args.kwargs
        self.assertEqual(call["dry_run"], "All")
        self.assertEqual(call["namespace"], "atlas-demo")
        self.assertEqual(call["_request_timeout"], common.TIMEOUT)

    def test_scale_ownership_gate(self):
        sdk = MagicMock()
        sdk.AppsV1Api.return_value.read_namespaced_deployment.return_value = NS(metadata=NS(labels={"app": "other"}))
        @contextmanager
        def fake(_):
            yield sdk, MagicMock()
        with patch("deployment_manager.__main__.api_client", fake), redirect_stdout(io.StringIO()):
            self.assertEqual(scale(args(mode="apply")), 2)
        sdk.AppsV1Api.return_value.patch_namespaced_deployment_scale.assert_not_called()

    def test_scale_dry_run_uses_resource_version(self):
        sdk = MagicMock()
        apps = sdk.AppsV1Api.return_value
        apps.read_namespaced_deployment.return_value = NS(metadata=NS(labels={"managed-by":"atlas-lab"},resource_version="123"))
        apps.patch_namespaced_deployment_scale.return_value = NS(spec=NS(replicas=2))
        @contextmanager
        def fake(_):
            yield sdk, MagicMock()
        with patch("deployment_manager.__main__.api_client", fake), redirect_stdout(io.StringIO()):
            self.assertEqual(scale(args(mode="dry-run")), 0)
        self.assertEqual(apps.patch_namespaced_deployment_scale.call_args.args[2]["metadata"]["resourceVersion"],"123")
        self.assertEqual(apps.patch_namespaced_deployment_scale.call_args.kwargs["dry_run"],"All")

    def test_protected_namespace(self):
        p = MagicMock()
        common.validate_target(args(namespace="kube-system"), p)
        p.error.assert_called()

    def test_error_body_is_not_printed(self):
        e = RuntimeError("private admission payload")
        e.status = 403
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(common.report_error(e),2)
        self.assertIn("RBAC denied",out.getvalue())
        self.assertNotIn("private admission payload",out.getvalue())

class EndpointTests(unittest.TestCase):
    def service(self, **kw):
        return NS(metadata=NS(name="web"), spec=NS(**dict(
            {"type":"ClusterIP","selector":{"app":"web"},"publish_not_ready_addresses":False}, **kw)))
    def endpoint(self, address, ready, terminating=False):
        return NS(addresses=[address], conditions=NS(ready=ready, terminating=terminating))
    def test_ready_dedup(self):
        t=self.endpoint("192.0.2.10", True)
        report=analyze(self.service(), [NS(endpoints=[t,t,self.endpoint("192.0.2.11",False)])])
        self.assertEqual((report["endpoint_addresses"],report["ready_addresses"]),(2,1))
        self.assertEqual(report["status"],"READY_ENDPOINTS")
    def test_terminating_not_ready(self):
        self.assertEqual(analyze(self.service(),[NS(endpoints=[self.endpoint("192.0.2.10",True,True)])])["status"],"NO_READY_ENDPOINTS")
    def test_publish_not_ready_unknown(self):
        self.assertEqual(analyze(self.service(publish_not_ready_addresses=True),[])["status"],"UNKNOWN")
    def test_external_name(self):
        self.assertEqual(analyze(self.service(type="ExternalName"),[])["status"],"NOT_APPLICABLE")
    def test_pagination(self):
        api=MagicMock()
        api.list_namespaced_endpoint_slice.side_effect=[NS(items=[1],metadata=NS(_continue="next")),NS(items=[2],metadata=NS(_continue=None))]
        self.assertEqual(collect(api,args()),[1,2])
        self.assertEqual(api.list_namespaced_endpoint_slice.call_args.kwargs["_continue"],"next")
    def test_empty(self):
        self.assertEqual(analyze(self.service(),[])["status"],"NO_READY_ENDPOINTS")

if __name__ == "__main__":
    unittest.main()
