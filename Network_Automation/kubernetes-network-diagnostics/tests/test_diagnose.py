import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import diagnose as d


class DiagnosticsTests(unittest.TestCase):
    def test_demo(self):
        r = d.diagnose(d.demo_reader, "demo", "demo")
        self.assertEqual(r["summary"], {"PASS": 5, "WARN": 2, "UNKNOWN": 0, "INFO": 2})

    def test_slice_join_and_conditions(self):
        svc = {"metadata": {"name": "web"}}
        slices = [
            {
                "metadata": {"labels": {"kubernetes.io/service-name": "web"}},
                "endpoints": [
                    {"addresses": ["a"]},
                    {"addresses": ["b"], "conditions": {"ready": False}},
                    {"addresses": ["c"], "conditions": {"terminating": True}},
                    {"addresses": []},
                ],
            },
            {
                "metadata": {"labels": {"kubernetes.io/service-name": "other"}},
                "endpoints": [{"addresses": ["d"]}],
            },
        ]
        self.assertEqual(d.endpoints(svc, slices), (1, 4, 1))

    def test_api_denied_is_unknown_and_redacted(self):
        def fetch(kind, ns, selector):
            if kind == "slices":
                exc = RuntimeError("secret-token")
                exc.status = 403
                raise exc
            return d.demo_reader(kind, ns, selector)

        r = d.diagnose(fetch, "demo", "demo")
        self.assertGreater(r["summary"]["UNKNOWN"], 0)
        self.assertNotIn("secret-token", json.dumps(r))
        self.assertTrue(
            all(
                f["status"] == "UNKNOWN"
                for f in r["findings"]
                if f["check"] == "service"
            )
        )

    def test_external_name(self):
        r = {"findings": []}
        d.service_check(
            r,
            {"metadata": {"name": "external"}, "spec": {"type": "ExternalName"}},
            None,
        )
        self.assertEqual(r["findings"][0]["status"], "INFO")

    def test_completed_pod(self):
        def fetch(kind, ns, selector):
            if kind == "pods" and ns == "demo":
                return [{"metadata": {"name": "job"}, "status": {"phase": "Succeeded"}}]
            return d.demo_reader(kind, ns, selector)

        r = d.diagnose(fetch, "demo", "demo")
        self.assertEqual(
            next(f["status"] for f in r["findings"] if f["resource"] == "job"), "INFO"
        )

    def test_pagination_and_scope(self):
        api, client = Mock(), Mock()
        api.sanitize_for_serialization.side_effect = lambda x: x
        method = client.CoreV1Api.return_value.list_namespaced_pod
        method.side_effect = [
            SimpleNamespace(items=[1], metadata=SimpleNamespace(_continue="next")),
            SimpleNamespace(items=[2], metadata=SimpleNamespace(_continue=None)),
        ]
        reader = d.KubernetesReader(api, client, 20)
        self.assertEqual(reader("pods", "demo", "app=dns"), [1, 2])
        self.assertEqual(
            method.call_args_list[1].kwargs,
            dict(
                namespace="demo",
                label_selector="app=dns",
                limit=500,
                _request_timeout=(5, 20),
                _continue="next",
            ),
        )

    def test_report_and_no_overwrite(self):
        with (
            TemporaryDirectory() as tmp,
            redirect_stdout(StringIO()),
            redirect_stderr(StringIO()),
        ):
            path = Path(tmp) / "out.json"
            args = ["--demo", "--namespace", "demo", "--output", str(path)]
            self.assertEqual(d.main(args), 1)
            original = path.read_text()
            self.assertEqual(json.loads(original)["context"], "OFFLINE-DEMO")
            self.assertEqual(d.main(args), 2)
            self.assertEqual(path.read_text(), original)

    def test_context_required(self):
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as error:
            d.main(["--namespace", "demo"])
        self.assertEqual(error.exception.code, 2)

    def test_dns_missing(self):
        def fetch(kind, ns, selector):
            if ns == "kube-system":
                return []
            return d.demo_reader(kind, ns, selector)

        r = d.diagnose(fetch, "demo", "demo")
        self.assertEqual(
            [f["status"] for f in r["findings"] if f["check"].startswith("dns")],
            ["WARN", "WARN"],
        )


if __name__ == "__main__":
    unittest.main()
