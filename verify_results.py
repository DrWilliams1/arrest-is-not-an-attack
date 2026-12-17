"""Recompute every saved metric and check the raw-to-score audit trail."""
import hashlib
import json
from pathlib import Path

from audit import dataset, export
from run_model import CONDITIONS, prompt, summarize


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    folder = Path("results/generative")
    for line in (folder / "input.sha256").read_text().splitlines():
        expected, name = line.split(maxsplit=1)
        assert digest(Path(name)) == expected, name

    cs, es, gs = dataset()
    prompts = {(name, p["claim_id"]): hashlib.sha256(prompt(p).encode()).hexdigest()
               for name in CONDITIONS for p in export(cs, es, name, "release-v1")}
    for model in ("qwen", "smol"):
        rows = [json.loads(line) for line in (folder / f"{model}.jsonl").read_text().splitlines()]
        assert len(rows) == len(prompts)
        observed = {}
        for row in rows:
            pred = row["prediction"]
            key = row["condition"], pred["claim_id"]
            assert key not in observed and row["prompt_sha256"] == prompts[key], key
            observed[key] = pred
            if row["error"] is None:
                assert row["finish_reason"] == "stop" and json.loads(row["raw"]) == pred, key
            else:
                assert pred["verdict"] == "abstain" and not pred["citations"], key
        assert observed.keys() == prompts.keys()
        scores = summarize(cs, es, gs, rows)
        assert scores == json.loads((folder / f"{model}.json").read_text())
        print(f"{model}: verified {len(rows)} predictions and all score rows")


if __name__ == "__main__":
    main()
