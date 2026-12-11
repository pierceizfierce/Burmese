import unittest, json
from pathlib import Path
from copy import deepcopy
import analyze as a

DATA = json.loads(
    (Path(a.__file__).parent / "examples/incident.json").read_text(encoding="utf-8-sig")
)


class Tests(unittest.TestCase):
    def test_rank(self):
        p = a.analyze(DATA)["paths"][0]
        self.assertEqual(p["hypotheses"][0]["hypothesis"], "physical_or_underlay")
        self.assertTrue(all(x["status"] == "UNCONFIRMED" for x in p["hypotheses"]))

    def test_unrelated(self):
        self.assertEqual(a.analyze(DATA)["ignored_events"], 1)

    def test_duplicate(self):
        d = deepcopy(DATA)
        d["events"].append(d["events"][0])
        with self.assertRaises(ValueError):
            a.analyze(d)

    def test_missing(self):
        d = deepcopy(DATA)
        d["events"] = []
        self.assertEqual(
            a.analyze(d)["paths"][0]["assessment"], "INSUFFICIENT_EVIDENCE"
        )

    def test_repeated_not_inflated(self):
        d = deepcopy(DATA)
        e = deepcopy(d["events"][0])
        e["id"] = "E8"
        d["events"].append(e)
        self.assertEqual(
            a.analyze(d)["paths"][0]["hypotheses"][0]["priority_weight"],
            a.analyze(DATA)["paths"][0]["hypotheses"][0]["priority_weight"],
        )

    def test_generic_not_cause(self):
        d = deepcopy(DATA)
        d["events"] = [d["events"][3]]
        self.assertFalse(a.analyze(d)["paths"][0]["hypotheses"])

    def test_post_failure_policy_change_not_cause(self):
        p = a.analyze(DATA)["paths"][0]
        self.assertNotIn("security_policy", [h["hypothesis"] for h in p["hypotheses"]])
        self.assertIn("E6", [e["id"] for e in p["timeline"]])
