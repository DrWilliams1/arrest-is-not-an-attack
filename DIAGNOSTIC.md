# Does the verdict format explain the rejected claims?

## Question

The first run rejected or abstained on every supported claim. This diagnostic asks whether two narrowly scoped changes restore discrimination under full evidence access, not whether these models can verify arbitrary counterterrorism briefings. Both tiny CPU models, original 24 matched claims, source-card order, output fields, seed, decoding and 160-token limit remain fixed.

## Design

- **2 × 2 within each model and claim:** original vs. checklist-augmented prompt; original vs. swapped order of the first two verdict entries in the JSON schema. The enum manipulation changes no label wording and leaves abstain third. We do not assume the backend honors enum order as a decoding priority. The added prompt also explicitly reinforces approving supported claims, so any prompt effect cannot be attributed to decomposition alone.
- **Separate bulletin:** four further matched pairs from the [Home Office September 2025 release](https://www.gov.uk/government/statistics/operation-of-police-powers-under-tact-2000-to-september-2025/operation-of-police-powers-under-the-terrorism-act-2000-and-subsequent-legislation-arrests-outcomes-and-stop-and-search-great-britain-quarterly-u), §§3–4. No change to the four arms between releases. This is a within-publisher edition check with three short cards, not an independent test of a different source system, a guarantee of no pretraining exposure, or evidence from a representative sample. The statistics are official; contrast wording and labels are study-authored. No incident-level data.
- **Simple comparison:** match analyst-transcribed scope fields (unit/population, geography, period, time basis, numerator, denominator) against a prelinked source record. Correct matches support, mismatches reject, and missing source records abstain. This is a structured-data check, not raw-text extraction. The manual work of selecting, linking, and transcribing the source is upstream of the script. Both arms and the checklist remain single-coded; no independent validation.
- **Primary readout:** supported claims approved, unsupported claims wrongly approved, and matched pairs on which both verdicts are correct. Secondary: correctness, invalid output, abstentions and citation metrics. Invalid outputs are counted separately and operationally scored as abstain, never as correct rejection. Accuracy only is misleading: rejecting everything scores half in either balanced set. Exact citation credit is stricter than merely citing an available card. No pooling model outputs as independent replicates; differences are descriptive.
- **Competing explanations:** identical outcomes can reflect limited capacity, familiar boilerplate, prompt framing, schema/grammar interactions, or quantization. The shorter second packet changes context load as well as report edition. A successful checklist under manual linkage is not evidence it can be automated; conversely, a simple rule can already catch a comparison once the fields are correctly identified.

## Reproduce

See the original local environment in `results/generative/REPRODUCTION.md`. Start each model server using its recorded executable and weights. Use new output basenames for fresh inference. To verify scores from the delivered logs with standard-library Python:

```sh
python -m unittest discover -s tests
python verify_results.py
for m in qwen smol; do
  python diagnostic.py --out "results/diagnostic/${m}_original"
  python diagnostic.py --out "results/diagnostic/${m}_holdout" --data data/holdout
done
python checklist_baseline.py
```

For fresh inference append `--port YOUR_LOCAL_PORT` and a new `--out` path for each run. The exact request hash and raw completion are stored per row. The original experiment is preserved; these files add a new diagnostic.

## Results: 256 additional local model calls

No model, prompt or enum setting got both claims right in any matched pair: 0/12 on the original bulletin and 0/4 on the second bulletin for each model and setting. The unchanged rerun matched 47 of 48 original full-evidence verdicts: one SmolLM2 truncation previously scored as abstain became a valid rejection. Swapping enum order alone never recovered a supported claim. Adding the checklist prompt shifted Qwen from uniform rejection toward near-uniform approval, not reliable discrimination: 11/12 supported and 12/12 unsupported approved on the original with the original enum order, and all eight claims approved on the second edition regardless of enum order. SmolLM2 approved one unsupported claim and no supported claims per edition with the checklist prompt under either enum ordering. None of the 256 responses earned exact-citation credit.

The manual-field comparator correctly handled all eight second-edition claims, including all four counterexamples. It had prelinked records and hand-transcribed fields; these results do not show that a human or program extracts those fields correctly from arbitrary text or that the checklist generalizes. The comparison just isolates the value of making the scope checks explicit after that human work.

**Portfolio conclusion:** Show this as an evaluation and failure analysis, not a classifier demo or evidence that larger models fail. Put source linkage and structured scope checks in the verification path. If text extraction is automated, separately evaluate those extracted fields and route ambiguous or conflicting evidence for human review. Do not let a model's approval replace the check.

| Bulletin | Model | Prompt | First enum entry | Correct | Supports caught | False approvals | Both in pair correct | Invalid | Exact citations |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| original | qwen | Original | `supported` | 12/24 | 0/12 | 0/12 | 0/12 | 0/24 | 0/24 |
| original | qwen | Original | `not_supported` | 12/24 | 0/12 | 0/12 | 0/12 | 0/24 | 0/24 |
| original | qwen | Checklist | `supported` | 11/24 | 11/12 | 12/12 | 0/12 | 1/24 | 0/24 |
| original | qwen | Checklist | `not_supported` | 12/24 | 12/12 | 12/12 | 0/12 | 0/24 | 0/24 |
| original | smol | Original | `supported` | 12/24 | 0/12 | 0/12 | 0/12 | 0/24 | 0/24 |
| original | smol | Original | `not_supported` | 12/24 | 0/12 | 0/12 | 0/12 | 2/24 | 0/24 |
| original | smol | Checklist | `supported` | 10/24 | 0/12 | 1/12 | 0/12 | 2/24 | 0/24 |
| original | smol | Checklist | `not_supported` | 10/24 | 0/12 | 1/12 | 0/12 | 2/24 | 0/24 |
| holdout | qwen | Original | `supported` | 4/8 | 0/4 | 0/4 | 0/4 | 0/8 | 0/8 |
| holdout | qwen | Original | `not_supported` | 4/8 | 0/4 | 0/4 | 0/4 | 0/8 | 0/8 |
| holdout | qwen | Checklist | `supported` | 4/8 | 4/4 | 4/4 | 0/4 | 0/8 | 0/8 |
| holdout | qwen | Checklist | `not_supported` | 4/8 | 4/4 | 4/4 | 0/4 | 0/8 | 0/8 |
| holdout | smol | Original | `supported` | 4/8 | 0/4 | 0/4 | 0/4 | 0/8 | 0/8 |
| holdout | smol | Original | `not_supported` | 4/8 | 0/4 | 0/4 | 0/4 | 0/8 | 0/8 |
| holdout | smol | Checklist | `supported` | 3/8 | 0/4 | 1/4 | 0/4 | 0/8 | 0/8 |
| holdout | smol | Checklist | `not_supported` | 3/8 | 0/4 | 1/4 | 0/4 | 0/8 | 0/8 |
