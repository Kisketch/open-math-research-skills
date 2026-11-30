# evidence-ledger — Evidence ledger schema and evidence-gated writing rules (math-paper-craft)

Load when: building the ledger or for on-demand lookup while writing — the ledger schema, the red-flag stop-writing table, claim-strength alignment, the lifecycle-gate lint, the citation verification ladder and five-state verdicts, and BibTeX programmatic discipline.

## 1. Ledger file and common fields

- Location: `writing/evidence_ledger.json` (the D4 skeleton). The file carries a provenance header: tools used, input summary, date, verification status (D3).
- Six record classes, interlinked (the `links` field holds other records' IDs):

| Class | Prefix | Required fields | Description |
|---|---|---|---|
| S source | S | `identifier` (DOI / arXiv ID / zbMATH ID), `retrieval_date`, `locator` | Literature source; local files also record `sha256` |
| C claim | C | `text`, `strength`, `boundary`, `scope`, `evidence[]` | Factual/numerical claims in the paper |
| N numerical fact | N | `value`, `precision`, `interval`, `search_range`, RUN locator | The three elements of numerical evidence: precision / interval / counterexample search range |
| M methodology | M | `method`, `source` | Methodology papers are recorded as M-class only, **never entering this research's evidence chain** |
| O definition | O | `term`, `origin` (self-defined / literature Source ID) | Term-definition anchors for the whole text |
| R result | R | `theorem_ref`, the three-anchor triple (§2) | Theorems / lemmas / assertions |

- Common fields (every entry): `id` (prefix + three-digit sequence), `verification_state` (`planned` / `verified` / `user_authoritative` / `not_applicable`), `evidence_locator` (Lean file:line / registry Source ID / a `RUN.yaml` record), `links[]`, `used_in_final` (bool).

## 2. Math specialization: the R-class three-anchor rule (exactly one of the three)

Every lemma/theorem/assertion in the draft (an R-class record) must carry one of three anchors:

- **(a) Lean proof**: `lean_proof_path` (file path:line) + `lean_level` (L1–L4, taken from math-verify-chain's acceptance output); the corresponding D2 tag (machine_checked / externally_verified / unverified) is recorded alongside the level.
- **(b) Literature**: `source_id` (a math-seminar citation-registry Source ID) + a locator anchor (theorem number / page).
- **(c) Explicitly unproven**: `unproven: true`, presented in the main text via the `\unproven{...}` macro, all flowing into the "Open obligations" appendix.

Missing any anchor = ledger lint failure; stop writing and attach it. An anchor may be explicitly absent (the missing state); **fabricated anchors are illegal** (D5).

## 3. Lifecycle gate and final lint

- At the planning stage `verification_state: planned` is allowed, but the prose must not treat it as an observed fact.
- **Final stage**: every record with `used_in_final: true` must be ∈ {verified, user_authoritative, not_applicable}.
- Pre-delivery lint (script or item-by-item check); any hit means gate failure — stop writing and fix:
  1. records with `used_in_final: true` and `verification_state: planned`;
  2. R-class records missing one of the three anchors;
  3. `evidence_locator` empty and not explicitly marked missing.
- After a C-class claim's wording is rewritten, it must be re-verified before its hash (sha256) may be updated.

## 4. Evidence-gated writing hard rules

1. Every factual claim admits only three sources: **user materials / verified retrieval / domain common knowledge free of numbers and names**. **Model memory is never a source.**
2. Claim strength must not exceed evidence strength (the §6 alignment table).
3. Unsourced-claim handling chain: **retrieve → rewrite → delete**, never insert placeholders; replace plausible-sounding boilerplate with an explicit missing / unverified state.
4. **C-ID/E-ID binding** (K-Dense scientific-writing): claims get C-IDs, sources get E-IDs, and every factual/numerical sentence carries `[claim:C001][evidence:E001,E002]` markers — they go into `paper_draft_annotated.tex` and are stripped from the submission-clean version.
5. **Writing basis ≠ scientific basis**: methodology papers (M-class) serve only for "argumentative moves" (how to organize the argument), not as evidence for this research — borrowing their prose order is not evidence for this research's results.

## 5. Red-flag stop-writing table (on any trigger, stop immediately and self-check)

- "I remember this paper used a meta-analysis" → stop; downgrade to citation-level "X et al. studied Y".
- Any specific number, personal name, or conclusion opening with "I remember / I have the impression" → stop; run the three-source check.
- A sentence stronger than the corresponding ledger record's `verification_state` → stop; weaken the wording or add evidence.
- The urge to placeholder an unsourced claim (empty cites like "see [12]") → stop; run retrieve → rewrite → delete.
- Writing "obvious / easy to prove" with no matching proven support in the ledger → stop; add details or attach `\unproven{}`.

## 6. Claim-strength alignment (four tiers, allowed/forbidden pairs; claude-scholar)

| Strength | Evidence | Allowed wording | Forbidden wording |
|---|---|---|---|
| ① Proven | machine_checked / externally_verified | we prove / it follows that / theorem | (no weakening ban at this tier) |
| ② Computationally verified | verified_by_computation | numerical evidence suggests / certificate confirms within recorded range | we prove / proven |
| ③ Review-accepted | accepted_by_review | we show (with pending independent verification attached) | proven / machine-checked |
| ④ Conjectural | conjectural / unverified | we conjecture / heuristic / `\unproven{}` | shows / proves / establishes |

Label mechanism-based judgments "mechanism-based, not yet confirmed by data" and name one validation experiment (D5).

## 7. Citation verification ladder (downgrades must be disclosed, written into `writing/citation_status.md`)

| Tier | Applicability | Practice | Risk annotation |
|---|---|---|---|
| Top tier: fresh-context verifier | Subagent capability available | **A brand-new session fed only the main text + the reference list**, with none of the writing reasoning, judging the five states item by item (PaperSpine fresh-writer isolation — the verifier and the writer are separated, so the writer's confidence cannot contaminate the verification) | none |
| Middle tier: same-context re-retrieval | Retrieval available in the same session | Re-retrieve and compare within the same session | The writer's self-check "passes" by default — the downgrade must be annotated |
| Bottom tier: closed-book | No retrieval capability | Cite only literature the user provided | Disclose the downgrade; never cite external literature the user did not provide |

## 8. Five-state verdicts (tool error ≠ not found)

| State | Meaning | Disposition |
|---|---|---|
| VERIFIED | The reference exists; metadata and claimed content both match | Citable |
| METADATA_MISMATCH | The reference exists but the metadata does not match | Fix the entry, then cite |
| NOT_FOUND | Not found within the recorded retrieval boundary | `[CITATION NEEDED]` + notify the user; you may only say "not found within the recorded retrieval boundary" |
| OVERCLAIM | The reference exists but does not support the claimed content | Downgrade the claim or drop the citation |
| INCONCLUSIVE | Tool error / timeout / rate limiting | **Never delete the real reference**; report the error itself |

## 9. BibTeX programmatic discipline

- NEVER generate BibTeX from memory; everything is exported programmatically: zbMATH metadata / arXiv export_citations / zotero-better-bibtex.
- **The sole legitimate source**: the `survey/` citation registry (math-seminar output, D6); entries not in the registry go back to the seminar for registration before use.
- Three-layer locator anchors (academic-research-skills): paper level (DOI / arXiv ID) → section level (theorem number / section) → page/line level.
- Preprints are marked "not peer reviewed".
- Fabricated-citation golden-set regression (blueprint §8.1, shared with math-seminar): 30 real DOI/arXiv entries + 20 fabricated ones, verification-gate FNR target < 0.15; consumers of the golden-set artifacts build them themselves and record the results.

## 10. Verification state and D2 tag mapping

- The ledger's `verification_state` is a **lifecycle field**, orthogonal to the D2 conclusion tags: a record tagged `verified` must have an `evidence_locator` that resolves to a concrete D2 tag (machine_checked / externally_verified / verified_by_computation).
- Conclusions with `accepted_by_review` may be written into the main text but must be explicitly cited with their status (e.g. "proved (2 independent AI referees; human check pending)").
- The full tag set and its criteria follow Shared Discipline D2; this file does not duplicate the tag table.

## Sources

PaperSpine (the six-class interlinked ledger, the lifecycle gate, writing/evidence separation, fresh-writer isolation), Supervisor-Skills paper-writer (three sources, the red-flag stop-writing table, verification ladder + five states, fresh-context verifier; CC BY-NC-SA 4.0 — methodology absorbed, wording rewritten), K-Dense scientific-writing (claim-evidence ID binding), claude-scholar (four-tier claim strength, allowed/forbidden pairs), academic-research-skills (three-layer locator anchors; CC BY-NC 4.0, only the writing sections excerpted), Orchestra AI-research-SKILLs (citations never from memory).
