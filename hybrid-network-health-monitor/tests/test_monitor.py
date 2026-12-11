import json
import unittest
from pathlib import Path
from copy import deepcopy
from tempfile import TemporaryDirectory
from contextlib import redirect_stdout,redirect_stderr
from io import StringIO
import monitor as m
BASE=Path(m.__file__).parent/"examples"
CONFIG=json.loads((BASE/"config.json").read_text())
SAMPLES=json.loads((BASE/"snapshots.json").read_text())


class Tests(unittest.TestCase):
    def test_baseline(self):
        self.assertTrue(all(p["status"]=="HEALTHY" for p in m.evaluate(CONFIG,SAMPLES[0])["paths"]))

    def test_faults(self):
        r=m.evaluate(CONFIG,SAMPLES[2])
        self.assertEqual([p["status"] for p in r["paths"]],["HEALTHY","CRITICAL","DEGRADED"])
        self.assertEqual(r["groups"][0]["status"],"DEGRADED")

    def test_missing(self):
        sample=deepcopy(SAMPLES[0]);sample["paths"].pop()
        self.assertEqual(m.evaluate(CONFIG,sample)["paths"][-1]["status"],"UNKNOWN")

    def test_stale(self):
        r=m.evaluate(CONFIG,SAMPLES[0],m.epoch(SAMPLES[0]["timestamp"])+301)
        self.assertTrue(all(p["status"]=="UNKNOWN" for p in r["paths"]))

    def test_endpoint_stale(self):
        s=deepcopy(SAMPLES[0]);s["paths"][0]["endpoints"]["azure-primary"]["timestamp"]="2026-12-09T11:00:00Z"
        self.assertEqual(m.evaluate(CONFIG,s)["paths"][0]["status"],"UNKNOWN")

    def test_debounce_and_recovery(self):
        t=m.Debouncer(2)
        events=[t.update(m.evaluate(CONFIG,s)) for s in SAMPLES]
        self.assertEqual(events[0],[])
        self.assertEqual(len(events[1]),3)
        self.assertEqual(events[2],[])
        self.assertEqual(len(events[3]),2)
        self.assertEqual(len(events[5]),2)

    def test_duplicate_not_confirmation(self):
        t=m.Debouncer(2);r=m.evaluate(CONFIG,SAMPLES[0])
        self.assertEqual(t.update(r),[])
        self.assertEqual(t.update(r),[])

    def test_unknown_not_recovery(self):
        t=m.Debouncer(1)
        t.update(m.evaluate(CONFIG,SAMPLES[2]))
        sample=deepcopy(SAMPLES[4]);sample["paths"][1]["endpoints"].pop("gcp-secondary")
        self.assertFalse(any(e["path"]=="azure-gcp-secondary" for e in t.update(m.evaluate(CONFIG,sample))))

    def test_prometheus(self):
        text=m.prometheus(m.evaluate(CONFIG,SAMPLES[2]))
        self.assertIn('hybrid_path_state{path="azure-gcp-secondary"} 2',text)
        self.assertIn('hybrid_path_loss_percent{path="azure-gcp-secondary"} 100',text)
        self.assertNotIn('hybrid_path_latency_ms{path="azure-gcp-secondary"}',text)

    def test_cli(self):
        with TemporaryDirectory() as tmp,redirect_stdout(StringIO()),redirect_stderr(StringIO()):
            p=Path(tmp)/"report.json"
            self.assertEqual(m.main(["--demo","--output",str(p)]),1)
            self.assertEqual(m.main(["--demo","--output",str(p)]),2)
