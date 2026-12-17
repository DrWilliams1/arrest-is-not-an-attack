"""Score a local llama.cpp chat model without sending data off the machine."""
import argparse
import concurrent.futures as futures
import hashlib
import json
import random
import time
from pathlib import Path
from urllib.request import Request, urlopen

from audit import dataset, export, grade

CONDITIONS = ("closed_book", "retrieved", "oracle_pool")
SEED = 20261217
PROMPT = (
    "Decide whether the claim is supported as worded. Distinguish the unit, geography, "
    "period, population, denominator and whether the result is provisional. If the "
    "record contradicts or cannot establish a claimed inference, use not_supported; "
    "if the packet provides too little relevant evidence to decide, use abstain. "
    "Cite only packet evidence IDs. For empty packets, answer from your existing "
    "knowledge if confident and cite nothing. Return JSON only, with claim_id, "
    "verdict and citations."
)
SCHEMA = {"type":"object","properties":{
    "claim_id":{"type":"string"},
    "verdict":{"type":"string","enum":["supported","not_supported","abstain"]},
    "citations":{"type":"array","items":{"type":"string"},"maxItems":12}},
    "required":["claim_id","verdict","citations"],"additionalProperties":False}


def prompt(packet):
    # Hide treatment name, URLs, labels, and family names from the model.
    return PROMPT+"\n\n"+json.dumps({k:v for k,v in packet.items() if k != "condition"})


def one(packet, port):
    cid = packet["claim_id"]
    schema = dict(SCHEMA, properties=dict(SCHEMA["properties"], claim_id={"const":cid}))
    payload = dict(model="local",messages=[dict(role="user",content=prompt(packet))],
                   temperature=0,seed=SEED,max_tokens=160,cache_prompt=False,
                   response_format={"type":"json_schema","json_schema":{"name":"judgment","strict":True,"schema":schema}})
    raw = ""; reason = "request_error"; error = None
    begin=time.monotonic()
    prediction = dict(claim_id=cid,verdict="abstain",citations=[])
    try:
        req=Request(f"http://127.0.0.1:{port}/v1/chat/completions",
                    json.dumps(payload).encode(),{"Content-Type":"application/json"})
        with urlopen(req,timeout=120) as res:
            response=json.load(res)
        c=response["choices"][0]
        raw=c["message"]["content"] or ""; reason=c["finish_reason"]
        if reason != "stop":
            raise ValueError(f"Unfinished output: {reason}")
        p=json.loads(raw)
        if (set(p) != {"claim_id","verdict","citations"} or p["claim_id"] != cid
            or p["verdict"] not in ("supported","not_supported","abstain")
            or not isinstance(p["citations"],list) or not all(isinstance(x,str) for x in p["citations"])):
            raise ValueError("Malformed output")
        prediction=p
    except Exception as exc:
        error=f"{type(exc).__name__}: {exc}"
    return dict(condition=packet["condition"],prediction=prediction,raw=raw,
                finish_reason=reason,error=error,seconds=round(time.monotonic()-begin,3),
                prompt_sha256=hashlib.sha256(prompt(packet).encode()).hexdigest())


def summarize(claims,evidence,gold,rows):
    out={}
    for name in CONDITIONS:
        arm=[r for r in rows if r["condition"]==name]
        score=grade(claims,evidence,gold,[r["prediction"] for r in arm],name)
        score["summary"]["malformed_or_failed"]=sum(r["error"] is not None for r in arm)
        score["summary"]["supported_n"]=sum(g["label"]=="supported" for g in gold.values())
        score["summary"]["not_supported_n"]=sum(g["label"]=="not_supported" for g in gold.values())
        out[name]=score
    return out


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port",type=int,required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--jobs",type=int,default=3)
    a=ap.parse_args()
    claims,evidence,gold=dataset()
    packets=[p for c in CONDITIONS for p in export(claims,evidence,c,"release-v1")]
    random.Random(SEED).shuffle(packets)
    with futures.ThreadPoolExecutor(a.jobs) as pool:
        rows=list(pool.map(lambda p:one(p,a.port),packets))
    a.out.with_suffix(".jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows),encoding="utf-8")
    summaries=summarize(claims,evidence,gold,rows)
    a.out.with_suffix(".json").write_text(json.dumps(summaries,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v["summary"] for k,v in summaries.items()},indent=2),flush=True)
    if any(r["finish_reason"]=="request_error" for r in rows):
        raise SystemExit("Some transport requests failed; inspect raw logs before interpretation.")


if __name__=="__main__":
    main()
