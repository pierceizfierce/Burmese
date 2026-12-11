import json
import unittest
from pathlib import Path
from copy import deepcopy
from tempfile import TemporaryDirectory
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import analyze as a

EXAMPLES = Path(a.__file__).parent / "examples"


class Tests(unittest.TestCase):
    def setUp(self):
        self.baseline = json.loads((EXAMPLES / "baseline.json").read_text())
        self.current = json.loads((EXAMPLES / "current.json").read_text())

    def test_baseline(self):
        self.assertEqual(
            a.analyze(self.baseline)["summary"], dict(FAIL=0, WARN=0, UNKNOWN=0)
        )

    def test_demo(self):
        report = a.analyze(self.current, self.baseline)
        self.assertEqual(report["summary"], dict(FAIL=2, WARN=3, UNKNOWN=0))
        self.assertEqual(
            report["flows"][0]["reverse"]["path"],
            ["gcp-vpc", "azure-vpn", "azure-spoke"],
        )

    def test_lpm(self):
        routes = [
            {"prefix": "0.0.0.0/0", "next": "default"},
            {"prefix": "10.0.0.0/24", "next": "specific"},
            {"prefix": "10.0.0.1/32", "next": "inactive", "active": False},
        ]
        self.assertEqual(a.select_route(routes, "10.0.0.1")[0]["next"], "specific")

    def test_ambiguous(self):
        t = deepcopy(self.baseline)
        t["nodes"]["azure-spoke"]["routes"].append(
            {"prefix": "10.30.1.0/24", "next": "azure-vpn"}
        )
        self.assertEqual(a.trace(t, "azure-spoke", "10.30.1.10")["status"], "UNKNOWN")

    def test_link_down(self):
        self.baseline["links"][3]["state"] = "down"
        self.assertEqual(
            a.trace(self.baseline, "azure-spoke", "10.30.1.10")["status"], "FAIL"
        )

    def test_not_encrypted(self):
        self.baseline["links"][3]["encrypted"] = False
        self.assertIn(
            "encryption", a.trace(self.baseline, "azure-spoke", "10.30.1.10")["reason"]
        )

    def test_missing_return(self):
        self.baseline["nodes"]["gcp-vpc"]["routes"].pop()
        self.assertEqual(
            a.trace(self.baseline, "gcp-vpc", "10.20.1.10")["status"], "FAIL"
        )

    def test_loop(self):
        self.baseline["nodes"]["azure-firewall"]["routes"][1]["next"] = "azure-spoke"
        self.assertEqual(
            a.trace(self.baseline, "azure-spoke", "10.30.1.10")["reason"],
            "Routing loop",
        )

    def test_discard(self):
        self.baseline["nodes"]["azure-spoke"]["routes"][1]["next"] = "drop"
        self.assertEqual(
            a.trace(self.baseline, "azure-spoke", "10.30.1.10")["reason"],
            "Explicit discard route",
        )

    def test_overlap(self):
        self.baseline["nodes"]["branch-router"]["owned"].append("10.20.1.0/25")
        self.assertIn(
            "overlap", [f["check"] for f in a.analyze(self.baseline)["findings"]]
        )

    def test_bgp_down(self):
        self.baseline["bgp"][0]["state"] = "idle"
        self.assertIn("bgp", [f["check"] for f in a.analyze(self.baseline)["findings"]])

    def test_output(self):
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
