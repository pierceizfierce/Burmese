import argparse
import json
import socket
import ssl
import unittest
from unittest.mock import Mock, patch
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import diagnose as d


class DiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.resolve = lambda h, p: [(socket.AF_INET, ("192.0.2.1", p))]
        self.sock = Mock()
        self.sock.getsockname.return_value = ("192.0.2.2", 12345)
        self.connect = Mock(return_value=self.sock)

    def test_demo_offline(self):
        with patch("socket.socket", side_effect=AssertionError("network prohibited")):
            report = d.demo()
        self.assertTrue(report["demo"])
        self.assertEqual(report["summary"], dict(PASS=4, WARN=1, FAIL=0, SKIP=0))

    def test_dns_failure_skips_layers(self):
        resolver = Mock(side_effect=socket.gaierror())
        report = d.analyze(
            "app.test", 443, "https", resolver=resolver, connector=self.connect
        )
        self.assertEqual(report["summary"]["SKIP"], 3)
        self.connect.assert_not_called()

    def test_tcp_refused(self):
        self.connect.side_effect = ConnectionRefusedError()
        report = d.analyze(
            "app.test", 443, "https", resolver=self.resolve, connector=self.connect
        )
        self.assertEqual(report["summary"]["FAIL"], 1)
        self.assertEqual(report["summary"]["SKIP"], 2)

    def test_tcp_success(self):
        report = d.analyze(
            "app.test", 22, "tcp", resolver=self.resolve, connector=self.connect
        )
        self.assertEqual(report["summary"]["PASS"], 2)
        self.sock.close.assert_called_once()

    def test_tls_validation_failure(self):
        context = Mock()
        context.wrap_socket.side_effect = ssl.SSLCertVerificationError()
        probe = Mock()
        report = d.analyze(
            "app.test",
            443,
            "https",
            resolver=self.resolve,
            connector=self.connect,
            context_factory=lambda: context,
            http_probe=probe,
        )
        self.assertEqual(report["summary"]["FAIL"], 1)
        probe.assert_not_called()
        context.wrap_socket.assert_called_once_with(
            self.sock, server_hostname="app.test"
        )
        self.sock.close.assert_called_once()

    def test_http_statuses(self):
        for code, status in [
            (200, "PASS"),
            (302, "WARN"),
            (403, "WARN"),
            (503, "FAIL"),
        ]:
            with self.subTest(code=code):
                report = d.analyze(
                    "app.test",
                    80,
                    "http",
                    resolver=self.resolve,
                    connector=self.connect,
                    http_probe=lambda *args: code,
                )
                self.assertEqual(report["findings"][-1]["status"], status)

    def test_ipv6_and_address_failure(self):
        resolver = lambda h, p: [
            (socket.AF_INET6, ("2001:db8::1", p, 0, 0)),
            (socket.AF_INET, ("192.0.2.1", p)),
        ]
        self.connect.side_effect = [TimeoutError(), self.sock]
        report = d.analyze(
            "app.test", 443, "tcp", resolver=resolver, connector=self.connect
        )
        self.assertEqual(report["summary"]["FAIL"], 1)
        self.assertEqual(report["summary"]["PASS"], 2)

    def test_http_request_preserves_host(self):
        with patch("http.client.HTTPResponse") as response:
            response.return_value.__enter__.return_value.status = 204
            self.assertEqual(d.http_head(self.sock, "app.test", 8443, "https"), 204)
        request = self.sock.sendall.call_args.args[0]
        self.assertIn(b"HEAD / HTTP/1.1\r\nHost: app.test:8443\r\n", request)

    def test_invalid_host(self):
        for host in ("https://app.test", "a\r\nHost: bad", "a/b"):
            with self.assertRaises(argparse.ArgumentTypeError):
                d.valid_host(host)

    def test_report_no_overwrite(self):
        with (
            TemporaryDirectory() as tmp,
            redirect_stdout(StringIO()),
            redirect_stderr(StringIO()),
        ):
            path = Path(tmp) / "output.json"
            args = ["--demo", "--output", str(path)]
            self.assertEqual(d.main(args), 1)
            original = path.read_text()
            self.assertTrue(json.loads(original)["demo"])
            self.assertEqual(d.main(args), 2)
            self.assertEqual(path.read_text(), original)

    def test_invalid_port(self):
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            d.main(["--host", "example.test", "--port", "0"])


if __name__ == "__main__":
    unittest.main()
