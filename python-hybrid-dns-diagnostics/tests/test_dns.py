import unittest, json
from pathlib import Path
from copy import deepcopy
import diagnose as d

BASE = Path(d.__file__).parent / "examples"
C = json.loads((BASE / "config.json").read_text(encoding="utf-8-sig"))
R = json.loads((BASE / "responses.json").read_text(encoding="utf-8-sig"))


class Tests(unittest.TestCase):
    def test_demo(self):
        self.assertEqual(
            [x["status"] for x in d.evaluate(C, lambda q, ip: R[q["id"]])],
            ["FAIL", "PASS", "UNKNOWN", "PASS"],
        )

    def test_case(self):
        self.assertEqual(d.normalize("DB.ATLAS.EXAMPLE.", "PTR"), "db.atlas.example.")

    def test_nxdomain(self):
        self.assertTrue(
            all(
                x["status"] == "FAIL"
                for x in d.evaluate(C, lambda q, ip: {"state": "NXDOMAIN"})
            )
        )

    def test_resolver_required(self):
        c = deepcopy(C)
        c["resolvers"]["onprem"] = "bad"
        with self.assertRaises(ValueError):
            d.validate(c)

    def test_ipv6(self):
        self.assertEqual(d.normalize("2001:0db8::1", "AAAA"), "2001:db8::1")

    def test_error(self):
        def fail(q, ip):
            raise TimeoutError()

        self.assertTrue(all(x["status"] == "UNKNOWN" for x in d.evaluate(C, fail)))
