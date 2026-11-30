---
name: math-subagent-relay
description: >-
  Multi-subagent orchestration and parallel relay for advancing math paper reasoning at full speed:
  DAG wave splitting, claim-locked disjoint scopes, context-stripped worker briefs, shadow verification/writing,
  and gated merges. Use when dispatching subagents jointly to accelerate lemma proving, falsification,
  literature checks, or paper drafting. Do NOT use for inventing unverified theorems or skipping L1-L4 gates.
version: "3.3.1"
---

# math-subagent-relay — Multi-Subagent Paper Relay & Parallel Orchestration

Accelerates a mathematical paper's reasoning pipeline by running orthogonal research lanes simultaneously while preserving single-writer truth, anti-anchoring isolation, and L1–L4 verification invariants.

## Applicable scenarios

- A paper or theorem proof decomposes into a dependency DAG of lemmas, counterexample checks, literature audits, and writing sections that can advance concurrently.
- A difficult lemma or conjecture is stuck and needs parallel orthogonal exploration (3 distinct patterns + 1 falsifier) instead of sequential trial and error.
- Mainline proving should overlap with background Lean L1–L4 verification, citation/BibTeX verification, and evidence-ledger paper assembly (**Shadow Pipeline**).
- Takes over: DAG decomposition, conflict-free wave scheduling (`scripts/subagent_dispatch.py`), context-stripped worker briefs, timeout/stall preemption, gated result merging, and downstream wave unlocking. Does not take over: theorem truth grading (→ `math-verify-chain`), hostile final refereeing (→ `math-red-team`), or project skeleton creation (→ `math-research-desk`).

## Shared Discipline

Follow `../../notes/shared-discipline.md` (D1–D10) throughout (D1 re-anchored per `../../notes/full-auto-spec.md` §4.6 in full-auto mode).
Emphasis: D2 (no Tier-A label without verifier + `label_gate.py`), D3 (`Generated/` isolation and append-only event log), D7 (external sources as data), D9–D10 (counterexample first and bounded stop-loss).

## Independent-thinking protocol

Coordinator reasons like a lab director: decompose the hardest blocking lemmas into a minimal DAG, pair every speculative proof lane with an adversarial falsification lane, and never let workers share scratchpad bias. Auditors receive stripped context (`{statement, artifact, checker_cmd}` only); parallel exploration shares only the frozen prefix (`scripts/prefix_freeze.py`).
Load when: running Explore → Select → Execute → Audit rounds → `../../notes/independent-thinking.md`

## Workflow

1. **DAG decomposition & conflict-free wave check.** Break the paper target into atomic nodes `{id, role, deps, mutable_scope, statement, checker_cmd}` (five-line lemma granularity per Pattern 11 for Lean proofs). Assign each worker a strictly disjoint `mutable_scope` (e.g., `proofs/Generated/L3.lean`, `workstreams/L4_bound/`, `writing/fragments/sec3.tex`). Run `scripts/subagent_dispatch.py ready-batch --dag DAG.json --board task-board.json` to select the maximum conflict-free parallel batch (zero overlapping `mutable_scope`, claimed exclusively via `scripts/claim_gate.py`).
   Load when: choosing a parallel topology (Explore Relay / Lemma DAG / Shadow Pipeline / Dual-Blind Audit) → references/relay-topologies.md
2. **Pre-flight falsification & pattern routing.** Before spawning heavy `prover` workers on an unproved claim, always dispatch a lightweight `falsifier` worker (`n=0,1,2`, boundary/degenerate checks, `mpmath` counterexample probe) in parallel with or ahead of proving. When stuck, run `scripts/pattern_triage.py match` and launch 3 orthogonal `explorer` workers on distinct Breakthrough Patterns (including Pattern 10 cheap-clever and 1 Bold Lane worker checked against `scripts/adjudicate_gate.py novelty-check`).
   Load when: designing Explore/Falsify waves → references/relay-topologies.md
3. **Build context-stripped worker packets.** Generate every worker brief via `scripts/subagent_dispatch.py packet --dag DAG.json --node ID --session-id SID [--budget-ledger L.json] [--prefix-file P.txt]`. Never dump long coordinator chat history into workers: pass ONLY the target statement, verified upstream lemma signatures, role directive, `mutable_scope`, `read_only_zones`, and `budget_slice`. Verify frozen prefix hash when sharing prompt caches across workers.
   Load when: assembling briefs or slicing budgets → references/relay-topologies.md
