"""Descriptive paired comparisons; no independence or population assumptions."""
import json
from pathlib import Path

from audit import dataset

ARMS = ("closed_book", "retrieved", "oracle_pool")


def metrics(scores, gold):
    by_arm = {c: {r["claim_id"]:r for r in scores[c]["rows"]} for c in ARMS}
    paired = {}
    for old, new in (("closed_book","retrieved"),("retrieved","oracle_pool"),
                     ("closed_book","oracle_pool")):
        pairs=[(by_arm[old][i],by_arm[new][i]) for i in gold]
        paired[f"{old}_to_{new}"] = {
            "corrected":sum(not a["correct"] and b["correct"] for a,b in pairs),
            "new_errors":sum(a["correct"] and not b["correct"] for a,b in pairs),
            "false_clears_eliminated":sum(a["false_clear"] and not b["false_clear"] for a,b in pairs),
            "new_false_clears":sum(not a["false_clear"] and b["false_clear"] for a,b in pairs),
            "supported_claims_lost":sum(not a["missed_support"] and b["missed_support"] for a,b in pairs),
            "supported_claims_restored":sum(a["missed_support"] and not b["missed_support"] for a,b in pairs),
        }
    # Retrospective diagnostic only: uses author-coded gold citations, never a production gate.
    gold_screen = {}
    for name in ARMS[1:]:
        rows=scores[name]["rows"]
        gold_screen[name]=dict(
            correct_clears=sum(r["correct"] and not r["missed_support"]
                               and gold[r["claim_id"]]["label"]=="supported" and r["exact_citations"] for r in rows),
            false_clears=sum(r["false_clear"] and r["exact_citations"] for r in rows),
        )
    return {"paired_transitions":paired,"gold_citation_screen_diagnostic":gold_screen}


if __name__=="__main__":
    _,_,gold=dataset()
    folder=Path("results/generative")
    print(json.dumps({model:metrics(json.loads((folder / f"{model}.json").read_text()),gold)
                      for model in ("qwen","smol")},indent=2))
