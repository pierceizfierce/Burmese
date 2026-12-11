import unittest, json
from copy import deepcopy
from pathlib import Path
from unittest.mock import Mock
import diagnose as d

DATA = json.loads(
    (Path(d.__file__).parent / "examples/demo.json").read_text(encoding="utf-8-sig")
)


class Tests(unittest.TestCase):
    def test_demo(self):
        self.assertEqual(
            d.diagnose(DATA)["summary"], dict(PASS=2, WARN=0, FAIL=2, UNKNOWN=0)
        )

    def test_stale(self):
        self.assertEqual(d.diagnose(DATA, max_age=5)["summary"]["UNKNOWN"], 1)

    def test_missing_dimension(self):
        a = deepcopy(DATA)
        a["azure"]["metrics"]["value"][0]["timeseries"][0]["metadatavalues"].pop()
        self.assertEqual(d.diagnose(a)["summary"]["UNKNOWN"], 1)

    def test_empty_group(self):
        a = deepcopy(DATA)
        a["aws"]["target_groups"][0]["targets"] = []
        self.assertEqual(d.diagnose(a)["summary"]["UNKNOWN"], 1)

    def test_no_data(self):
        self.assertEqual(d.diagnose({"as_of": DATA["as_of"]})["summary"]["UNKNOWN"], 1)

    def test_aws_pagination(self):
        c = Mock()
        c.get_paginator.side_effect = lambda n: Mock(
            paginate=Mock(
                return_value=[{"Listeners": [{"Port": 443}]}]
                if n == "describe_listeners"
                else [
                    {
                        "TargetGroups": [
                            {"TargetGroupArn": "mock", "TargetGroupName": "app"}
                        ]
                    }
                ]
            )
        )
        c.describe_target_health.return_value = {"TargetHealthDescriptions": []}
        self.assertEqual(
            len(d.collect_aws(c, "mock", [443])["aws"]["target_groups"]), 1
        )
