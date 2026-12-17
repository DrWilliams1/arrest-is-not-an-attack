"""Produce a compact, denominator-explicit readout from verified results."""
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parent
D=ROOT/"results"/"diagnostic"
rows=[]
print("| Bulletin | Model | Prompt | First enum entry | Correct | Supports caught | False approvals | Both in pair correct | Invalid | Exact citations |")
print("|---|---|---|---|---:|---:|---:|---:|---:|---:|")
for corpus in ("original","holdout"):
    for model in ("qwen","smol"):
        results=json.loads((D/f"{model}_{corpus}.json").read_text())
        for key,s in results.items():
            checklist="Checklist" if "checklist=True" in key else "Original"
            first="not_supported" if "reversed=True" in key else "supported"
            n=s["n"]; half=n//2
            rows.append(n)
            print(f"| {corpus} | {model} | {checklist} | `{first}` | {s['correct']}/{n} | {s['supported_correct']}/{half} | {s['false_clear']}/{half} | {s['paired_correct']}/{half} | {s['invalid']}/{n} | {s['exact_citations']}/{n} |")
assert sum(rows)==256
