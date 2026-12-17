"""Structured field check on the second bulletin, not automated text extraction."""
import csv
import json
from pathlib import Path

D = Path(__file__).with_name("data") / "holdout"
FIELDS = "unit_population geography period time_basis numerator denominator".split()

def read(name, key):
    with (D / name).open(encoding="utf-8", newline="") as f:
        rows=list(csv.DictReader(f))
    assert len({r[key] for r in rows})==len(rows)
    return {r[key]:r for r in rows}

def predict(claim, source):
    if source is None:
        return "abstain", []
    mismatch=[k for k in FIELDS if claim[k]!=source[k]]
    return ("not_supported" if mismatch else "supported"), mismatch

def main():
    claims=read("claim_fields.csv","claim_id")
    sources=read("source_fields.csv","evidence_id")
    rows={}
    for k,c in claims.items():
        verdict, diff=predict(c,sources.get(c["evidence_id"]))
        rows[k]=dict(verdict=verdict,mismatched_fields=diff)
    # Gold is consulted only after all predictions have been produced.
    gold=read("gold.csv","claim_id")
    assert rows.keys()==gold.keys()
    print(json.dumps(dict(correct=sum(rows[k]["verdict"]==g["label"] for k,g in gold.items()),
                          n=len(rows),rows=rows),indent=2))
if __name__=="__main__":
    main()
