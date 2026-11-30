---
name: math-verify-chain
description: >-
  Four-tier Lean verification chain from compilation to independent replay.
  Use when grading proof drafts, auditing AI-generated Lean proofs, or checking vacuous truth.
  Do NOT use for generating conjectures, choosing proof routes, or publishing unexplained proofs.
version: "3.1.0"
---

# math-verify-chain — Verification Chain

Suite-wide acceptance exit. No candidate enters the fact layer or paper until graded here. Verifier and proposer stay separated; verification authority never merges into discovery.

## Applicable scenarios

- Proof drafts or Lean output need acceptance grading (machine_checked / externally_verified / unverified).
- Auditing AI-generated Lean proofs against sorryAx, environment hacking, and kernel-skipping cheats.
- Statement fidelity checks, vacuous-truth detection, statement unit tests, silent proof-swap detection.
- Auditing claimed proofs of open conjectures; admitting and grading numerical or computational evidence.
- Takes over: tiered checking, statement comparison, cheat scanning, report archiving. Does not take over: mathematical-intent adjudication and route choice (math-idea-forge), adversarial review and publication decisions.

## Shared Discipline

Follow `../../notes/shared-discipline.md` (D1–D10) throughout. This skill emphasizes D2 (trust labels), D3 (provenance header; Generated/ versus ManuallyProved/ separation), D9 (failed proof does not refute the proposition).

## Independent-thinking protocol

Step back before acting: name the key obstacle (usually vacuous truth or proof-swap) first. Then Explore 3 verification angles including 1 unconventional check → Select the decisive angle with elimination reasons → Execute tier by tier → Audit with an independent skeptic pass that re-derives the verdict without trusting the draft. Never trust a smooth success: suspect vacuous truth first, then confirm or refute it with witnesses and degenerate tests.
Load when: running Explore → Select → Execute → Audit rounds → `../../notes/independent-thinking.md`

## Workflow

1. **Statement fidelity and non-vacuity.** Compare source versus formalization item by item (quantifiers, bounds, domains, implication direction, variants) via fidelity table: faithful / instance / partial / unfaithful. Instance-level evidence refutes universals but never proves them. Added hypotheses require a non-vacuity witness `Exists x, hyp_1 x /\ ...` in-file. Run statement unit tests (#eval / decide on degenerate cases).
   Load when: auditing fidelity or vacuity → references/fidelity-audit.md
2. **Silent proof-swap diff.** Diff PROOF_DRAFT step list against the actual #check signature Lean proved; mismatch means no grade. Treat suspiciously smooth success as a red flag and force human re-review of assumptions and definitions, especially AI-completed definitions.
   Load when: detecting swaps or smooth-success anomalies → references/fidelity-audit.md
3. **Proof engineering setup.** Read-before-write loop (goals / complete / no_goal_at_position; linter is style noise, sorry is the unproved marker). REPL JSON sorry-driven advance with env-number backtracking; set_option recipes for large proofs; minimal_hypotheses ablation as mechanized counterfactual.
   Load when: advancing proofs or ablating hypotheses → references/lean-grading.md; commands, REPL, lake, lookup funnel, error crosswalk → references/lean-tool-quickref.md (pointer; canonical command text lives in math-idea-forge)
4. **Four-tier acceptance, every tier in order.** L1 elaboration only (hidden sorry still shows blue check) → L2 `#print axioms` whitelist propext / Classical.choice / Quot.sound only → L3 `leanchecker --fresh` kernel replay → L4 independent external checker. Mapping: L1 only = unverified; L1–L3 plus rg zero hits = machine_checked; L4 pass = externally_verified. Minimum citable standard is L2.
   Load when: executing any verification tier → references/lean-grading.md
5. **Cheat hygiene.** Regex-reject sorry / admit / axiom / native_decide / skipKernelTC / implemented_by / unsafe; import whitelist blocks local injection; --require confirms the target exists; only exit 0 passes; rg bypass scan must show zero hits or documented exemptions.
   Load when: suspected cheating or final review → references/cheat-hygiene.md
6. **AI-claim audit mode.** When AI or solvers claim an open conjecture, first suspect a weakened vacuously-true statement. Substitute degenerate cases and re-check with decide / eval against step 1 unit-test records before any acceptance.
   Load when: auditing grand claims or degenerate substitutions → references/fidelity-audit.md
7. **Wrap-up as evidence plus explanation.** Every result ships machine evidence with human-readable explanation; unexplained verified proofs count as incomplete. Declare trust boundaries (.olean unvalidated, paranoid comparator, native-evaluation blind spots). Keep Generated/ and ManuallyProved/ apart; deactivate failures along reverse dependencies without calling them refuted; write labels back to the registry.
   Load when: wrapping up, grading, or writing back → references/cheat-hygiene.md
8. **Proof-reasoning archive (close every tier run with a trace).** Open a trace per tier run (`scripts/proof_trace.py start --kind tier --scope <tier-or-run>`), log decisive steps (`step`) and every assumption with because/would-change-if, and close with `done` (outcome + evidence; one-line lesson on failure/partial) or `skip` (explicit reason). No tier result enters the ladder ledger without its trace. Before the write-back, run the coverage report (`proof_trace.py report --task T [--acceptance A.json]`): every covered scope states success/failure/partial with evidence, every untouched scope states not-started — no silent gaps.
   Load when: running auto-research rounds → `../../notes/auto-research.md` (protocol); trace I/O → `../../scripts/` via `scripts/README.md`

## Checkpoints

- CP1: Comparison checklist and unit tests pass; added hypotheses carry non-vacuity witnesses.
- CP2: Proof-swap diff run; smooth-success cases forced into human re-review.
- CP3: L1–L3 outputs archived; rg zero hits or exemptions documented; L4 run or marked not done.
- CP4: Machine-evidence plus human-explanation pair complete; final label written back.

## Common pitfalls

| Pitfall | Remedy |
|---|---|
| Claiming proved at L1 only | L1 only = unverified; hidden dependency sorries still pass; cite at L2 minimum |
| Using retired `lake exe lean4checker` | Use `lake env leanchecker --fresh <module>` |
| Replaying against stale .olean | Rebuild before replay; never trust caches across bignum versions |
| Skipping --fresh for acceptance | Iteration may skip it; machine_checked verdicts require --fresh |
| Native-decide proofs in acceptance flow | External checkers lack the compiler; avoid or mark separately |
| Fixing linter output as errors | linter is style noise; sorry is the unproved marker |
| MCP startup timeout | Manual `lake build` first; 3 requests per 30s, local-first lookup |
| Lean passing on the wrong proposition | Mandatory swap diff; smooth proofs trigger human re-review |
