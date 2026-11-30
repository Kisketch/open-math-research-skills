# Cross-Model Adversarial Review Protocol (ARIS core protocol, full text)

Load when: configuring adversarial review (SKILL.md step 3) — required reading before selecting the reviewer model and setting thread rules / stop conditions / state persistence.

## 0. Output contract (fixed file names, for machine consumption by adjacent skills)

| File | Content |
|---|---|
| `review/REVIEW_STATE.json` | Per round {round, reviewer_model, score, verdict, weaknesses, fixes}, DA concession rate, stop-condition hit record |
| `review/REVIEWER_MEMORY.md` | Append-only reviewer memory + SHA-256 hash after each append |
| `review/REVIEW_REPORT.md` | Five-dimension scoring + 25-question self-review + 200-word memo + atomic-point adjudication table + triage conclusions + 7-pattern checklist results (structure in referee-instruments.md) |
| `review/REVISION_PLAN.md` + rebuttal material | Revision and rebuttal material that passed the three-gate lint (with [TO VERIFY] markers; checklist in audit-and-reconciliation.md) |
| `review/DISCLOSURE.md` | AI participation disclosure + conclusion status summary table (template in audit-and-reconciliation.md) |

## 1. Roles and isolation

- The executing model (author) writes the manuscript; the reviewer must be a model from **another family** (executing model in family A → reviewer ∈ families B/C).
- Reviewer and generator are isolated (fresh-context): the reviewer does not share the author's reasoning chain; feed only the manuscript and necessary inputs, and strip all writing-reasoning context.
- Same-family self-review masquerading as cross-model = protocol failure; it must not count as review.

## 2. Family verification and fail-closed rules

- Before starting each round, verify that the reviewer really belongs to a different family (record the model ID / the basis for the family determination).
- **When different-family identity cannot be verified, fail closed**: record `REVIEW_UNAVAILABLE`, halt the process, escalate to the user — **never degrade into same-family self-review and continue**.
- fail-closed also applies to: review-output parse failure (§4), missing approval artifact (§7 hook).

## 3. Fresh thread every round

- Force a fresh conversation thread every round; **no codex-reply / chained conversations** (prevents the reviewer from being anchored by its own previous-round output and gaming the score).
- Fixed elements of the review prompt: ① the stance sentence verbatim **"Start from the assumption that the work is broken somewhere"**; ② output-format requirements (1–10 score + weaknesses ranked by severity, each with file:line + minimal fixes + the ready/almost/not-ready three states); ③ weakness statements without a file:line evidence anchor do not count.
- `REVIEWER_MEMORY.md` is written to disk only for human audit; **never feed it back into the next round's review prompt**.

## 4. Verdict rule-table mapping (hard-coded, must not be loosened)

- The verdict is derived only by skill code **parsing the three-state word** from the reviewer's text, never announced by an LLM (including the executing model itself).

| Parse result | verdict |
|---|---|
| Three-state word parses successfully | The normalized three-state word (ready / almost / not-ready) |
| Three-state word missing or unparseable | fail-closed → `REVIEW_UNAVAILABLE` (never guess the three-state from the score) |
| Score missing or unparseable | fail-closed → `REVIEW_UNAVAILABLE` |
| Three-state word and score clearly contradict (e.g., not-ready yet score ≥ 9) | Take the more conservative state; record the contradiction in REVIEW_STATE.json |

## 5. Compound stop condition (AND, not or)

- **Stop condition: score ≥ 6/10 AND verdict ∈ {ready, almost}** — stop only when both conditions hold; the early or version was a bug.
- `MAX_ROUNDS = 4`; if the bar is still not met after four rounds → output "did not pass the gate" and hand off to a human; do not loosen the conditions on your own.
- Each round, persist {round, reviewer_model, score, verdict, weaknesses, fixes}, the DA concession rate, and the stop-condition hit record to `review/REVIEW_STATE.json`.

### REVIEW_STATE.json schema

```json
{
  "protocol_version": "2.0.0",
  "manuscript": {"path": "writing/paper.tex", "sha256": "..."},
  "stop_condition": "score >= 6 AND verdict in {ready, almost}",
  "max_rounds": 4,
  "rounds": [
    {
      "round": 1,
      "reviewer_model": "<family/model-id>",
      "family_verified": true,
      "thread": "fresh",
      "score": 7,
      "verdict": "almost",
      "weaknesses": [
        {"rank": 1, "file": "proofs/lemma3.lean", "line": "L42", "issue": "...", "minimal_fix": "..."}
      ],
      "da_concession_rate": 0.33,
      "stop_condition_hit": false,
      "parse_ok": true
    }
  ],
  "final": {"passed_gate": false, "escalated_to_human": true}
}
```

## 6. REVIEWER_MEMORY (append-only + hash chain)

- Write the reviewer memory as append-only `review/REVIEWER_MEMORY.md`: append only; never delete or modify historical lines.
- After each append, recompute the file's SHA-256 and record it (together with the previous hash this forms a hash chain that can detect tampering).
- Write with a deterministic script (prevents data loss on regeneration, D3 discipline).

## 7. PreToolUse hook blocking (optional, morankor co-math workstream_complete_guard mode)

- When the host supports PreToolUse hooks: block writes with status=complete programmatically — reject the write if the approval artifact (passed_gate=true in REVIEW_STATE.json or a manual approval record) does not exist.
- When the host does not support hooks, skip this section and gate manually via checkpoint CP6 instead, marking REVIEW_STATE.json with `"hook": "unavailable"`.

## 8. Tool list and sources

| Item | Notes |
|---|---|
| Reviewer model | Any available model from a family different from the executing model; if unavailable → fail-closed, do not force a substitute |
| Hashing | `sha256sum` (or an equivalent tool) to compute the REVIEWER_MEMORY.md hash chain |
| Search backend | Tavily or Exa, pick one (shared suite-wide), WebSearch as fallback — for the reviewer to check related-work coverage |
| Sources | ARIS (cross-model fail-closed, compound stop condition, verdict code mapping, append-only+SHA-256, rebuttal three gates); Supervisor-Skills (quick opinion + full referee two-stage, fresh-context verifier; CC BY-NC-SA 4.0, mechanisms absorbed with wording rewritten); morankor co-math (PreToolUse hook blocking, optional) |
