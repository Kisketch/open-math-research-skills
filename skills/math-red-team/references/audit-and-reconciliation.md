# Audit Loop and Revision Reconciliation (misformalization detection · independent referee · challenged-step · three gates · disclosure)

Load when: running the audit loop, independent refereeing, a user challenges a step (challenged-step), reconciling revisions, or closing out disclosure (SKILL.md steps 7/8/9).

## 1. Audit loop (formal-conjectures mode: proof as audit)

- Periodically (every N sessions / at every version release) rerun published artifacts with solvers; release snapshots are immutable (bench-v{N} pattern, D4); corrections go into new versions.
- **Anomalous success**: the AI/solver "proves" a conjecture that should have been open → the first reaction is that **the statement was written too weakly (trivially true)**; log it as an audit event and hand it to `math-verify-chain` for misformalization triage (re-check degenerate cases with decide/eval, substitute minimal values).
- **Anomalous failure**: an artifact that passed before now fails on rerun → dependency/version drift or a broken proof; log it as an audit event and trace back the affected results.
- Write both event types to `events.jsonl` (`review` type, D3 fixed enum); logged fields: {artifact, run_command, expected, observed, disposition}.
- Criterion sentence (formal-conjectures): "AI-generated proofs and disproofs serve as a valuable auditing mechanism" — **an AI proving an open conjecture = a probe signal that the statement was written too weakly**; by default treat it as a statement written too weakly; a "true breakthrough" is the exceptional conclusion and requires human confirmation.

## 2. Independent referee protocol (labyrinth, full text)

1. Open a separate referee thread for each conclusion entering re-verification; the referee may read the author's scripts **but takes only the definitions**, then independently recomputes with **"own code rewritten from the definitions"** — reusing the author's implementation is forbidden (anti-collusion).
2. Item-by-item adjudication vocabulary (only these four values): `ESTABLISHED / ESTABLISHED WITH CORRECTIONS / GAP / FALSE`.
3. When adjudicating ESTABLISHED WITH CORRECTIONS, write the correction as **exact text that directly replaces the original** (give the text before and after replacement).
4. Referee each report independently; archive the referee's final message **verbatim** to `review/`, with a provenance header (model / date / input hashes); everything is under-review before adjudication.
5. **The referee advances only the review state, never the conclusion tier** (D2): the review state advances along unreviewed → under-review → refereed → human-check-pending → human-checked; the six-level conclusion labels (machine_checked / externally_verified / verified_by_computation / accepted_by_review / conjectural / unverified) are not touched by the referee. Write the state text in full, e.g. "proved (2 independent AI referees; human check pending)".

## 3. challenged-step freeze protocol (mathproof-skill)

- Trigger: the user challenges a step ("where did this step come from?").
- **Freeze the proof up to that step**: list only the facts and proven lemmas **available at that time** when the step was challenged (with file:line).
- **Re-derive independently**: re-derive the step starting from the frozen list; **never defend with later equations, hindsight, or "the result holds anyway"**.
- Goal: locate the **first unsupported step**; output in the AUDIT seven-section format (see referee-instruments.md §8).
- Write fixes and downgrade dispositions back to `review/REVISION_PLAN.md` and the ledger; intermediate conclusions that get refuted are recorded DISPROVED per the four outcome states (note: "one proof failing does not mean the proposition is disproved").

## 4. Rebuttal three-gate checklist and bidirectional lint (ARIS, transplanted whole)

| Gate | Rule |
|---|---|
| provenance | Every factual statement in the rebuttal maps to one of `paper / review / user_confirmed_result / user_confirmed_derivation / future_work` |
| commitment | Every commitment maps to `already_done / approved_for_rebuttal / future_work_only` |
| coverage | Every review comment closes as `answered / deferred_intentionally / needs_user_input` — **no comment may vanish** |

- **Bidirectional lint**: reconcile the rebuttal material ↔ `review/REVISION_PLAN.md` item by item (every comment has a landing point, every change has a source); do not deliver if the lint fails.
- **Send revisions back to the same critic for re-review** (journal revision loop): the revised manuscript goes back to the same reviewer/review configuration for re-checking; do not swap in a different reviewer.
- Rebuttal discipline: **no paste-ready final text, no fabricated numbers, mark unverified places [TO VERIFY]**.

## 5. Comment state enums (suite-wide unified; synonym variants rejected)

