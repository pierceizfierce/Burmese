import json
import unittest
from pathlib import Path
from diagnose import evaluate

ROOT = Path(__file__).resolve().parent

class EvidenceTests(unittest.TestCase):
    def load(self, name):
        return json.loads((ROOT / name).read_text(encoding="utf-8"))

    def test_passing(self):
        self.assertTrue(evaluate(self.load("healthy.json"))["healthy"])

    def test_failing(self):
        report = evaluate(self.load("unhealthy.json"))
        self.assertFalse(report["healthy"])
        self.assertEqual(len(report["checks"]), 3)
        self.assertTrue(all(row["status"] == "FAIL" for row in report["checks"]))

    def test_missing(self):
        self.assertFalse(evaluate({})["healthy"])

    def test_invalid_type(self):
        data = {key: "not evidence" for key in self.load("healthy.json")}
        self.assertFalse(evaluate(data)["healthy"])

    def test_non_object(self):
        with self.assertRaises(ValueError):
            evaluate([])

