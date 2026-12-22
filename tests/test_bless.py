import json
import os
import subprocess
import tempfile
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bless_mvp import analysis, db, ingest, npv, research, server


def _tmpdb():
    f = tempfile.NamedTemporaryFile(suffix=".sqlite3", delete=False)
    f.close()
    return f.name


class TestCore(unittest.TestCase):
    def setUp(self):
        self.dbp = _tmpdb()
        self.conn = db.connect(self.dbp)
        self.pid = db.add_pet(self.conn, "Rex", "dog")

    def tearDown(self):
        self.conn.close()
        os.unlink(self.dbp)

    def _load(self, rows):
        p = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False)
        ingest.write_csv(rows, p.name)
        p.close()
        try:
            return ingest.ingest_csv(self.conn, self.pid, p.name)
        finally:
            os.unlink(p.name)

    def test_ingest_and_dedupe(self):
        rows = ingest.make_demo_series(days=10, healthy=True)
        r1 = self._load(rows)
        self.assertEqual(r1["inserted"], len(rows))
        r2 = self._load(rows)
        self.assertEqual(r2["inserted"], 0)
        self.assertGreaterEqual(r2["skipped"], len(rows))

    def test_healthy_report_ok(self):
        self._load(ingest.make_demo_series(days=30, healthy=True))
        rep = analysis.pet_report(self.conn, self.pid)
        self.assertEqual(rep["status"], "ok")
        self.assertEqual(rep["anomalies"], [])

    def test_faulty_report_alerts(self):
        self._load(ingest.make_demo_series(days=30, healthy=False))
        rep = analysis.pet_report(self.conn, self.pid)
        self.assertEqual(rep["status"], "alert")
        metrics = {a["metric"] for a in rep["anomalies"]}
        self.assertIn("activity_min", metrics)
        self.assertIn("rest_hr", metrics)

    def test_bad_csv_rejected(self):
        p = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False)
        p.write("a,b\n1,2\n"); p.close()
        with self.assertRaises(ingest.IngestError):
            ingest.ingest_csv(self.conn, self.pid, p.name)
        os.unlink(p.name)

    def test_missing_pet_raises(self):
        with self.assertRaises(KeyError):
            analysis.pet_report(self.conn, 999)

    def test_lead_stats_aggregate(self):
        db.add_lead(self.conn, "x1@example.com", "dog", "better")
        db.add_lead(self.conn, "x2@example.com", "cat", "best")
        db.add_lead(self.conn, "x3@example.com", "dog", "better")
        st = db.lead_stats(self.conn)
        self.assertGreaterEqual(st["total"], 3)
        self.assertGreaterEqual(st["by_tier"].get("better", 0), 2)
        self.assertGreaterEqual(st["by_species"].get("dog", 0), 2)
        self.assertNotIn("x1@example.com", json.dumps(st))

    def test_lead_upsert(self):
        db.add_lead(self.conn, "A@Example.com", "dog", "better")
        db.add_lead(self.conn, "a@example.com", "cat", "best")
        leads = db.list_leads(self.conn)
        self.assertEqual(len(leads), 1)
        self.assertEqual(leads[0]["tier"], "best")
        self.assertEqual(leads[0]["email"], "a@example.com")


class TestHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dbp = _tmpdb()
        conn = db.connect(cls.dbp)
        cls.pid = db.add_pet(conn, "Milo", "cat")
        ingest.write_csv(ingest.make_demo_series(days=30, healthy=False), "/tmp/_bless_t.csv")
        ingest.ingest_csv(conn, cls.pid, "/tmp/_bless_t.csv")
        os.unlink("/tmp/_bless_t.csv")
        conn.close()
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0),
                                      server.make_handler(None, lambda: db.connect(cls.dbp)))
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        os.unlink(cls.dbp)

    def _req(self, path, data=None):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}")
        if data is not None:
            req.add_header("Content-Type", "application/json")
            req.data = json.dumps(data).encode()
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, r.read().decode()
        except Exception as e:
            code = getattr(e, "code", 500)
            body = e.read().decode() if hasattr(e, "read") else str(e)
            return code, body

    def test_landing_served(self):
        code, body = self._req("/")
        self.assertEqual(code, 200)
        self.assertIn("Bless", body)

    def test_lead_capture(self):
        code, body = self._req("/api/lead", {"email": "pilot@example.com", "species": "dog", "tier": "better"})
        self.assertEqual(code, 200)
        self.assertTrue(json.loads(body)["ok"])
        code, body = self._req("/api/leads")
        self.assertEqual(json.loads(body)["count"], 1)

    def test_lead_invalid_email(self):
        code, _ = self._req("/api/lead", {"email": "not-an-email"})
        self.assertEqual(code, 400)

    def test_report_endpoint(self):
        code, body = self._req(f"/api/report/{self.pid}")
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(body)["status"], "alert")

    def test_lead_stats_endpoint_no_emails(self):
        conn = db.connect(self.dbp)
        db.add_lead(conn, "private@example.com", "dog", "best")
        conn.close()
        code, body = self._req("/api/leads/stats")
        self.assertEqual(code, 200)
        st = json.loads(body)
        self.assertGreaterEqual(st["total"], 1)
        self.assertIn("by_tier", st)
        self.assertNotIn("private@example.com", body)

    def test_404(self):
        code, _ = self._req("/api/nope")
        self.assertEqual(code, 404)


if __name__ == "__main__":
    unittest.main()


class TestResearchGate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".jsonl", delete=False)
        self.tmp.close()

    def tearDown(self):
        os.unlink(self.tmp.name)

    def test_add_and_validate(self):
        research.add_interview(self.tmp.name, role="owner", pain=5, wtp=25, note="my dog collapsed")
        rows = research.load_interviews(self.tmp.name)
        self.assertEqual(len(rows), 1)
        with self.assertRaises(ValueError):
            research.add_interview(self.tmp.name, role="alien", pain=3, wtp=10)
        with self.assertRaises(ValueError):
            research.add_interview(self.tmp.name, role="owner", pain=9, wtp=10)

    def test_gate_wait_empty(self):
        g = research.gate(self.tmp.name)
        self.assertEqual(g["verdict"], "WAIT")
        self.assertEqual(g["owners"], 0)

    def test_gate_go_thresholds(self):
        for i in range(20):
            pain = 5 if i < 12 else 2
            wtp = 25 if i < 6 else 9
            research.add_interview(self.tmp.name, role="owner", pain=pain, wtp=wtp)
        g = research.gate(self.tmp.name)
        self.assertEqual(g["verdict"], "GO")
        self.assertEqual(g["owners"], 20)
        self.assertEqual(g["pain_ge4"], 12)
        self.assertEqual(g["wtp_ge19"], 6)
        self.assertTrue(all(g["checks"].values()))


class TestNPV(unittest.TestCase):
    def test_unit_economics_formulas(self):
        r = npv.run(price_eur=19, support_eur=1.5, churn=0.04, fixed_monthly_eur=500,
                    unit_cost_eur=45, cac_eur=60, months=36, growth=0.0)
        self.assertEqual(r["breakeven_subs"], 28.6)
        self.assertEqual(r["ltv_eur"], 437.5)
        self.assertEqual(r["cac_payback_months"], 6.0)
        self.assertIn(r["verdict"], ("POSITIVE", "NEGATIVE"))

    def test_price_monotonic(self):
        lo = npv.run(price_eur=9)["npv_eur"]
        mid = npv.run(price_eur=19)["npv_eur"]
        hi = npv.run(price_eur=39)["npv_eur"]
        self.assertLess(lo, mid)
        self.assertLess(mid, hi)

    def test_capex_counts_once(self):
        a = npv.run(capex_eur=0, months=12, growth=0.0, new_subs_m0=1, fixed_monthly_eur=0)
        b = npv.run(capex_eur=3000, months=12, growth=0.0, new_subs_m0=1, fixed_monthly_eur=0)
        self.assertLess(b["npv_eur"], a["npv_eur"])

    def test_cli_runs(self):
        p = subprocess.run([sys.executable, "-m", "bless_mvp", "npv", "--months", "12",
                            "--new-subs-m0", "5"], cwd=str(ROOT), capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("npv_eur", p.stdout)
