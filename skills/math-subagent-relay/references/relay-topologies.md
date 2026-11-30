# Relay Topologies & Subagent Dispatch Playbook

> Load when: decomposing a math paper into parallel subagent waves, wiring the Shadow Pipeline,
> isolating AD-1/AD-2 reviewers, or handling stalled workers (`SKILL.md` steps 1–7).

---

## 1. Golden Rules of Parallel Math Acceleration

1. **Single-Writer Shared State (INV-3 / INV-8):** Workers NEVER directly modify `paper.tex`,
   `task-board.json`, `events.jsonl`, `verification/proof_traces.jsonl`, `FRONTIER.md`, or
   `writing/evidence_ledger.json`. Only the Coordinator writes shared files after `merge-check`.
2. **Disjoint Mutable Scopes:** Before launching wave $W$, every active worker $i$ owns an exclusive
   directory or file (`proofs/Generated/Lemma_<id>.lean`, `workstreams/<id>/`, `writing/fragments/<id>.tex`).
   `scripts/subagent_dispatch.py ready-batch` automatically defers any ready node whose `mutable_scope`
   overlaps an already-dispatched worker in the same wave.
3. **Strip Context to Speed Up & Prevent Anchoring:** Long conversation transcripts cause both
   token bloat and confirmation bias. Always spawn workers from `subagent_dispatch.py packet`,
   passing only `{statement, verified_deps, role_directive, mutable_scope, checker_cmd}`.
4. **Shared Frozen Prefix for Cache Hits:** When dispatching 2–4 parallel workers (e.g., Explore-A/B/C),
   keep the system/instruction prefix byte-identical (`scripts/prefix_freeze.py`) and put route-specific
   framing at the tail so prompt caches hit across workers.

---

## 2. Four High-Velocity Relay Topologies

### Topology A — Diverge-Converge Speculative Relay (For Hard/Stuck Claims)

Use when a central lemma or conjecture has stalled. Launch **4 workers concurrently**:

| Worker | Role | Brief Focus | Budget Slice |
|---|---|---|---|
| `W1` | `falsifier` | Hunt counterexamples on `n=0,1,2`, boundary equalities, `mpmath` / `decide` | 10% |
| `W2` | `explorer` | Route 1 from `pattern_triage.py` (prioritize **Pattern 10 cheap-clever** first) | 20% |
| `W3` | `explorer` | Route 2 from an **orthogonal** Pattern (e.g., Pattern 2 Entropy or Pattern 3 Algebraize) | 20% |
| `W4` | `explorer` (Bold) | Route 3 unconventional / Pattern 7 translation (must pass `adjudicate_gate.py novelty-check`) | 15% |

- **Fast Preemption:** The moment `W1 (falsifier)` returns a verified counterexample (`REFUTED` with
  typechecked negation or exact numerical witness), cancel/discard `W2–W4`, run `proof_trace.py invalidate`,
  and either refine the conjecture (Lakatos loop) or record `DISPROVED`.
- **Convergence:** Otherwise run `auto_research.py adjudicate` across `W2–W4` + `pattern_triage.py check-scaffold`,
  promote the single strongest route to a `prover` wave, and archive the losing routes with D9 one-line lessons.

---

### Topology B — Blueprint Lemma-DAG Pipeline (Pattern 11 Scale-Out)

Use once the proof structure is mapped. Break the paper proof into **5-line-granularity sublemmas**
with explicit `deps`:

```json
{
  "task": "MainTheorem",
  "nodes": [
    {"id": "F0_sanity",   "role": "falsifier", "deps": [], "mutable_scope": "certsearch/f0/", "priority": 9},
    {"id": "L1_entropy",  "role": "prover",    "deps": ["F0_sanity"], "mutable_scope": "proofs/Generated/L1.lean", "priority": 8},
    {"id": "L2_symmetry", "role": "prover",    "deps": ["F0_sanity"], "mutable_scope": "proofs/Generated/L2.lean", "priority": 8},
    {"id": "V1_L1",       "role": "verifier",  "deps": ["L1_entropy"], "mutable_scope": "verification/L1/", "priority": 9},
    {"id": "W1_sec3",     "role": "writer",    "deps": ["V1_L1"], "mutable_scope": "writing/fragments/sec3_L1.tex", "priority": 5}
  ]
}
```

- Run `subagent_dispatch.py ready-batch --dag DAG.json --max-workers 4 --format json` after every completion.
- Newly `DONE-SUCCESS` nodes immediately unlock downstream nodes without waiting for an entire artificial "phase" to end.
- **Hardest-Step-First Priority:** Set higher `priority` on the central bottleneck lemma (`blocking_lemma`) so easy scaffolding never consumes budget before we know the main obstacle closes.

---

### Topology C — Shadow Pipeline: Prove ∥ Verify ∥ Literature ∥ Draft

Never wait until *every* theorem is proved to start verifying, checking references, and drafting:

