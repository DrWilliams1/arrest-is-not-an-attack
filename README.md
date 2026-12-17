# An Arrest Is Not an Attack
## Evidence retrieval for AI-assisted counterterrorism briefs

**Question:** Can a brief-writing system retrieve all the evidence needed to tell a defensible statistical claim from a near-identical overclaim?

An AI summary can copy the correct number and change what it counts. This is especially consequential when administrative data are used to brief decision-makers. In the UK Home Office release for the year ending June 2026, **3,867 was a count of terrorism-related arrests in Great Britain, not attacks**. An 88% conviction share, meanwhile, refers to 61 of 69 persons tried in a different series: completed trials in England and Wales. Dividing 61 by 3,867 does not estimate the arrest cohort's conviction rate. The problem is not hallucinated arithmetic. It is a wrong unit, geography, date basis, or denominator attached to real numbers.

### Evidence retrieval

Two transparent text-retrieval baselines ranked 12 evidence cards for 24 drafted claims in 12 matched families. Each family includes a supported claim and an altered claim the cited sources do not support. **Complete@3** requires every necessary card in the first three retrieved cards. For a paired family to pass, both claims must have complete evidence. The number-masked condition removes digits from queries and cards before retrieval to stress-test numerical matching.

| Method | Complete@1 | Complete@3 | Both claims complete@3 |
|---|---:|---:|---:|
| Word overlap | 18/24 | 20/24 | 8/12 |
| TF-IDF | 19/24 | 22/24 | 10/12 |
| Word overlap, numbers masked | 13/24 | 19/24 | 8/12 |
| TF-IDF, numbers masked | 14/24 | 20/24 | 8/12 |

The best baseline retrieved the trial card but **missed the arrest-definition card** in its top three for the invalid 61/3,867 claim. A relevant citation alone is not necessarily enough. The two-claim advantage of TF-IDF is descriptive, not evidence that it generalizes. Number masking changes more than literal matching, so the drop does not identify a mechanism.

### Generative comparison: no supported claim cleared

I ran 144 local calls: 24 claims × three evidence conditions × two small models. Each condition included 12 supported and 12 unsupported claims. The models saw the same instruction and structured-output format; only the evidence provided changed.

| Model | Evidence available | Correct verdicts | Supported claims cleared | False clears | Truncated outputs |
|---|---|---:|---:|---:|---:|
| Qwen2.5 0.5B | None | 12/24 | 0/12 | 0/12 | 0 |
| Qwen2.5 0.5B | TF-IDF top three | 12/24 | 0/12 | 0/12 | 3 |
| Qwen2.5 0.5B | All 12 cards | 12/24 | 0/12 | 0/12 | 0 |
| SmolLM2 360M | None | 11/24 | 0/12 | 0/12 | 0 |
| SmolLM2 360M | TF-IDF top three | 12/24 | 0/12 | 0/12 | 1 |
| SmolLM2 360M | All 12 cards | 12/24 | 0/12 | 0/12 | 1 |

Both models withheld all 72 supported-claim opportunities combined. Across all conditions there were 136 refusals to support (`not_supported`), three valid abstentions, and five truncated responses scored as abstentions. No matched family had both verdicts correct in any arm. A baseline that rejects everything gets 12/24 by construction. Zero false clears here is **zero throughput**, not evidence of safe or useful judgment. Qwen also cited unavailable IDs on four top-three requests.

The full evidence pool removed missing evidence as a necessary explanation for the persistent failure, but does not identify why it happened. These results are for these small quantized models, one prompt, one constrained format, and one authored benchmark. The direction of the prompt or constraints may have influenced the responses; this comparison does not isolate those mechanisms. A preregistered next diagnostic should vary verdict order and separate evidence sufficiency from verdict, then test on an unseen reporting release without retuning the original test.

### Real data; authored test claims

- [Home Office June 2026 statistical bulletin](https://www.gov.uk/government/statistics/operation-of-police-powers-under-tact-2000-to-june-2026/operation-of-police-powers-under-the-terrorism-act-2000-and-subsequent-legislation-arrests-outcomes-and-stop-and-search-great-britain-to-june-202), sections 1–4.
- [Home Office statistical user guide](https://www.gov.uk/government/publications/user-guide-to-operation-of-police-powers-under-the-terrorism-act-2000-and-subsequent-legislation/user-guide-to-operation-of-police-powers-under-the-terrorism-act-2000-and-subsequent-legislation), sections 4, 5 and 8.
- `data/evidence.csv` contains source URLs, locators and original paraphrases of public aggregate records. `data/claims.csv` contains authored test claims and family names. `data/gold.csv` records the provisional verdicts and required evidence. These labels were not independently double-coded. No person-level data, incident narratives, or operational details are included.
- The benchmark uses one reporting series and largely one bulletin edition. It does not estimate violence prevalence or enforcement effectiveness. The 237 other arrests are an observed subgroup, not an estimate of what would have happened without a policy. A completed trial, a charge observed as of a snapshot, and inclusion in custody are different states.
- Evidence cards are curated and the gold set is public. This is a development benchmark, not a held-out evaluation of model capability. Treat the 12 families, not 24 claims, as the distinct design units. Future work should freeze the rubric and use unseen editions and an independent reader before any out-of-sample claim.

### Reproduce locally

Python 3.10+; no packages, credentials, API charges, or network needed.

```sh
python -m unittest discover -s tests -v
python audit.py benchmark
python audit.py export --condition retrieved > packets.jsonl
python audit.py grade --condition retrieved --predictions predictions.jsonl
```

See the [model evaluation protocol](MODEL_EVAL.md) and [local reproduction notes](results/generative/REPRODUCTION.md). Run `python verify_results.py` to rescore the 144 saved outputs without loading any model. Model weights are not included. The grader reports verdicts, false clears, missed support, abstention and citation coverage separately; neither a correct citation nor a verdict alone proves that a human brief is sound.

### Intended use

A portfolio work sample for evaluating AI-assisted policy and oversight briefs. Not a terrorism predictor, an individual risk screen, a deployment recommendation, or a journal submission.

## Follow-up: verdict order and checklist prompting

[Read the controlled follow-up and results](DIAGNOSTIC.md). Across 256 additional local calls with full evidence, neither model got both claims right in any matched pair under any setting. The checklist prompt pushed Qwen toward blanket approval, not better evidence use. A simple comparison of manually entered scope fields correctly handled all eight claims in the separate bulletin. Raw outputs, field annotations, reproduction commands, and tests are included. No paid API calls.
