import unittest, json
from pathlib import Path
from unittest.mock import Mock
import audit as a

DATA = json.loads(
    (Path(a.__file__).parent / "examples/mock-acp.json").read_text(encoding="utf-8-sig")
)["items"]


class Tests(unittest.TestCase):
    def test_demo(self):
        self.assertEqual(
            {x["code"] for x in a.audit(DATA)},
            {"BROAD_ALLOW", "LOGGING", "OBJECT_REFERENCE"},
        )

    def test_empty(self):
        self.assertEqual(a.audit([])[0]["status"], "UNKNOWN")

    def test_disabled(self):
        self.assertFalse(a.audit([{"enabled": False, "action": "ALLOW"}]))

    def test_tls_authority(self):
        for url in (
            "http://fmc.example",
            "https://user:pass@fmc.example",
            "https://fmc.example/path",
        ):
            with self.assertRaises(ValueError):
                a.authority(url)

    def test_pagination(self):
        session = Mock()
        x = Mock(status_code=200)
        x.json.return_value = {"items": [{"id": "1"}], "paging": {"next": ["ignored"]}}
        y = Mock(status_code=200)
        y.json.return_value = {"items": [{"id": "2"}], "paging": {"count": 2}}
        session.get.side_effect = [x, y]
        self.assertEqual(len(a.page_list(session, "https://fmc.example", "/api")), 2)
        self.assertEqual(session.get.call_args.kwargs["params"]["offset"], 1)
        self.assertFalse(session.get.call_args.kwargs["allow_redirects"])

    def test_denied(self):
        s = Mock()
        s.get.return_value.status_code = 403
        with self.assertRaises(RuntimeError):
            a.page_list(s, "https://fmc.example", "/api")
