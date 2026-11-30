---
name: math-idea-forge
description: >-
  Idea forge generating conjectures and proof/search strategies via Lakatos loop plus ToT/GoT.
  Use when triaging stuck proofs, routing prove/search lanes, or running counterexample searches.
  Do NOT use for acceptance grading, paper writing, or final adjudication of truth.
version: "3.3.1"
---

# math-idea-forge — Idea Forge

Generates and stress-tests conjectures, attack ideas, and proof strategies. Lakatos loop is the skeleton; ToT/GoT is the search layer; prove lane and search lane execute; every exit goes to math-verify-chain.

## Applicable scenarios

- Problem is formalized and needs conjectures, attack ideas, or proof strategies; narrow-sprint restatement before time-boxed work.
- Proof is stuck and needs triage; stress testing, variant generation, or counterexample search is needed.
- Lane routing, finite certificates, extremal constructions, constant optimization, float-to-exact identification, or symbolic regression for closed forms.
- Takes over: conjecture generation, two-lane triage and search, proof-draft development, counterexample probes, dead-end tracing. Does not take over: acceptance grading (exit to math-verify-chain), paper writing, adversarial review, topic intake.

## Shared Discipline

Follow `../../notes/shared-discipline.md` (D1–D10) throughout. This skill emphasizes D2 (trust labels on conclusions), D9 (never claim theorem-true without counterexample search), D10 (bounded budgets and stop-loss).

## Independent-thinking protocol

Step back and falsify first: name the single key obstacle first, run small/degenerate falsification checks (`n=0,1,2`, boundary equality, vacuity), and query `scripts/pattern_triage.py match --blocker "..."` (Pattern 10 cheap-clever priority first). Then Explore 3 orthogonal routes across distinct patterns including 1 unconventional/bold route (`pattern_triage.py scaffold` / `check-scaffold`; reject near-duplicate deadends with `adjudicate_gate.py novelty-check`) → Select one tackling the hardest blocking lemma first with explicit elimination reasons → Execute step by step → Audit with CoVe (`check-scaffold --require-audit`). Bold-lane round allowed when mapping misses, no precedent exists, or mainline plateaus.
Load when: running Explore → Select → Execute → Audit rounds → `../../notes/independent-thinking.md`

## Workflow

1. **Entry triage and goal freeze.** Find/Prove split routes the lane: checker-admissible search tasks go search lane, rest go prove lane. Freeze statement, quantifiers, allowed sources; changes open a new version with reasons. Suspected-false propositions get falsification pre-check first (REFUTED only if negated form typechecks; else WITNESS_UNCERTIFIED / INCONCLUSIVE).
   Load when: entering triage or freezing goals → references/lakatos-loop.md
2. **Lakatos loop.** Naive conjecture → attempt → obstruction/counterexample → refined theorem → rigorous proof → post-rigorous intuition. Each round: Skeptic Pass, refinement moves (weaken conclusion / strengthen hypotheses / restrict class / equalities to inequalities), five-variant lattice (toy/weak/base/strong/analogous) with failure budget 0–5. Contract: do not claim theorem-true until counterexample search is addressed and its range recorded.
   Load when: running any loop round, stuck triage (section 14 mapping), or bold round (section 16) → references/lakatos-loop.md
3. **ToT/GoT search layer.** Nodes are intermediate steps; BFS proposes, sure/likely/impossible tiers assess with one few-shot example each, top-k prunes; env numbering enables backtracking and branching. Propose for cheap enumeration, sample for divergence. Aggregate merges, ValidateAndImprove retries at most 3, KeepBestN caps explosion; export JSON thought graph per step. When dispatching parallel Explore/Falsify/Lemma-DAG subagents, use `../math-subagent-relay/SKILL.md` (`scripts/subagent_dispatch.py`).
   Load when: diverging, pruning, or branching → references/tot-got-search.md
4. **Prove lane: library-first hard gate.** Before proving, run at least 2 search tools (lean_local_search / leansearch / loogle / leanfinder / hammer_premise decision tree) and record the working path; verify every found name by signature. Follow Formalize → Retrieve → Generate → Verify → Iterate; on failure switch paths, never patch endlessly. Hardest step first; prove n=1 scaffolding explicitly first.
   Load when: writing prove-lane proofs → references/prove-lane-lean.md
