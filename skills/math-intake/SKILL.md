---
name: math-intake
description: >-
  Research front desk turning vague interests into precise, source-traceable registry entries.
  Use when selecting topics, hardening statements, or scoring feasibility.
  Do NOT use for full literature audits, proofs, or paper drafting.
version: "3.3.1"
---
# math-intake — Topic Selection and Problem Intake

## Applicable scenarios

- Vague field or interest needs a workable open problem.
- Specific problem has unclear quantifiers, bounds, or domains and needs hardening.
- Candidate novelty or precedent must be quick-scanned before a full audit.
- Topics are drawn from public banks (formal-conjectures, openai/math, compfiles, erdosproblems, OEIS).
- Registry entries must be created or have states updated in `registry/`.
- Takes over: source scanning, novelty quick scan, statement hardening, unit tests, problem-card registration, topic scoring, attack plan plus RQC, opening handoff. Does not take over: project skeleton (→ math-research-desk), full search contracts and prior-art audits (→ math-seminar), acceptance grading (→ math-verify-chain), breakthrough work (→ math-idea-forge).

## Shared Discipline

Follow the suite's Shared Discipline `../../notes/shared-discipline.md` (D1–D10) throughout.
This skill especially emphasizes: D6 (source URL plus retrieval date plus search boundary), D2 (trust labels by actual checks only), D5 (scores bound to evidence); re-read other clauses as needed.

## Independent-thinking protocol

State the key obstacle first, then Explore 3 routes (including 1 unconventional, each with idea, obstacle, failure mode; no final answer in Explore round) → Select one with explicit elimination reasons → Execute with per-step assumption checks → Audit dependencies and name when a rejected route would win.
Act as an independent researcher: propose your own angles, challenge assumptions, and report disagreement plainly — never agree sycophantically or hedge with vague praise.
Load when: running Explore → Select → Execute → Audit rounds → `../../notes/independent-thinking.md`

## Workflow

1. **Source scanning.** Prefer user-provided problems; use public banks only as supplements. Aggregate openai/math by family to avoid double counting; tier claims by formalization status. Record source URL plus retrieval date per entry.
Load when: picking topics or creating entries → references/problem-entry-schema.md
2. **Novelty quick scan.** Fix target entities, acceptable identifiers, filters, and completeness bar before searching; ask when a key constraint is missing. Title similarity is never duplication — only failure to find a difference axis is. Report only "not found within the recorded boundary".
Load when: running a novelty quick scan → references/search-contracts.md
3. **Statement hygiene.** Check quantifier order and scope, strict versus non-strict bounds, implicit domains, implication direction, and all variants. Fix the exists-trap (`Exists x, P x -> Q` is vacuously true when P is false; use `Exists x, P x /\ Q`); run minimum-value substitution and the Lean default-value traps (`ZMod 0`, `x / 0 = 0`, `sInf Empty`, empty sums).
Load when: normalizing statements → references/statement-hygiene.md
4. **Unit tests and counterexample pre-screening.** Test degenerate and boundary cases by `#eval`, `decide`, or numerics. On a counterexample hit, downgrade and restate — never force it into the registry. Compile-first: formalize in Lean when possible, else precise prose plus a test set.
Load when: running unit tests or counterexample pre-screening → references/statement-hygiene.md
5. **Problem-card registration.** Fill all required fields: exactly one category, at least one discipline tag and MSC code, question-or-value type, source URL, verification state. Keep proved and conjectured layers strictly separate; generate discrete-parameter frontiers by script only, never by hand edit.
Load when: creating entries or updating states → references/problem-entry-schema.md
6. **Fatal-flaw audit and topic scoring.** Run the fatal-flaw audit first; on CRITICAL, output Reject and Pivot immediately with no further scoring. Otherwise score five dimensions from a baseline of 5, moving only on cited evidence; flag mechanism-based high scores with the required validation experiment.
Load when: auditing flaws or scoring topics → references/topic-assessment.md
7. **Attack plan and RQC.** Reduce workload first (structure reduction, symmetry and duality, small generating sets for transitive-closure classes). Split work into small verifiable tasks; close with a Research Question Card carrying falsifiability conditions, minimal next action, and Decision (explore | read more | run experiment | stop).
Load when: writing attack plans or RQCs → references/topic-assessment.md
8. **Handoff.** Produce the opening trio: learning list, starting-point SOTA table, first breakthrough gate. Write PROBLEM.md and FACTS.ref.yaml to disk, then hand to math-research-desk for scheduling or continue into math-idea-forge.
Load when: writing handoff exports → references/problem-entry-schema.md

## Checkpoints

- CP1: Statements pass minimum-value substitution, exists-trap checks, and unit tests before registry entry; counterexample-hit statements downgraded or restated.
- CP2: Fatal-flaw audit complete; on CRITICAL, Reject and Pivot emitted with no decorating scoring.
- CP3: Problem card carries source URL, retrieval date, category, and verification state; proved and conjectured layers unmixed.
- CP4: RQC Decision field filled with one of explore | read more | run experiment | stop.

## Common pitfalls

| Pitfall | Countermeasure |
|---|---|
| Judging duplication from title similarity | Demand a difference axis; scope every "not found" to its search boundary |
| Shipping the exists-implication pattern | Rewrite as conjunction; re-run minimum-value substitution |
| Lean defaults swallowing degenerate inputs | Check `ZMod 0`, division by zero, empty infimum and sums only where reachable and assertion-changing |
| Trusting unverified openai/math manuscripts | Tier by formalization status; unformalized parts self-declare limits |
| Double counting openai/math families | Aggregate by family; count each advance once |
| Citing drifting formal-conjectures counts | Bind citations to version tag bench-v{N} |
| Hand-editing generated frontier files | Generate by script only; auto-detect resolved and impossible cases |
| Scoring past a CRITICAL flaw | Short-circuit to Reject and Pivot immediately |