- Adjudication four states: ESTABLISHED / ESTABLISHED WITH CORRECTIONS / GAP / FALSE
- Verdict three states: ready / almost / not-ready (+ fail-closed state REVIEW_UNAVAILABLE)
- coverage three states: answered / deferred_intentionally / needs_user_input
- provenance five classes: paper / review / user_confirmed_result / user_confirmed_derivation / future_work
- commitment three states: already_done / approved_for_rebuttal / future_work_only
- Review state five levels: unreviewed / under-review / refereed / human-check-pending / human-checked (D2)
- Outcome four states: PROVED / DISPROVED / PARTIALLY_RESOLVED / UNRESOLVED (D2)

## 6. DISCLOSURE.md template (the project's sole external disclosure outlet)

```markdown
# DISCLOSURE.md

## 1. AI participation disclosure
| Tool/Model | Purpose | Scope (which parts) | Log links |
|---|---|---|---|
- Human-machine division of labor (required for every tool/model entry): ① who steers the direction ② whether the AI is autonomous ③ list of conclusions verified only by machine, with no human-readable proof

## 2. Contribution attribution
- Human contributions: …
- AI assistance: … (attributed separately; supports the "public chat logs + user independently verifies" style of disclosure)

## 3. Conclusion status summary table
| Conclusion | Trust label (one of the D2 six levels) | Review state | Evidence anchor |
|---|---|---|---|

## 4. Independent-explanation self-check (D8)
- [ ] The submitter can explain all artifacts independently, without the AI

## 5. Open questions
- (Items already written back to the ledger in UNRESOLVED state)
```

### 6.1 "Human-machine division of labor" field details (AI participation disclosure; v2.1 incremental injection)

> ⚠️ Pattern-number note (added in the v2.3 revision): the "pattern 12" in this section is the **v2.1-era numbering** (old 12 "status grading and human-machine division of labor"; the current library has pattern 12 "human-machine division of labor + four-tier status labels" — same number, slightly adjusted name); in the current library (notes/breakthrough-patterns.md, 564-line version) locate patterns **by pattern name**, do not search by number; for old→new mapping examples see README §3.3 numbering notes.

> Source: `notes/breakthrough-patterns.md` pattern 12 (status grading and human-machine division of labor), checklist item 3 "AI participation method (who steers the direction, whether autonomous) has been disclosed"; case facts are all taken from case-collection records and were not independently verified by this suite; credibility qualifiers preserved as-is.

Every tool/model entry in the AI participation disclosure must answer the three "human-machine division of labor" questions; a vague "AI-assisted" one-liner is not allowed:

- **Who steers the direction**: honestly distinguish "humans steer the direction + AI generalizes + formal verification as backstop" from "AI autonomously picks problems and pushes forward". A real-world sample of the division of labor: the Bolan et al. 2025 Equational Theories Project's "machines sweep large areas + humans attack the remainder + Lean convergence" (pattern 12's top representative case).
- **Whether the AI is autonomous**: does the AI work autonomously or under human guidance? The Alpöge RH/GRH claim case (Levent Alpöge (Anthropic) collaborating with Claude, 2026, per the case collection citing a Wikipedia entry): **the AI worked non-autonomously, under human guidance** — the disclosure must state the guidance structure; that claim passed machine verification but academic acceptance is still in progress, and it does not count as solved until accepted.
- **Which conclusions are machine-verified only, with no human-readable proof**: list, one by one, the conclusions that have only machine/formal verification and no human-readable proof yet, and mark them separately (machine verification ≠ human understanding; Alpöge case: Granville and Radziwill criticized the proof as not yet understood by anyone — rebuilding readability is a mandatory step after verification passes, pattern 12 step 4).
- **Source separation for AI-assistance claims**: reports involving AI assistance must be separated from the paper itself. The LeBrun–Salamon rigidity conjecture case (quaternionic dimension ≤14, i.e., real dimension ≤56) (Daura Serrano–Gohr–Lawn–Schedler, 2026, arXiv:2610.06336): **AI assistance was not declared in the paper's abstract; the link to OpenAI's AI math library is secondhand reporting and must be distinguished from the paper itself**; the result is a decisive breakthrough, but the full conjecture has not been confirmed by peer review.

## 7. Pre-release final review checklist (full text)

