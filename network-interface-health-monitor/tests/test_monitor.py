import json
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import monitor as m
SAMPLES = json.loads((Path(m.__file__).parent/"examples/snapshots.json").read_text())


class Tests(unittest.TestCase):
    def setUp(self):
        self.a,self.b=deepcopy(SAMPLES)

    def test_demo(self):
        r=m.analyze(self.a,self.b)
        self.assertEqual(r["interfaces"][0]["metrics"]["in_utilization_pct"],90)
        self.assertEqual(r["summary"]["CRITICAL"],1)
        self.assertEqual(r["summary"]["WARN"],4)

    def test_counter_reset(self):
        self.b["interfaces"][0]["boot_id"]="new"
        r=m.analyze(self.a,self.b)
        self.assertFalse(r["interfaces"][0]["metrics"])
        self.assertIn("COUNTER_RESET",[f["code"] for f in r["interfaces"][0]["findings"]])

    def test_decreasing_counter(self):
        self.b["interfaces"][0]["counters"]["in_octets"]=1
        r=m.analyze(self.a,self.b)
        self.assertNotIn("in_bps",r["interfaces"][0]["metrics"])
        self.assertGreater(r["summary"]["UNKNOWN"],0)

    def test_missing_interface(self):
        self.b["interfaces"].pop()
        self.assertGreater(m.analyze(self.a,self.b)["summary"]["UNKNOWN"],0)

    def test_admin_down(self):
        self.b["interfaces"][1]["admin"]="down"
        self.assertEqual(m.analyze(self.a,self.b)["summary"]["CRITICAL"],0)

    def test_gap(self):
        self.assertEqual(m.analyze(self.a,self.b,max_gap=30)["summary"]["UNKNOWN"],3)

    def test_duplicate(self):
        self.b["interfaces"].append(self.b["interfaces"][0])
        with self.assertRaises(ValueError): m.analyze(self.a,self.b)

    def test_invalid_interval(self):
        with self.assertRaises(ValueError): m.analyze(self.a,self.a)

    def test_speed_change(self):
        self.b["interfaces"][0]["speed_bps"]=1000
        self.assertNotIn("in_bps",m.analyze(self.a,self.b)["interfaces"][0]["metrics"])

    def test_output(self):
        with TemporaryDirectory() as tmp,redirect_stdout(StringIO()),redirect_stderr(StringIO()):
            path=Path(tmp)/"report.json"
            self.assertEqual(m.main(["--demo","--output",str(path)]),1)
            self.assertEqual(m.main(["--demo","--output",str(path)]),2)
