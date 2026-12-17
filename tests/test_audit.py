import unittest

import audit


class Audit(unittest.TestCase):
    def setUp(self):
        self.claims, self.evidence, self.gold = audit.dataset()

    def test_family_balance(self):
        self.assertEqual(len(self.claims), 24)
        for f in {c["family"] for c in self.claims}:
            self.assertCountEqual(
                [self.gold[c["claim_id"]]["label"] for c in self.claims if c["family"] == f],
                ["supported", "not_supported"],
            )

    def test_benchmark_reproduces(self):
        out = audit.benchmark(self.claims, self.evidence, self.gold)["summary"]
        self.assertEqual(out["tfidf"]["complete_at_3"], 22)
        self.assertEqual(out["tfidf_masked"]["paired_families_complete_at_3"], 8)
        self.assertEqual(out["overlap"]["complete_at_3"], 20)

    def test_blind_exports(self):
        for condition, count in (("closed_book", 0), ("retrieved", 3), ("oracle_pool", 12)):
            for p in audit.export(self.claims, self.evidence, condition, "release-v1"):
                self.assertEqual(set(p), {"claim_id","claim","condition","evidence"})
                self.assertEqual(len(p["evidence"]), count)

    def test_failures_and_hallucination(self):
        preds = [{"claim_id":c["claim_id"],"verdict":"supported","citations":["fake"]}
                 for c in self.claims]
        result = audit.grade(self.claims,self.evidence,self.gold,preds,"retrieved")
        self.assertEqual(result["summary"]["false_clear"],12)
        self.assertEqual(result["summary"]["unavailable_citation"],24)
        with self.assertRaises(ValueError):
            audit.grade(self.claims,self.evidence,self.gold,preds[:-1],"retrieved")
        with self.assertRaises(ValueError):
            audit.grade(self.claims,self.evidence,self.gold,preds+[preds[0]],"retrieved")

    def test_reference_predictions_are_only_fixtures(self):
        preds=[dict(claim_id=k,verdict=g["label"],citations=g["required_evidence"].split())
               for k,g in self.gold.items()]
        result=audit.grade(self.claims,self.evidence,self.gold,preds,"oracle_pool")
        self.assertEqual(result["summary"]["exact_citations"],24)
        self.assertEqual(result["paired_families_correct"],12)


if __name__ == "__main__":
    unittest.main()
