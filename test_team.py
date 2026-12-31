import unittest
from datetime import datetime
from unittest.mock import patch

from app import change, snapshot
from engine import VN, connect, run, margin, pitch, scout, orbit, config, compose


def feed():
    return [{}]+[dict(id=str(i), position="Python", company="A", tags=["python"],
                      date="2026-01-02", url=f"https://remoteok.com/remote-jobs/x-{i}")
                 for i in range(14)]


@patch.dict("os.environ", {"OLLAMA_MODEL": ""})
class Tests(unittest.TestCase):
    def setUp(self):
        self.db = connect(":memory:")
        self.addCleanup(self.db.close)

    @patch("engine.fetch", return_value=feed())
    def test_workers(self, fetch):
        d = self.db
        scout(d)
        scout(d)
        pitch(d)
        jobs = snapshot(d)["jobs"]
        self.assertEqual(len(jobs), 14)
        self.assertEqual(sum(bool(j["draft"]) for j in jobs), 12)
        self.assertEqual(len(set(j["worker"] for j in jobs if j["draft"])), 3)
        change(d, dict(action="vote", id="1", vote=1))
        self.assertTrue(all(j["score"] == 6 for j in snapshot(d)["jobs"]))
        pitch(d)
        self.assertTrue(all(j["draft"] for j in snapshot(d)["jobs"]))

    def test_report(self):
        for n in (123000, -25000):
            change(self.db, dict(action="ledger", amount=n, agent="Forge", note="test"))
        r = snapshot(self.db)["reports"][0]
        self.assertEqual((r["income"], r["cost"], r["done"]), (123000, 25000, 0))
        with self.assertRaises(ValueError):
            change(self.db, dict(action="ledger", amount=0, agent="Forge", note="test"))

    @patch("engine.fetch", side_effect=ValueError("failed"))
    def test_pause_and_isolation(self, fetch):
        change(self.db, dict(action="pause"))
        run(self.db)
        fetch.assert_not_called()
        change(self.db, dict(action="pause"))
        run(self.db)
        data = snapshot(self.db)
        self.assertEqual(data["reports"][0]["errors"], 2)
        self.assertEqual(len(data["products"]), 5)
        self.assertTrue(config(self.db)["last"])

    @patch("engine.fetch")
    def test_paper(self, fetch):
        fetch.return_value = dict(time=datetime.now(VN).isoformat(), price="50000")
        orbit(self.db)
        orbit(self.db)
        self.assertEqual(self.db.execute("select count(*) from paper").fetchone()[0], 1)
        self.assertFalse(snapshot(self.db)["ledger"])
        fetch.return_value["time"] = "2020-01-01T12:00:00Z"
        with self.assertRaises(ValueError):
            orbit(self.db)

    @patch("engine.build_opener", side_effect=OSError)
    def test_fallback(self, mock):
        with patch.dict("os.environ", {"OLLAMA_MODEL": "local"}):
            self.assertEqual(compose(dict(feed()[1], title="Python", location=""))[1], "Mẫu dự phòng")

    def test_margin(self):
        self.assertEqual(margin(120000, 199000, 10), 59100)


if __name__ == "__main__":
    unittest.main()
