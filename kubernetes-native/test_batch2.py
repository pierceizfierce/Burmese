"""Batch 2 tests with synthetic API objects and optional real SDK contract checks."""
from types import SimpleNamespace as NS
from contextlib import contextmanager, redirect_stdout, redirect_stderr
import io
import unittest
from unittest.mock import MagicMock, patch
from namespace_manager import __main__ as namespace
from node_health_monitor import __main__ as nodes
from crashloop_diagnostics import __main__ as crash
try:
    from kubernetes import client
except ImportError:
    client=None

class NamespaceTests(unittest.TestCase):
    def test_restricted_labels(self):
        labels=namespace.manifest("atlas-demo","v1.34")["metadata"]["labels"]
        for mode in ("enforce","audit","warn"):
            self.assertEqual(labels[f"pod-security.kubernetes.io/{mode}"],"restricted")
            self.assertEqual(labels[f"pod-security.kubernetes.io/{mode}-version"],"v1.34")
    def test_reject_protected_namespace(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            namespace.parse(["--name","kube-system"])
    def test_reject_unconfirmed_apply(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            namespace.parse(["--name","atlas-demo","--mode","apply","--context","lab","--kubeconfig","mock"])
    def test_render_never_connects(self):
        with patch("namespace_manager.__main__.api_client") as api, redirect_stdout(io.StringIO()):
            self.assertEqual(namespace.execute(namespace.parse(["--name","atlas-demo"])),0)
        api.assert_not_called()
    def test_dry_run_contract(self):
        a=namespace.parse(["--name","atlas-demo","--mode","dry-run","--kubeconfig","mock","--context","lab"])
        sdk=MagicMock()
        sdk.CoreV1Api.return_value.create_namespace.return_value=NS(metadata=NS(name="atlas-demo"))
        @contextmanager
        def fake(_): yield sdk, MagicMock()
        with patch("namespace_manager.__main__.api_client",fake), redirect_stdout(io.StringIO()):
            self.assertEqual(namespace.execute(a),0)
        self.assertEqual(sdk.CoreV1Api.return_value.create_namespace.call_args.kwargs["dry_run"],"All")

def node(**conditions):
    states={"Ready":"True","MemoryPressure":"False","DiskPressure":"False","PIDPressure":"False"}
    states.update(conditions)
    return NS(metadata=NS(name="mock-node"),spec=NS(unschedulable=False),
              status=NS(conditions=[NS(type=k,status=v) for k,v in states.items()]))
class NodeTests(unittest.TestCase):
    def test_healthy(self):
        self.assertTrue(nodes.assess(node())["healthy"])
    def test_pressure(self):
        row=nodes.assess(node(MemoryPressure="True"))
        self.assertFalse(row["healthy"])
        self.assertIn("MemoryPressure=True",row["issues"])
    def test_unknown_ready(self):
        self.assertFalse(nodes.assess(node(Ready="Unknown"))["healthy"])
    def test_missing_conditions(self):
        n=node();n.status.conditions=[]
        self.assertFalse(nodes.assess(n)["healthy"])
    def test_cordon_not_failure(self):
        n=node();n.spec.unschedulable=True
        self.assertTrue(nodes.assess(n)["healthy"])
        self.assertTrue(nodes.assess(n)["cordoned"])
    def test_empty_cluster_not_healthy(self):
        self.assertFalse(nodes.summarize([])["healthy"])
    def test_page_limit_and_token(self):
        core=MagicMock()
        core.list_node.side_effect=[NS(items=[node()],metadata=NS(_continue="next")),NS(items=[node()],metadata=NS(_continue=None))]
        rows=nodes.collect(core)
        self.assertEqual(len(rows),2)
        self.assertEqual(core.list_node.call_args.kwargs["_continue"],"next")
    def test_repeated_token(self):
        core=MagicMock()
        core.list_node.return_value=NS(items=[],metadata=NS(_continue="repeat"))
        with self.assertRaises(ValueError): nodes.collect(core)

def pod(phase="Running",ready="True",waiting=None,restarts=0,terminated=None):
    c=NS(name="web",ready=ready=="True",restart_count=restarts,
         state=NS(waiting=NS(reason=waiting) if waiting else None,
                  terminated=NS(reason="Error",exit_code=terminated) if terminated is not None else None,
                  running=NS() if not waiting and terminated is None else None),
         last_state=NS(terminated=NS(reason="OOMKilled",exit_code=137) if restarts else None))
    return NS(metadata=NS(name="mock-pod",uid="mock-uid"),
        status=NS(phase=phase,conditions=[NS(type="Ready",status=ready)],container_statuses=[c],
                  init_container_statuses=[],ephemeral_container_statuses=[]))
class CrashTests(unittest.TestCase):
    def test_current_crash(self):
        self.assertEqual(crash.analyze(pod(waiting="CrashLoopBackOff",ready="False"))["status"],"CURRENT_FAILURE")
    def test_image_pull(self):
        self.assertEqual(crash.analyze(pod(waiting="ImagePullBackOff",ready="False"))["status"],"CURRENT_FAILURE")
    def test_history_is_not_current_failure(self):
        report=crash.analyze(pod(restarts=2))
        self.assertEqual(report["status"],"READY_WITH_RESTART_HISTORY")
        self.assertEqual(report["containers"][0]["last_exit_code"],137)
    def test_successful_job(self):
        self.assertEqual(crash.analyze(pod(phase="Succeeded",ready="False",terminated=0))["status"],"COMPLETED")
    def test_pending(self):
        self.assertEqual(crash.analyze(pod(phase="Pending",ready="False"))["status"],"NOT_READY")
    def test_nonzero_current_exit(self):
        self.assertEqual(crash.analyze(pod(terminated=137,ready="False"))["status"],"CURRENT_FAILURE")
    def test_event_uid_scope(self):
        core=MagicMock()
        core.list_namespaced_event.side_effect=[NS(items=[NS(reason="BackOff")],metadata=NS(_continue="next")),
                                               NS(items=[NS(reason="BackOff")],metadata=NS(_continue=None))]
        self.assertEqual(crash.event_reasons(core,"atlas-demo","mock-uid"),{"BackOff":2})
        self.assertEqual(core.list_namespaced_event.call_args.kwargs["field_selector"],"involvedObject.uid=mock-uid")
    def test_missing_uid(self):
        with self.assertRaises(ValueError): crash.event_reasons(MagicMock(),"atlas-demo",None)

@unittest.skipUnless(client is not None,"Install pinned SDK for contract tests")
class SDKContractTests(unittest.TestCase):
    def test_namespace_and_node_contract(self):
        api=MagicMock()
        core=client.CoreV1Api(api)
        core.create_namespace({},dry_run="All",_request_timeout=(5,30))
        self.assertIn(("dryRun","All"),api.call_api.call_args.args[3])
        core.list_node(limit=100,_continue="mock",_request_timeout=(5,30))
        self.assertIn(("continue","mock"),api.call_api.call_args.args[3])
    def test_events_contract(self):
        api=MagicMock()
        core=client.CoreV1Api(api)
        core.read_namespaced_pod("web","atlas-demo",_request_timeout=(5,30))
        core.list_namespaced_event("atlas-demo",field_selector="involvedObject.uid=mock",limit=100,_request_timeout=(5,30))
        self.assertIn(("fieldSelector","involvedObject.uid=mock"),api.call_api.call_args.args[3])
if __name__=="__main__":
    unittest.main()