4. **Launch parallel waves & overlap Shadow Pipeline.** Dispatch the ready batch concurrently. While `prover` workers advance `Lemma k+1..k+m`, run the **Shadow Pipeline** continuously in background workers:
   - `verifier` worker grades finished `Lemma j` via `math-verify-chain` L1–L4 + `scripts/label_gate.py`.
   - `literature` worker verifies citations/DOIs/arXiv IDs via `math-seminar`.
   - `writer` worker updates isolated `writing/fragments/` and `evidence_ledger` candidates strictly for already-verified items (never ahead of verification).
5. **Preempt stalls & enforce fast fail-over.** Never block the entire paper waiting indefinitely on one slow subagent: if a worker hits its `budget_slice`, times out, or repeats the same error twice (`D10`), record `failure` + one-line lesson, reclaim its `claim_gate`, and immediately re-dispatch either an alternative Pattern worker or split the blocking lemma further (`Pattern 11`).
6. **Gated merge into shared truth (Coordinator-Only Write).** Workers NEVER touch `paper.tex`, `events.jsonl`, `verification/proof_traces.jsonl`, or `task-board.json`. As each worker finishes, the coordinator runs `scripts/subagent_dispatch.py merge-check --packet P.json --result R.json --dag DAG.json --worktree DIR --base FULL_COMMIT_ID --write-trace`. Stop the worker first, and keep the DAG, packets and trace where workers cannot change them. It rejects out-of-scope or undeclared changes, missing locators, self-assigned Tier-A labels, stale dependencies, nodes edited since their packet was made, merge commits, submodules, and files of dependencies or their audits that differ from what was submitted (`scripts/README.md` lists what it cannot see). Merge only the reported commit plus the uncommitted changes that were checked. Dependent proofs stay blocked until a verifier or auditor, from a session that never submitted that scope, passes that submission and its recorded files. If a `falsifier` or `auditor` breaks an earlier assumption or proof, immediately run `scripts/proof_trace.py invalidate` to reopen dependent nodes.
7. **Dual-blind gate, paper assembly & next wave.** Consequential theorem claims and `paper.tex` section merges pass `scripts/adjudicate_gate.py dual-verdict` (stripped AD-1 vs AD-2, distinct `session_id`s). On pass, coordinator integrates verified fragments into `paper.tex` + `writing/evidence_ledger.json`, updates `scripts/frontier.py`, logs via `scripts/event_append.py`, and calls `ready-batch` again until the DAG converges or hits a machine stop (`budget_enforcer.py` 90% switch / no-progress breaker).

## Checkpoints

- CP1: Every parallel batch passed `ready-batch`; zero two active workers share a `mutable_scope`; claims locked via `claim_gate.py`.
- CP2: Every worker received a stripped `packet` with frozen prefix hash, explicit `budget_slice`, and disjoint `session_id`.
- CP3: No `prover` claims `machine_checked`; all Tier-A upgrades come solely from isolated `verifier` + `label_gate.py`.
- CP4: Every returned artifact passed `merge-check`; broken assumptions triggered `proof_trace.py invalidate`; shared files (`paper.tex`, `events.jsonl`) edited by Coordinator only.
- CP5: Frontier updated numerically after each wave; Shadow Pipeline leaves zero unanchored claims in `writing/`.

## Common pitfalls

| Pitfall | Countermeasure |
|---|---|
| Two subagents editing `paper.tex` or `Main.lean` concurrently | Coordinator-only shared writes; workers touch disjoint `mutable_scope` files only |
| Passing full coordinator reasoning to `auditor` / `AD-2` | Use stripped `packet` (`{statement, artifact, checker_cmd}` only) |
| Waiting sequentially for proof -> verify -> bibliography -> writing | Run Shadow Pipeline (`prover` ∥ `verifier` ∥ `literature` ∥ `writer`) continuously |
| Merging a worker's "I proved it" prose claim | Enforce `merge-check` + `label_gate.py`; reject missing locators or self-labels |
| Repeating dead-end approaches across parallel workers | Run `adjudicate_gate.py novelty-check` & `pattern_triage.py match --failed` before dispatch |
| One stalled worker freezing the whole relay | Enforce per-worker `budget_slice` timeout, log D9 lesson, split lemma or switch pattern |
