import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
import collect_linux as c


class CollectorTests(unittest.TestCase):
    def test_fake_sysfs(self):
        with TemporaryDirectory() as temp:
            root=Path(temp)
            boot=root/"boot";boot.write_text("mock")
            iface=root/"eth0";(iface/"statistics").mkdir(parents=True)
            for key,value in {"ifindex":"2","flags":"0x1","operstate":"up","speed":"1000"}.items():
                (iface/key).write_text(value)
            for field in c.COUNTER_FILES.values():
                (iface/"statistics"/field).write_text("123")
            row=c.collect(["eth0"],"192.0.2.20",root,boot)["interfaces"][0]
            self.assertEqual(row["speed_bps"],1_000_000_000)
            self.assertEqual(row["admin"],"up")
            self.assertEqual(row["counters"]["in_octets"],123)

    def test_reject_invalid_name(self):
        with TemporaryDirectory() as temp:
            root=Path(temp);boot=root/"boot";boot.write_text("mock")
            with self.assertRaises(ValueError): c.collect(["../bad"],"lab",root,boot)
