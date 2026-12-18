from datetime import datetime, timezone
from pathlib import Path
import tempfile
import json
from hashlib import sha256
import unittest
from scripts.session_bank import classify


class BankTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "audio").mkdir()
        self.rows = []
        for slot in ["a1","a2","b1","b2"]:
            name = "audio/"+slot+".wav"
            (self.root / name).write_bytes(slot.encode())
            self.rows.append(dict(session="21c65985-27d7-4760-823f-b778b0ea5198", file=name,
                sha256=sha256(slot.encode()).hexdigest(), age=19, consent=True, phrase_id=slot[0],
                take=int(slot[1]), session_date="2026-02-01", protocol_version="3-public-original",
                received_at="2026-02-01T10:00:00Z"))

    def check(self, year=2026):
        (self.root/"manifest.json").write_text(json.dumps(self.rows))
        return classify(self.root, datetime(year,3,1,tzinfo=timezone.utc))

    def test_partition(self):
        self.assertEqual(self.check()["eligible"][0]["split"],"unconfirmed")
        (self.root/"identities.json").write_text(json.dumps({self.rows[0]["session"]:"P001"}))
        self.assertTrue(self.check()["eligible"][0]["confirmed"])
        self.assertIn("retention", self.check(2028)["review"][0]["reasons"])
        self.rows.pop()
        self.assertEqual(self.check()["unlisted_files"],1)
        self.assertFalse(self.check()["eligible"])

    def test_local_withdrawal(self):
        (self.root/"withdrawn.json").write_text(json.dumps([self.rows[0]["session"]]))
        result = self.check()
        self.assertFalse(result["eligible"])
        self.assertIn("withdrawn",result["review"][0]["reasons"])

    def test_exclusions(self):
        for key,value,reason in [("age",17,"age_review"),("consent",False,"consent"),
                                  ("file","../outside.wav","integrity"),
                                  ("sha256",self.rows[1]["sha256"],"duplicate")]:
            old=self.rows[0][key]
            self.rows[0][key]=value
            self.assertIn(reason,self.check()["review"][0]["reasons"])
            self.rows[0][key]=old
