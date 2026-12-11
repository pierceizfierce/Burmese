import unittest, json
from pathlib import Path
import build_lab as b


def permits(policies, src, dst, port):
    # Test the model's simple same-namespace label selectors and numeric TCP
    # ports. Not a general CNI/effective-policy simulator.
    for kind, role, other in (("Egress", src, dst), ("Ingress", dst, src)):
        selected = [
            p["spec"]
            for p in policies
            if kind in p["spec"]["policyTypes"]
            and p["spec"]["podSelector"].get("matchLabels", {}).get("role", role)
            == role
        ]
        if not selected:
            continue
        allowed = any(
            any(
                x.get("podSelector", {}).get("matchLabels", {}).get("role") == other
                and "namespaceSelector" not in x
                for x in rule.get("to" if kind == "Egress" else "from", [])
            )
            and any(
                x.get("protocol", "TCP") == "TCP" and x["port"] == port
                for x in rule.get("ports", [])
            )
            for p in selected
            for rule in p.get(kind.lower(), [])
        )
        if not allowed:
            return False
    return True


class Tests(unittest.TestCase):
    def setUp(self):
        self.items = b.build()["items"]
        self.p = [x for x in self.items if x["kind"] == "NetworkPolicy"]

    def test_expected(self):
        for src, dst, port in [
            ("client", "web", 8080),
            ("web", "app", 8443),
            ("app", "db", 5432),
        ]:
            self.assertTrue(permits(self.p, src, dst, port))

    def test_denied(self):
        for src, dst, port in [
            ("client", "db", 5432),
            ("web", "db", 5432),
            ("db", "web", 8080),
            ("web", "app", 22),
        ]:
            self.assertFalse(permits(self.p, src, dst, port))

    def test_namespace(self):
        self.assertTrue(
            all(
                x["metadata"]["namespace"] == b.NS
                for x in self.items
                if x["kind"] != "Namespace"
            )
        )

    def test_security(self):
        for x in self.items:
            if x["kind"] == "Deployment":
                pod = x["spec"]["template"]["spec"]
                self.assertFalse(pod["automountServiceAccountToken"])
                self.assertTrue(pod["securityContext"]["runAsNonRoot"])
                self.assertEqual(
                    pod["containers"][0]["securityContext"]["capabilities"]["drop"],
                    ["ALL"],
                )

    def test_generated(self):
        self.assertEqual(
            json.loads((Path(b.__file__).parent / "lab.json").read_text()), b.build()
        )
