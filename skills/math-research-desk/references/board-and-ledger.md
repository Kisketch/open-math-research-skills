# board-and-ledger.md — Unified Task Board API and Event Log Rules

> Load when: maintaining the task board, writing `events.jsonl`, running frontier contradiction detection, registering tasks, or assembling the five-piece handoff set.

## 1. Task entry schema (all fields)

Register once, consumed by many (formal-conjectures unified API mode: the issue tracker is a structured interface between mathematicians and AI, with @[category]/@[AMS] metadata; intake problem cards are isomorphic to this task board):

| Field | Required | Notes |
|---|---|---|
| id | ✓ | Unique identifier within the task board |
| title / statement | ✓ | Precise statement; statement hygiene follows math-intake (quantifier order / bounds / domain / implication direction) |
| category / msc | ✓ | Exactly one category + at least one subject tag/MSC code (formal-conjectures mode) |
| difficulty | ✓ | Difficulty tier, assessed by the scheduling role; input for door picking and assignment |
| depends_on | — | Dependency edges (ETP blueprint dependency-graph mode: machine-readable backlog + dependency edges) |
| status | ✓ | Suggested enum unclaimed / claimed / ready_for_review / done / abandoned; the state machine may be trimmed per project; mutual-exclusion checks depend only on claimed_by |
| claimed_by | — | Claimer; the target field of mutual-exclusion checks |
| acceptance_criteria | ✓ | What counts as done — executable criteria (e.g., Lean statement name + required verification level; certificate file + re-run command) (VeryMath mode) |
| stop_conditions | ✓ | When to stop — budget / rounds / wall clock (D10 bounded budget) (VeryMath mode) |
| forbidden_claims | ✓ | Forbidden claims — e.g., "do not claim the theorem is true without a counterexample search" (D9 contract sentence) (VeryMath mode) |
| discussion_link | — | Link to the discussion record (link only; do not embed discussion content) |

## 2. Task-creation authority and claiming protocol

- **Task-creation authority is restricted to the scheduling role** (equational_theories kanban: organisers create tasks, maintainer = PI): other sessions/roles that spot a new task → propose it via a `proposed` event → user confirms → the scheduling role registers it. No session may write new entries to the task board directly.
- **Claim mutual exclusion is enforced by scripts/CI, not by good faith** (ETP CI mode):
  1. Run the mutual-exclusion check before claiming: read the task board, assert the target entry's `claimed_by` is empty;
  2. "Check + write-back" completes inside one deterministic function (a single read-modify-write), leaving no race window;
  3. In CI, a failing check task replaces human reminders — a failed mutual-exclusion check fails the merge.
- **Discussion records are separate from the task board** (equational_theories Zulip mode): the task board holds structured entries only; long discussions go to the discussion layer, and entries keep only a `discussion_link`.
- **Two-layer trust** (equational_theories): task outputs are recorded in two layers, proven / conjectured; only the proven layer (a D2 qualifying label or a reference carrying explicit status) may enter the wiki.

## 3. Event log (append-only events.jsonl, D3) — sole schema home of the nine event-type enums

- One JSON object per line: `{"ts", "event_type", "actor", "ref", "summary", "provenance"}`; `ref` points to a task id or file path; `provenance` points to session logs / artifacts.
- **Fixed event-type enum (nine, hard-coded; this table is the suite's sole schema home — D3 and each SKILL.md reference this table only and do not copy the list)**:

| event_type | Semantics |
|---|---|
| proposed | Propose a new task / conjecture / route |
| computed | Computation finished (numeric evidence logged) |
| proved | Proof finished (state the verification level) |
| refuted | Counterexample / refutation (attach the counterexample and search scope, D9) |
| modified | Modified an existing artifact |
| literature | Literature event (new citation / restatement / search boundary) |
| verified | Passed verification (verify-chain grading written back) |
| review | Referee / review event |
| abandoned | Route abandoned (must carry one lesson, D9) |

- **Reject synonym variants**: free-form verbs such as found / discovered / derived / tried / finished are always mapped back to the enum or rejected at write — prevents timeline splits.
- **Deterministic writes** (ARIS Research Wiki deterministic-writer mode): writes go through a deterministic script/function (same input, same output; idempotent) to prevent data loss on "regeneration"; hand-editing events.jsonl is forbidden; an append failure must abort with an error and must never continue silently.

## 4. Minimal set of supporting scripts

| Script/function | Responsibility |
|---|---|
| Mutual-exclusion check (claim gate) | After asserting claimed_by is empty, atomically write back the claim; CI attaches a check task |
| Event write function | The only legal write entry point: enum validation + append + error on failure (append-only) |
| Frontier generation script | Computes resolved fraction from the registry / task board; **hand-editing frontier.json is forbidden** |
| Contradiction detection script | The same object marked realized and impossible at once → raise a red flag and freeze |
| Consistency reconciliation script | Three-way reconciliation: three-layer files ↔ task board ↔ events.jsonl (run at end) |

## 5. frontier.json contradiction detection

- frontier.json is generated by a computation script; **hand-editing is forbidden** (same convention as math-intake's frontier.json);
- The resolved fraction is numeric; for discretely parameterized problems, record resolved / realized / impossible case by case;
- The same object marked realized and impossible at once → raise a red flag and freeze the entry pending human adjudication;
- Snapshot numbers citing external libraries (formal-conjectures etc.) must be bound to a version tag (bench-v{N} mode — the upstream evolves monthly with mathlib, so the numbers drift).

## 6. Five-piece handoff set templates (D4)

| File | Content |
|---|---|
| START_HERE.md | Session handoff header: current state / continuation task / selected doors / background literature sweep |
| RESULT.yaml | Four result states (PROVED / DISPROVED / PARTIALLY_RESOLVED / UNRESOLVED) + D2 conclusion labels + evidence pointers |
| PROBLEM.md | Precise problem statement (goal-frozen version) + allowed sources |
| FACTS.ref.yaml | Fact-graph references (fact ID → source/status) |
| FRONTIER.md | Numeric frontier snapshot (resolved fraction + delta from the previous session) |

Acceptance criterion: a new session resumes by reading only the five-piece set, without conversation history. **The sole canonical text of the four-state result iron rule is Shared Discipline D2**; this file only locks persistence discipline: write UNRESOLVED when it is UNRESOLVED, never "close to proved" (what does not constitute a proof or refutation is governed by D2).

## 7. Source mapping

| Source | Points absorbed |
|---|---|
| equational_theories | Kanban dispatch protocol (organisers create tasks), CI claim mutual exclusion, Zulip discussion separation, two-layer trust |
| formal-conjectures | Unified API, @[category]/@[AMS] metadata, register once consumed by many, bench-v{N} snapshots |
| ETP (org survey) | Kanban task-creation authority restricted + CI mutual exclusion, blueprint dependency graph |
| VeryMath AI4Math | The required triple acceptance_criteria / stop_conditions / forbidden_claims |
| ARIS | Research Wiki deterministic writer (idempotent writes prevent data loss) |
| jhzgjhzg math_research | Five-piece handoff set, four result states |
| labyrinth-exploration | Append-only event log |
| notes/shared-discipline.md | D2 (four states/labels), D3 (enum/provenance), D4 (five-piece set), D9 (abandoned carries a lesson), D10 (stop_conditions) |
