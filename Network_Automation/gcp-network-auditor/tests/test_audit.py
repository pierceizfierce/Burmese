import json
import unittest
from unittest.mock import Mock
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import audit as a


def empty():
    return {kind: [] for kind in a.RESOURCES}


class AuditTests(unittest.TestCase):
    def test_demo(self):
        data = json.loads(
            (Path(a.__file__).parent / "examples/demo-inventory.json").read_text()
        )
        report = a.audit(data, "demo")
        self.assertEqual(report["summary"], dict(HIGH=2, MEDIUM=3, LOW=1, UNKNOWN=0))
        self.assertTrue(report["complete"])

    def test_firewall_semantics(self):
        data = empty()
        base = {
            "sourceRanges": ["0.0.0.0/0"],
            "allowed": [{"IPProtocol": "tcp", "ports": ["20-24"]}],
        }
        data["firewalls"] = [
            dict(base, name="range"),
            dict(base, name="disabled", disabled=True),
            dict(base, name="egress", direction="EGRESS"),
            dict(name="deny", sourceRanges=["0.0.0.0/0"], denied=base["allowed"]),
            dict(base, name="restricted", sourceRanges=["192.0.2.0/24"]),
            dict(name="implicit", allowed=[{"IPProtocol": "6"}]),
            dict(name="tagged", sourceTags=["approved"], allowed=base["allowed"]),
            dict(name="ipv6", sourceRanges=["::/0"], allowed=[{"IPProtocol": "all"}]),
        ]
        findings = a.audit(data, "demo")["findings"]
        self.assertEqual(
            {f["resource"] for f in findings}, {"range", "implicit", "ipv6"}
        )
        self.assertIn("public-all", {f["check"] for f in findings})

    def test_overlaps_normalized_references(self):
        data = empty()
        data["subnetworks"] = [
            dict(
                name="a",
                network="https://compute.googleapis.com/compute/v1/projects/p/global/networks/a",
                ipCidrRange="10.0.0.0/24",
            ),
            dict(
                name="b",
                network="projects/p/global/networks/a",
                ipCidrRange="10.0.0.0/25",
            ),
            dict(
                name="c",
                network="projects/p/global/networks/b",
                ipCidrRange="10.0.0.128/25",
            ),
        ]
        findings = [
            f for f in a.audit(data, "demo")["findings"] if f["check"] == "overlap"
        ]
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["resource"], "a / c")

    def test_missing_inventory(self):
        report = a.audit({}, "demo")
        self.assertFalse(report["complete"])
        self.assertEqual(report["summary"]["UNKNOWN"], 6)

    def test_partial_inventory(self):
        report = a.audit(empty(), "demo", {"instances": "Some scopes inaccessible"})
        self.assertFalse(report["complete"])

    def test_aggregated_pagination(self):
        session = Mock()
        first = Mock(status_code=200)
        first.json.return_value = {
            "items": {
                "zones/a": {"instances": [{"name": "one"}]},
                "zones/b": {"warning": {"code": "UNREACHABLE"}},
                "zones/c": {"warning": {"code": "NO_RESULTS_ON_PAGE"}},
            },
            "nextPageToken": "next",
        }
        second = Mock(status_code=200)
        second.json.return_value = {
            "items": {"zones/d": {"instances": [{"name": "two"}]}}
        }
        session.get.side_effect = [first, second]
        items, problems = a.collect_resource(session, "example-project", "instances")
        self.assertEqual(items, [{"name": "one"}, {"name": "two"}])
        self.assertEqual(problems, ["zones/b"])
        self.assertEqual(session.get.call_args.kwargs["params"]["pageToken"], "next")
        self.assertFalse(session.get.call_args.kwargs["allow_redirects"])

    def test_global_endpoint(self):
        session = Mock()
        session.get.return_value.status_code = 200
        session.get.return_value.json.return_value = {"items": [{"name": "rule"}]}
        self.assertEqual(
            a.collect_resource(session, "example-project", "firewalls")[0],
            [{"name": "rule"}],
        )
        self.assertTrue(session.get.call_args.args[0].endswith("/global/firewalls"))

    def test_http_denied(self):
        session = Mock()
        session.get.return_value.status_code = 403
        with self.assertRaises(RuntimeError):
            a.collect_resource(session, "example-project", "firewalls")

    def test_external_ipv6_second_nic(self):
        data = empty()
        data["instances"] = [
            {
                "name": "vm",
                "networkInterfaces": [
                    {},
                    {"ipv6AccessConfigs": [{"externalIpv6": "2001:db8::1"}]},
                ],
            }
        ]
        report = a.audit(data, "demo")
        self.assertEqual(
            report["inventory"]["instances"][0]["external_ips"], ["2001:db8::1"]
        )

    def test_demo_output_no_overwrite(self):
        with (
            TemporaryDirectory() as tmp,
            redirect_stdout(StringIO()),
            redirect_stderr(StringIO()),
        ):
            path = Path(tmp) / "report.json"
            args = ["--demo", "--output", str(path)]
            self.assertEqual(a.main(args), 1)
            content = path.read_text()
            self.assertEqual(a.main(args), 2)
            self.assertEqual(path.read_text(), content)


if __name__ == "__main__":
    unittest.main()
