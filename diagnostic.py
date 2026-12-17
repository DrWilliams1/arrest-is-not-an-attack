"""Crossed prompt/schema diagnostic; local loopback only."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import itertools
import json
from pathlib import Path
import random
from urllib.request import Request, urlopen

from audit import dataset, export, grade
from run_model import PROMPT, SCHEMA, SEED

ADD = (" Before choosing the verdict, check each item internally: measurement unit; "
       "population and geography; reporting period and cutoff; numerator and denominator; "
       "and whether the claim goes beyond the evidence. If the relevant checks match "
       "and the packet establishes the claim as stated, approve it as supported. "
       "Do not output the checklist; return the same JSON fields.")
LABELS = tuple(SCHEMA["properties"]["verdict"]["enum"])
ARMS = tuple(itertools.product((False,True), repeat=2))

def inputs(directory):
    if directory is None:
        return dataset()
    def read(name):
        with (directory / name).open(newline="",encoding="utf-8") as f:
            return list(csv.DictReader(f))
    claims, ev, gold = [read(name) for name in ("claims.csv","evidence.csv","gold.csv")]
    return claims, ev, {row["claim_id"]:row for row in gold}

def build_request(p, check, flip):
    cid=p["claim_id"]
    labels = (LABELS[1],LABELS[0],LABELS[2]) if flip else LABELS
    schema=dict(SCHEMA,properties=dict(SCHEMA["properties"],claim_id={"const":cid},
                verdict={"type":"string","enum":list(labels)}))
    content=PROMPT+(ADD if check else "")+"\n\n"+json.dumps({k:v for k,v in p.items() if k!="condition"})
    payload=dict(model="local",messages=[dict(role="user",content=content)],
        temperature=0,seed=SEED,max_tokens=160,cache_prompt=False,
        response_format={"type":"json_schema","json_schema":{"name":"judgment","strict":True,"schema":schema}})
    return json.dumps(payload).encode()

def task(port, x):
    p, check, flip = x
    cid=p["claim_id"]
    encoded=build_request(p, check, flip)
    req=Request(f"http://127.0.0.1:{port}/v1/chat/completions",encoded,{"Content-Type":"application/json"})
    with urlopen(req,timeout=120) as res:
        c=json.load(res)["choices"][0]
    return dict(claim_id=cid,checklist=check,reversed=flip,raw=c["message"]["content"] or "",
                finish_reason=c["finish_reason"],request_sha256=sha256(encoded).hexdigest())

def interpret(row):
    if row["finish_reason"]=="stop":
        try:
            p=json.loads(row["raw"])
            if (set(p)=={"claim_id","verdict","citations"} and p["claim_id"]==row["claim_id"]
                and p["verdict"] in LABELS and isinstance(p["citations"],list)
                and all(isinstance(v,str) for v in p["citations"])):
                return p, True
        except (TypeError,ValueError):
            pass
    return dict(claim_id=row["claim_id"],verdict="abstain",citations=[]),False

def score(claims, ev, gold, rows):
    assert len(rows)==len(claims)*len(ARMS)
    assert len({(r["claim_id"],r["checklist"],r["reversed"]) for r in rows})==len(rows)
    report={}
    for check, flip in ARMS:
        arm=[r for r in rows if r["checklist"]==check and r["reversed"]==flip]
        parsed=[interpret(r) for r in arm]
        predictions=[p for p,_ in parsed]
        stats=grade(claims,ev,gold,predictions,"oracle_pool")
        verdicts={p["claim_id"]:p["verdict"] for p in predictions}
        report[f"checklist={check},reversed={flip}"]=dict(
            **stats["summary"],supported_correct=sum(verdicts[c]=="supported" for c in gold if gold[c]["label"]=="supported"),
            paired_correct=stats["paired_families_correct"],n=stats["n"],
            invalid=sum(not valid for _,valid in parsed),
            verdicts=Counter(verdicts.values()),by_claim=verdicts)
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port",type=int)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--data",type=Path)
    opts=p.parse_args()
    claims,ev,gold=inputs(opts.data)
    raw=opts.out.with_suffix(".jsonl")
    if opts.port is not None:
        samples=[(packet,*arm) for packet in export(claims,ev,"oracle_pool","release-v1") for arm in ARMS]
        random.Random(SEED).shuffle(samples)
        with ThreadPoolExecutor(3) as pool, raw.open("x",encoding="utf-8") as f:
            for row in pool.map(lambda x:task(opts.port,x),samples):
                f.write(json.dumps(row)+"\n")
                f.flush()
    rows=[json.loads(line) for line in raw.read_text().splitlines()]
    packets={r["claim_id"]:r for r in export(claims,ev,"oracle_pool","release-v1")}
    for row in rows:
        assert row["request_sha256"]==sha256(build_request(
            packets[row["claim_id"]],row["checklist"],row["reversed"])).hexdigest()
    report=score(claims,ev,gold,rows)
    target=json.dumps(report,indent=2)+"\n"
    path=opts.out.with_suffix(".json")
    if opts.port is None:
        assert path.read_text()==target
    else:
        path.write_text(target,encoding="utf-8")
    print(json.dumps({k:{a:b for a,b in v.items() if a != "by_claim"} for k,v in report.items()},indent=2))
if __name__=="__main__":
    main()
