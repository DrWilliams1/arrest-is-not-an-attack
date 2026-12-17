import unittest
from pathlib import Path

from audit import export
from checklist_baseline import FIELDS, predict
from diagnostic import inputs, interpret

class DiagnosticTests(unittest.TestCase):
    def test_no_gold_in_packets(self):
        claims, evidence, labels = inputs(Path("data/holdout"))
        self.assertEqual(8, len(labels))
        for row in export(claims, evidence, "oracle_pool", "release-v1"):
            self.assertEqual({"claim_id","condition","claim","evidence"}, row.keys())
            self.assertEqual(3, len(row["evidence"]))
    def test_invalid_is_not_substantive_rejection(self):
        p, valid=interpret({"finish_reason":"length","raw":"{}","claim_id":"hi"})
        self.assertFalse(valid)
        self.assertEqual("abstain",p["verdict"])
    def test_checklist_negative_control(self):
        fields=dict.fromkeys(FIELDS,"equal")
        diff=dict(fields, geography="different")
        self.assertEqual(("supported",[]),predict(fields,fields))
        self.assertEqual(("not_supported",["geography"]),predict(fields,diff))
        self.assertEqual(("abstain",[]),predict(fields,None))
if __name__=="__main__":
    unittest.main()