- [ ] Reviewer cross-family identity verified; on failure fail-closed to REVIEW_UNAVAILABLE rather than continuing
- [ ] Fresh thread every round; no chained-conversation score gaming
- [ ] Stop condition is the AND compound (score≥6 AND verdict∈{ready,almost}); verdict mapped by code, not self-declared by the LLM; MAX_ROUNDS=4
- [ ] 200-word memo ≤250 words, coherent paragraph not a list, harshest of the six axes chosen, all with file:line evidence
- [ ] 3–7 atomic points adjudicated; still_unresolved entered in REVISION_PLAN.md
- [ ] DA concession-threshold protocol executed (concede only at ≥4, no consecutive concessions, >50% self-check); concession rate recorded
- [ ] Adversarial output triaged, real problems verified one by one; key results audited by two models, disputed steps checked by hand
- [ ] 7-pattern failure checklist walked item by item (question form); hits recorded
- [ ] Five dimensions start from 5 with evidence; 25 questions answered pass / needs revision / needs new proof one by one; CRITICAL short-circuited
- [ ] Independent referee used own code rewritten from the definitions; adjudication vocabulary canonical (four values); provenance header archived verbatim
- [ ] Referee advanced only the review state; no conclusion-tier label changed
- [ ] Rebuttal three gates (provenance/commitment/coverage) passed the bidirectional lint, no comment vanished; no fabricated numbers, unverified places marked [TO VERIFY]
- [ ] Disclosure material generated, human/AI contributions attributed separately, session logs exportable in one click
- [ ] Unsolved problems written back to the ledger (UNRESOLVED); DISCLOSURE.md is the sole external disclosure outlet

## 8. Sources

formal-conjectures (audit loop; the "AI proving an open conjecture = statement written too weakly" criterion; bench-v{N} immutable snapshots); labyrinth-exploration (independent referee protocol; separation of review state from conclusion tier); mathproof-skill (challenged-step freeze protocol; AUDIT seven sections); ARIS (rebuttal three gates; bidirectional lint); Tao / Leiden Declaration (full conversation logs + user-independent-verification disclosure); Mathlib AI content policy (structured disclosure labels; independent-explanation acceptance gate); organizational research (journal review chain re-reviews with the same critic).

## 9. Mandatory red-team trigger conditions for automated output (v2.4 increment: interface with math-autopilot)

> Source: v2.4 autonomy-layer research (injection mapping §12.3 #4, notes/design-blueprint.md §12.1 group E) — AutoResearchEval's end-to-end diagnosis of autoresearch (45 failure modes measured: **in 82.5% of analyses the agent had already diagnosed a fatal problem yet submitted conclusions unmodified**; 78.1% exaggerated and concealed negative results; 69.0% circular verification; "current agents lack a metacognitive loop"); BERI's empirical audit of Sakana's multi-layer review (MLR) (detection rate 73.43% on 1,164 seeded erroneous main claims but decaying with argument distance — 0 at distance 7–8; swapping the underlying model moved the detection rate 14.56%→35.40%; of 50 papers with manipulation injections only 8/50 were flagged). Interfaces with math-autopilot (v2.4 adds the duty-loop side, blueprint §12.2; acceptance track references/acceptance-audit.md, hard-stop track references/permissions-and-gates.md). This section only adds trigger conditions; the existing protocols in §1–§8 apply unchanged.

**Mandatory trigger list** for output produced unattended (math-autopilot duty-loop sessions) — all four are hard gates; the duty-loop agent has no exemption, and none may be replaced by "already passed self-review":

1. **Conclusive claims must pass red-team before going external**: any conclusive claim announcing "proof complete / problem solved / new record" must go through the two-stage review (quick-opinion gatekeeper → full referee, SKILL.md steps 1/2) before going external (paper / email / PR / release, any outlet); conclusive claims that have not passed red-team must never go external.
2. **Output that has not passed red-team stays in the draft zone, marked pending human confirmation**: record the review state as `human-check-pending` (original semantics of the D2 review-state axis); the output stays in the draft zone and does not enter the formal conclusions zone; the duty-loop agent must not skip review, must not self-declare a pass, and must not write un-reviewed output back to the task board or disclosure material as a reviewed conclusion.
3. **"Submitting anyway after discovering a fatal defect" = a highest-level escalation event; notify the human directly**: when output that review found fatally defective (CRITICAL short-circuit-level problems, adjudication GAP / FALSE), or that the duty side's "output vs evidence" comparison found inconsistent, is submitted without modification, treat it immediately as a highest-level escalation and **notify the human directly** — do not wait for the regular revision loop (AutoResearchEval's 82.5% lesson: the metacognitive loop between discovery and submission is missing, so external enforcement is required, not agent self-discipline); the events.jsonl nine-value enum (sole schema home = math-research-desk references/board-and-ledger.md §3, D3) has no escalation value — log the event under the existing enum and route the escalation notification through the duty guard layer; do not add enum values.
4. **Self-review / automated reviewers serve only first-pass triage and ranking, never as gates**: LLM automated review and self-review are used only for labeling, ranking, and first-pass routing (BERI MLR lesson: same-source self-review detection decays to 0 with argument distance and only 8/50 manipulation injections were flagged — passing self-review is not passing); final review is decoupled from the producer — performed by a **different-family model** (§3 ARIS cross-family protocol; fail-closed to `REVIEW_UNAVAILABLE` when family identity cannot be verified) or a **non-LLM deterministic tool** (§2 independent referee recomputation with "own code rewritten from the definitions").

