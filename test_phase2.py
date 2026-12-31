import io
import pathlib
import subprocess
import tempfile
import time
import unittest
import zipfile
from unittest.mock import patch

from app import change, snapshot
import engine
import pipeline
import services


class PhaseTwo(unittest.TestCase):
    def setUp(self):
        self.db = engine.connect(":memory:")
        self.addCleanup(self.db.close)
        self.job = dict(id=1, status="active", frontend_project_status="open",
                        title="Compare Excel spreadsheets", description="compare lists",
                        seo_url="excel/Compare-Excel", currency={"code": "EUR"},
                        type="fixed", submitdate=int(time.time()),
                        budget={"minimum":30, "maximum":250})

    def test_job_board_footer(self):
        footer = "This is a beta feature to avoid spam applicants."
        self.assertFalse(pipeline.RISK.search(footer))
        self.assertTrue(pipeline.RISK.search("Send spam messages"))
        self.assertEqual(pipeline.restriction("Worldwide", "candidates from hundreds of groups"), "Toàn cầu")
        self.assertIn("Điều kiện", pipeline.restriction("Worldwide", "Must be based in India"))

    def test_market_conditions(self):
        now = time.time()
        original = pipeline.classify(self.job, now)
        self.assertEqual(original["kind"], "reconcile")
        self.assertFalse(original["funded"])
        better = pipeline.classify(self.job | dict(active_prepaid_milestone=True), now)
        self.assertGreater(better["base"], original["base"])
        for extra in (dict(local=True), dict(description="Contact via telegram"),
                      dict(submitdate=now-10*86400), dict(description="remote - India"),
                      dict(description="work authorization"), dict(description="extract PDF"),
                      dict(status="closed"), dict(seo_url="https://invalid.test")):
            self.assertIsNone(pipeline.classify(self.job | extra, now), extra)

    @patch("pipeline._cache", (0, []))
    def test_feed(self):
        def source(url):
            return {"result":{"projects":[self.job, self.job]}}
        pipeline.discover(source)
        self.assertEqual(len(snapshot(self.db)["projects"]), 1)
        with patch("pipeline.time.time", return_value=time.time()+22000):
            self.assertEqual(snapshot(self.db)["projects"], [])
        self.assertNotIn(self.job["title"], "".join(self.db.iterdump()))

    def test_feedback_and_money(self):
        d = self.db
        change(d, dict(action="outcome", skill="clean", outcome="good"))
        self.assertGreater(snapshot(d)["memory"]["clean"]["weight"], 0)
        change(d, dict(action="undo"))
        self.assertEqual(snapshot(d)["memory"]["clean"]["weight"], 0)
        for amount in (120000, -20000):
            change(d, dict(action="ledger", amount=amount, skill="clean", agent="Studio", note="demo"))
        info = snapshot(d)
        self.assertEqual(info["received"], 120000)
        self.assertEqual(info["target"], 1000000)
        self.assertEqual(info["memory"]["clean"]["net"], 100000)

    @patch("engine.execute", side_effect=ValueError)
    def test_queue(self, mock):
        d = self.db
        engine.enqueue(d, ["Studio", "Studio"])
        change(d, {"action":"pause"})
        d.commit()
        engine.drain(d)
        self.assertFalse(mock.called)
        change(d, {"action":"pause"})
        d.commit()
        engine.drain(d)
        self.assertEqual(len(snapshot(d)["tasks"]), 1)
        self.assertEqual(snapshot(d)["tasks"][0]["status"], "retry")
        d.execute("update tasks set status='running'")
        engine.recover(d)
        engine.drain(d)
        d.execute("update tasks set ready=0")
        d.commit()
        engine.drain(d)
        engine.drain(d)
        self.assertEqual(mock.call_count, 3)
        self.assertEqual(snapshot(d)["tasks"][0]["status"], "failed")

    def test_model(self):
        a = dict(title="Spreadsheet data cleanup", tags="excel", vote=1)
        b = dict(title="Retail manager", tags="sales", vote=-1)
        self.assertEqual(engine.learned_fit([a,b])(a), 0)
        model = engine.learned_fit([a,b,a,b])
        self.assertGreater(model(a), 0)
        self.assertLess(model(b), 0)

    def test_samples(self):
        services.check()
        for key in pipeline.OFFERS:
            z = zipfile.ZipFile(io.BytesIO(pipeline.pack(key)))
            self.assertIsNone(z.testzip())
            self.assertIn("expected.csv", z.namelist())
            with tempfile.TemporaryDirectory() as tmp:
                z.extractall(tmp)
                root = pathlib.Path(tmp)
                source = "sample.json" if key == "convert" else "sample.csv"
                subprocess.run(["python3", "services.py", key, source, "result.csv"],
                               cwd=root, capture_output=True, check=True)
                self.assertEqual((root/"result.csv").read_text(encoding="utf-8-sig"),
                                 (root/"expected.csv").read_text())
        result = services.reconcile([["a", "b"]]+[[str(i), str(i+500)] for i in range(10000)])
        self.assertEqual(len(result)-1, 10500)
        self.assertEqual(sum(r[-1]=="same" for r in result), 9500)
        self.assertEqual(sum(r[-1]=="left only" for r in result), 500)
        self.assertEqual(sum(r[-1]=="right only" for r in result), 500)


if __name__ == "__main__":
    unittest.main()
