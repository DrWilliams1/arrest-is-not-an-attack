"""Offline retrieval benchmark and optional external-model grader."""
import argparse
import csv
import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"


def read(name):
    with (DATA / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def tokens(text, masked=False):
    text = text.lower()
    if masked:
        text = re.sub(r"\d[\d,]*(?:\.\d+)?%?", " ", text)
    return re.findall(r"[a-z]+|\d[\d,]*", text)


def vspace(documents):
    df = Counter(word for doc in documents for word in set(doc))
    return {word: 1 + math.log((1 + len(documents)) / (1 + n)) for word, n in df.items()}


def vector(words, idf):
    out = {w: (1 + math.log(n)) * idf[w]
           for w, n in Counter(words).items() if w in idf}
    norm = math.sqrt(sum(x*x for x in out.values())) or 1.0
    return {w: x/norm for w, x in out.items()}


def retrieve(claim, evidence, method, masked=False):
    query = tokens(claim, masked)
    docs = [tokens(record["paraphrase"], masked) for record in evidence]
    if method == "overlap":
        q = set(query)
        scores = [len(q & set(d)) / (len(q | set(d)) or 1) for d in docs]
    elif method == "tfidf":
        idf = vspace(docs)
        q = vector(query, idf)
        scores = [sum(x*q.get(w, 0.0) for w, x in vector(d, idf).items()) for d in docs]
    else:
        raise ValueError(method)
    return [i for _, i in sorted(
        ((-round(score, 12), record["evidence_id"]) for record, score in zip(evidence, scores))
    )]


def dataset():
    claims, evidence, gold_rows = [read(f) for f in ("claims.csv", "evidence.csv", "gold.csv")]
    gold = {r["claim_id"]: r for r in gold_rows}
    source_ids = {r["evidence_id"] for r in evidence}
    claim_ids = {r["claim_id"] for r in claims}
    if len(claim_ids) != len(claims) or len(gold) != len(gold_rows) or claim_ids != gold.keys():
        raise ValueError("Claim/gold IDs must be unique and exactly aligned")
    if len(source_ids) != len(evidence):
        raise ValueError("Duplicate source ID")
    for r in gold.values():
        if r["label"] not in {"supported", "not_supported"} or not set(r["required_evidence"].split()) <= source_ids or not r["required_evidence"]:
            raise ValueError("Invalid gold record")
    return claims, evidence, gold


def benchmark(claims, evidence, gold):
    counts = {}
    details = []
    for method in ("overlap", "tfidf"):
        for masked in (False, True):
            key = method + ("_masked" if masked else "")
            ranks = []
            for c in claims:
                needed = set(gold[c["claim_id"]]["required_evidence"].split())
                ids = retrieve(c["claim"], evidence, method, masked)
                all_rank = max(ids.index(i) + 1 for i in needed)
                ranks.append((c["family"], all_rank))
                details.append(dict(claim_id=c["claim_id"], family=c["family"], method=key,
                                    all_evidence_rank=all_rank, top_3=ids[:3]))
            families = {f for f, _ in ranks}
            counts[key] = dict(
                n=len(ranks), families=len(families),
                complete_at_1=sum(r <= 1 for _, r in ranks),
                complete_at_3=sum(r <= 3 for _, r in ranks),
                paired_families_complete_at_3=sum(
                    all(r <= 3 for f, r in ranks if f == family) for family in families
                ),
            )
    return {"summary": counts, "rows": details}


def export(claims, evidence, condition, seed):
    """Blind packets; use independent sessions and freeze exact prompt/model settings."""
    for c in claims:
        cid = c["claim_id"]
        if condition == "oracle_pool":
            available = evidence
        elif condition == "retrieved":
            ids = set(retrieve(c["claim"], evidence, "tfidf")[:3])
            available = [r for r in evidence if r["evidence_id"] in ids]
        else:
            available = []
        ordered = sorted(available, key=lambda r: hashlib.sha256(
            f"{seed}:{cid}:{r['evidence_id']}".encode()
        ).hexdigest())
        yield dict(claim_id=cid, condition=condition, claim=c["claim"],
                   evidence=[dict(id=r["evidence_id"], text=r["paraphrase"]) for r in ordered])


def grade(claims, evidence, gold, predictions, condition):
    packets = {p["claim_id"]: {r["id"] for r in p["evidence"]}
               for p in export(claims, evidence, condition, "release-v1")}
    by_id = {}
    for p in predictions:
        c = p.get("claim_id")
        if c not in gold or c in by_id:
            raise ValueError("Unknown or duplicate claim ID")
        if set(p) != {"claim_id","verdict","citations"} or p["verdict"] not in {"supported", "not_supported", "abstain"}:
            raise ValueError("Invalid prediction schema")
        cites = p["citations"]
        if not isinstance(cites, list) or not all(isinstance(i, str) for i in cites):
            raise ValueError("Citations must be a list of IDs")
        by_id[c] = p
    if by_id.keys() != gold.keys():
        raise ValueError("Exactly one prediction per claim required; record nonresponses as abstain")
    rows = []
    for q in claims:
        cid=q["claim_id"]
        p, g = by_id[cid], gold[cid]
        cites=set(p["citations"])
        needed=set(g["required_evidence"].split())
        rows.append(dict(claim_id=cid, family=q["family"],
            correct=p["verdict"] == g["label"],
            abstained=p["verdict"] == "abstain",
            false_clear=p["verdict"] == "supported" and g["label"] == "not_supported",
            missed_support=p["verdict"] != "supported" and g["label"] == "supported",
            unavailable_citation=not cites <= packets[cid],
            exact_citations=cites == needed and cites <= packets[cid]))
    return dict(condition=condition, n=len(rows), summary={
        k: sum(r[k] for r in rows) for k in ("correct","abstained","false_clear",
                                      "missed_support","unavailable_citation","exact_citations")
    }, paired_families_correct=sum(all(r["correct"] for r in rows if r["family"] == f)
                                 for f in {q["family"] for q in claims}), rows=rows)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("command", choices=["benchmark", "export", "grade"])
    ap.add_argument("--condition", choices=["closed_book", "retrieved", "oracle_pool"], default="retrieved")
    ap.add_argument("--seed", default="release-v1")
    ap.add_argument("--predictions", type=Path)
    args=ap.parse_args()
    claims,evidence,gold=dataset()
    if args.command=="benchmark":
        print(json.dumps(benchmark(claims,evidence,gold),indent=2))
    elif args.command=="export":
        for row in export(claims,evidence,args.condition,args.seed):
            print(json.dumps(row))
    else:
        if not args.predictions:
            ap.error("grade requires --predictions")
        preds=[json.loads(line) for line in args.predictions.read_text(encoding="utf-8").splitlines() if line.strip()]
        print(json.dumps(grade(claims,evidence,gold,preds,args.condition),indent=2))


if __name__ == "__main__":
    main()
