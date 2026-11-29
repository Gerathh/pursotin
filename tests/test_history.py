import os
import tempfile
import time
import unittest
from pathlib import Path

import history


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        os.environ["PURSOTIN_DB"] = str(Path(self.temp.name)/"test.db")
        history.initialize()
        self.now = int(time.time())

    def test_example_is_isolated_and_idempotent(self):
        rows = history.report(True)
        history.initialize()
        self.assertEqual(rows, history.report(True))
        self.assertEqual(len(history.demo()), 4)
        self.assertEqual(sum(r["jobs"] for r in rows["printers"]), 21)
        self.assertEqual(history.demo()["2"]["grammat"], 65)
        self.assertEqual(history.demo()["1"]["omistaja"], "Opiskelija 04")
        self.assertEqual(history.report()["recent"], [])

    def test_existing_example_pickups_are_upgraded_once(self):
        with history.connection() as db:
            db.execute("DELETE FROM meta WHERE key='varied_pickups'")
            db.execute("UPDATE jobs SET picked=end+900 WHERE sample=1 AND result='valmis'")
            db.execute("INSERT INTO jobs(printer,start,end,picked,result) VALUES('9',1,2,902,'valmis')")
        history.initialize()
        rows = history.report(True)["recent"]
        self.assertGreater(len({r["picked"]-r["end"] for r in rows if r["picked"]}), 1)
        self.assertTrue(all(r["picked"] is None for r in rows if r["result"]=="hairio"))
        with history.connection() as db:
            self.assertEqual(db.execute("SELECT picked FROM jobs WHERE sample=0").fetchone()[0],902)
        history.initialize()
        self.assertEqual(history.report(True)["recent"],rows)

    def test_repeated_status_and_pickup(self):
        for offset,state in [(0,"tulostaa"),(1,"tulostaa"),(15,"valmis"),(20,"vapaa"),(30,"vapaa")]:
            history.record("1",state,"Test.stl",self.now-60+offset)
        row, = history.report()["recent"]
        self.assertEqual(row["end"]-row["start"],15)
        self.assertEqual(row["picked"]-row["end"],5)
        self.assertEqual(history.report(printer="2")["recent"],[])

    def test_profile_and_failure(self):
        history.save_profile("2","nimi","Havu")
        history.save_profile("2","malli","Mini")
        self.assertEqual(history.profile("2"),{"nimi":"Havu","malli":"Mini"})
        history.record("2","tulostaa",None,self.now-10)
        history.record("2","hairio",None,self.now)
        self.assertEqual(history.report()["printers"][0]["failed"],1)

if __name__ == "__main__":
    unittest.main()
