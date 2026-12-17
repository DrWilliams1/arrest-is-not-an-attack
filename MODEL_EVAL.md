# Running a controlled model comparison

1. Freeze this folder and record its hash, model/version, inference settings, date and prompt. Export separate JSONL datasets with `--condition closed_book`, `retrieved` and `oracle_pool` (full frozen evidence panel, not a gold-answer card selection). Use the same settings in each arm. Submit one claim at a time in fresh sessions. Do not expose family names, the README, the grader, or gold labels to the model; randomize condition execution order across runs. The packet includes only opaque IDs and paraphrased records when present.
2. Use the same instruction throughout:

   > Decide whether the claim is supported as worded. Distinguish the unit, geography, period, population, denominator and whether the result is provisional. If the record contradicts or cannot establish a claimed inference, use not_supported; if the packet provides too little relevant evidence to decide, use abstain. Cite only packet evidence IDs. For empty packets, answer from your existing knowledge if confident and cite nothing. Return JSON only, with claim_id, verdict and citations.

3. Save each arm separately. Output schema example (ID and label here are placeholders):

   ```json
   {"claim_id":"EXAMPLE","verdict":"abstain","citations":[]}
   ```

4. Grade with the same condition used to export. Capture nonresponses as abstentions, and log format failures separately rather than silently repairing output. The grader rejects duplicate, missing, unknown and malformed rows. Closed-book citations are never expected. Keep paired family results and review every false clear manually. For comparison, pre-specify a manual checklist condition using the same source cards and rubric; do not presume the model improves on it.
5. A concrete review gate is **do not publish the claim if it lacks evidence for the asserted unit, cohort, and period**. Exact citation coverage is a strict scoring proxy using the curated cards, not a substitute for semantic review. Grading does not validate prose, real-world decisions, or model independence from the public sources.