| Lane | Active Simultaneously With | Allowed Output | Gate Before Entering `paper.tex` |
|---|---|---|---|
| `prover` (`Lemma k+1`) | Everything else | `proofs/Generated/Lemma_<k+1>.lean` | `verifier` L1–L4 |
| `verifier` (`Lemma k`) | `prover (k+1)` | `verification/<k>/{L1..L3,rg_scan}.log` | `scripts/label_gate.py` exit 0 |
| `literature` | `prover` & `verifier` | `survey/bib_candidates/<topic>.json` + verified DOI/arXiv | `D6` stable identifier + boundary |
| `writer` (`Section j`) | `prover (k+1)` | `writing/fragments/sec_<j>.tex` + `[claim][evidence]` pairs | Only cites `machine_checked` / verified `survey/` items; never patches proofs |

- **Zero-Drift Rule for `writer`:** A `writer` worker may draft notation, motivation, and *verified* theorem/lemma proofs from completed ledger anchors only. Unproved items may appear strictly inside `\unproven{...}` placeholders in fragments and NEVER enter final submission prose as proved.

---

### Topology D — Stripped Dual-Blind Audit Gate (Anti-Anchoring Convergence)

Before promoting any major theorem or merging a full section into `paper.tex`:

1. Strip all exploratory scratchpads, failed trials, and author self-justification.
2. Spawn two isolated workers concurrently with distinct `session_id`s (and different model families when available):
   - **`AD-1 (Advocate)`**: given `{statement, proof_artifact, checker_cmd}`, builds the strongest locator-backed case that every hypothesis holds and every step follows.
   - **`AD-2 (Adversary)`**: given the identical stripped packet plus stance *"Start from the assumption that the work is broken somewhere"*, hunts quantifier swaps, vacuous hypotheses, limit-interchange gaps, or hidden circularity.
3. Feed both JSON outputs into `scripts/adjudicate_gate.py dual-verdict --subject "<claim or section>" --trigger T1 --ad1 ad1.json --ad2 ad2.json --producer-session SID --queue autopilot/escalation-queue.jsonl`.
   - `exit 0 (EXECUTE)`: both `AGREE` with distinct sessions and structured locators → Coordinator merges into `paper.tex` / `facts`.
   - `exit 3 (CONSERVATIVE_DEFAULT)`: any disagreement, missing locator, or isolation error → stays candidate, dissent queued asynchronously, exact `file:line` gap dispatched to a targeted repair worker.

---

## 3. Standard Dispatch Loop (Copy-Paste Execution Sequence)

```bash
# 1. Compute conflict-free ready wave (--board keeps it clear of active claims)
py -3 -I scripts/subagent_dispatch.py ready-batch --dag DAG.json --board task-board.json --max-workers 4 --format json

# 2. Generate stripped packet per ready node (reuse frozen system prefix for cache hit)
py -3 -I scripts/subagent_dispatch.py packet --dag DAG.json --node L1_entropy --session-id w-r1-L1 --budget-ledger budget.json --prefix-file prefix.txt --out packets/L1.json

# Before launch, the coordinator creates each worktree from a commit that contains all merged dependencies and
# their audit reports, and records its full ID as BASE (git rev-parse HEAD). Workers must not merge other
# branches or use submodules. Keep DAG.json, packets/ and the trace outside the worktrees.

# 3. Launch subagents concurrently with packet.brief_prompt (each writes ONLY inside mutable_scope and returns result JSON)

# 4. Stop the worker, check the result against the actual files, then record the trace
#    (merge only the reported commit plus the uncommitted changes that were checked)
py -3 -I scripts/subagent_dispatch.py merge-check --packet packets/L1.json --result results/L1.json --dag DAG.json --worktree ../wt-L1 --base "$BASE" --write-trace --round 1

# 4b. A proof stays unverified until a verifier/auditor node from another session returns
#     "audit_verdicts": {"L1_entropy": "PASSED"} for those exact files; FAILED always re-opens it. If a dependency
#     changes, or loses its audit, results that used it become stale. So does a result whose DAG node is edited
#     (anything except priority and cost), so make a new packet after editing a node.

# 5. If verifier or falsifier broke an assumption, cascade-reopen affected nodes immediately
py -3 -I scripts/proof_trace.py invalidate --task MainTheorem --assumption "smooth boundary" --reason "counterexample on Lipschitz corner"

# 6. Re-compute frontier and repeat step 1 until converged or budget/no-progress stop fires
py -3 -I scripts/frontier.py task-board.json --out frontier.json
```

---

## 4. Stall, Timeout & Escalation Rules

- **Worker Timeout / Budget Exhausted:** Immediately mark `status: "failure"` with a D9 lesson describing where it stalled; release `claim_gate.py` lock so the coordinator never deadlocks.
- **2x Same-Cause Failure on One Node:** Do NOT respawn the identical worker prompt. Either split the node into smaller sub-lemmas (`Pattern 11` decomposition) or trigger Topology A (`pattern_triage.py match --failed <prev>`) to switch routes.
- **Global Guardrails Still Apply:** Every worker consumes out of the single shared `budget_enforcer.py` ledger (INV-1); at 90% of any round cap, stop dispatching new waves, run `merge-check` on finished results, persist handoff summary, and exit cleanly for scheduled re-entry.