5. **Prove lane: hypothesis ledger and bounded tactics.** Seven-item cost audit (unused hypothesis signals wrong proof); elimination ladder drop → derive → replace → keep; new hypotheses need a nonemptiness witness. Single-pass cascade rfl → simp → ring → linarith → omega → exact? → apply? → grind → aesop. Blocked-Goal Triage: at most 3 candidates, 2–3 same-cause failures switch strategy, one goal over 15 min escalates. Fill one TODO at a time with immediate compile.
   Load when: editing .lean structure or tactics → references/prove-lane-lean.md; file layout and lake/CI → references/lean-file-conventions.md; tool commands and error crosswalk → references/lean-tool-quickref.md
6. **Search lane: checker eligibility.** Admit only tasks with a programmatic exact checker (certificates, extremal construction, counterexample search, constant optimization). Evaluator returns validity plus target value as maximization; solve() and verify() strictly separated; mark mutable regions EVOLVE-BLOCK-START/END. Complexity ladder: exact / backtracking or bitmask DP / ILP or SAT / approximation with proven ratio.
   Load when: routing or constructing checkers → references/search-lane-checker.md
7. **Search lane: OpenEvolve / PySR / constants.** Two phases: run to plateau, then rewrite approach (leaps beat tuning). Cascade evaluation, fixed seeds, target constant only in TARGET_VALUE never the prompt, plus one-line independent verification command. PySR: minimal operators, precision=64, full Pareto front with 2–3 candidates. Constants: PSLQ/Rationalize → OEIS. Record precision, intervals, and search ranges.
   Load when: running evolution, regression, or constant identification → references/search-lane-checker.md
8. **Probes, stop-loss, and exit.** Gowers methods 1–4 direct, 5–7 wide-net plus human prune, no open-ended autonomy. Two or more perfunctory reductions trigger stop-loss: change perspective, change lane, or escalate; never grind in place. AI outputs interpretable clues only, never self-declared theorems. Every candidate exits via math-verify-chain L1→L4; failures stay conjectural; dead ends logged as deadend with one-line lesson and refutes edge.
   Load when: probing, stop-loss, status ladder (section 12), or exit grading → references/lakatos-loop.md
9. **Proof-reasoning archive (trace what was done, what was missed, what worked).** Every Lakatos round and every checker run opens a trace (`scripts/proof_trace.py start`) and closes it (`done` with outcome success/failure/partial + one-line lesson on failure; `skip` with an explicit reason; `step` with assumption/because/would-change-if; `invalidate` when an assumption breaks to reopen dependent scopes). A run without a closed trace counts as not run. Before choosing the next direction, read gaps (`proof_trace.py gaps --task T --acceptance A.json`) — failed/partial/unfinished/skipped/not-started scopes feed auto-direction.
   Load when: running auto-research rounds → `../../notes/auto-research.md` (protocol); trace I/O → `../../scripts/` via `scripts/README.md`

## Checkpoints

- CP1: Goal frozen and immutable; falsification pre-check run when falsity suspected.
- CP2: Counterexample search done with range recorded; Skeptic Pass answered; elimination reasons logged.
- CP3: Library-first at least 2 tools recorded; search artifacts carry independent verification commands.
- CP4: All conclusions sent to four-tier check with D2 labels; dead ends traced; no silent loosening.

## Common pitfalls

| Pitfall | Remedy |
|---|---|
| Evolution without an exact checker | Enforce eligibility; unscoreable tasks stay in prove lane |
| Target constant leaks into prompt | Constant only in TARGET_VALUE; override by env var for reproduction |
| PySR Float32 ruins identification | precision=64; floats must pass PSLQ/Rationalize loop |
| Uncertified falsification claims | REFUTED requires typechecked negation; else WITNESS_UNCERTIFIED / INCONCLUSIVE |
| Silent proposition loosening | Immutable statement; new version plus reason for every restatement |
| Branch explosion | Top-k plus KeepBestN plus equivalent-state dedup |
| Patch loop at one spot | Switch paths on Iterate; same-cause repeats switch strategy |
| Multiple sorries filled at once | One gap at a time; compile after each fill |
| Single library lookup then reinvent | Hard gate of at least 2 tools with recorded path |
| Perfunctory reduction twice or more | Stop-loss: new perspective, new lane, or human prune |