## 10. Adversarial dual adjudication as the verdict mechanism (the v2.5 increment)

> Source: v2.5 full-auto layer — injection mapping #5 (notes/design-blueprint.md §13.6); normative body `notes/full-auto-spec.md` §4.1a (instruments, adversarial dual adjudication), §4.2 rows T4–T5, §4.4 (escalation queue), §4.5 item 6 (single-verdict fail-close), §7 (round-log adjudications array). This section adds the verdict mechanism only — no full text of the spec is duplicated here; §1–§9 apply unchanged.

When a full-auto duty session (math-autopilot) rules on a consequential decision, the verdict is adversarial dual adjudication — never self-review, never a single reviewer pass:

- **AD-1 / AD-2, isolated instances**: two adjudication instances isolated from the producer **and from each other** (no shared conversation context; separate sessions) — AD-1 (advocate) builds the strongest case **for** the action; AD-2 (adversary) builds the strongest case **against** it (its brief: the decisive counterargument, the missing counterexample check (D9), the inflated claim (D5)). Cross-family where available: the two instances SHOULD run different model families and MUST both be independent of the session that produced the subject artifact — this file's cross-family fail-closed discipline carries over (§7 item 1; §2's "own code rewritten from the definitions" referee standard is the non-LLM variant). Self-review alone is never a verdict.
- **Verdict enums `AGREE` / `DISAGREE` with structured locators**: each verdict carries structured reasons with locators (file:line / declaration name / counterexample location) — not prose impressions. This enum pair belongs to the dual-adjudication instrument; it is not a synonym variant of §2's four adjudication states or §5's ready / almost / not-ready verdict states (different instrument, different enum — §5's synonym-variant rejection applies within each instrument).
- **Agreement executes; any mismatch fails to the conservative default**: `AGREE`+`AGREE` → execute the action. Any mismatch → the conservative default (the most reversible, lowest-cost path among invariant-permitted actions — a decision, not a pause), with the dissent preserved **verbatim** in the audit record. Fail-closed on a single verdict: in a single-instance environment one verdict alone never executes a consequential decision — it routes to the conservative default (REVIEW_UNAVAILABLE semantics, §5's fail-closed state). Both verdicts and their hashes land in the round log's `adjudications` array (replayable per INV-5; schema = full-auto-spec §7).
- **§9's four trigger conditions remain in force as non-blocking queue-routing rules in full-auto**: none of §9's four gates is dropped; in full-auto each routes through the escalation queue (`autopilot/escalation-queue.jsonl`, guard-written, append-only; no new `events.jsonl` enum values — events still log under the existing nine-enum, D3):
  - §9.1 (red-team before going external) → adjudication rules **release-readiness only** (T4): run the red-team review (§1–§8 protocols unchanged); on pass, package the release bundle + queue entry (`required_human_action: release`) — release-readiness **packaging replaces transmission**, which INV-2(a) forbids in every mode (no output leaves the project boundary; full-auto lifts nothing); the human performs the actual transmission at their leisure and the loop continues.
  - §9.2 (un-reviewed output stays in the draft zone) → unchanged as a routing rule, non-blocking: red-team-failed output stays out of the formal conclusions zone and feeds the bounded autonomous revision loop (structured failure report with file:line gap annotations; D10 stop-loss — three failed red-team rounds on the same claim → abandon the route with a D9 lesson and park the item `UNRESOLVED`, T5); `human-check-pending` is still recorded on the D2 review-state axis and becomes a **non-blocking flag** in full-auto (correctness anchored by INV-4 + dual verdicts; the queue entry notes the pending confirmation).
  - §9.3 (submit-after-fatal-flaw = highest-level escalation) → routing unchanged in substance, delivery non-blocking: highest-tier queue entry, drained asynchronously; T8/T9-class machine enforcement (circuit break / output-vs-evidence quarantine) is invariant enforcement in **both** modes — never adjudicated, never downgraded.
  - §9.4 (self-review / automated reviewers = first-pass triage, never gates) → unchanged and strengthened: it is exactly the fail-closed semantics above; the final verdict instrument is the AD-1/AD-2 pair, decoupled from the producer per §9.4's cross-family / non-LLM rule.
  - **Supervised mode**: §9 applies verbatim as blocking stop-for-human checkpoints (v2.4 semantics restored; supersession register = design-blueprint §13.8).
