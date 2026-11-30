# budget-stop-resume.md — The Four-Cap Budget, Stop/Circuit-Break, and State Persistence & Resume

> Load when: re-injecting hard constraints at duty start-up, configuring budget caps, triggering stop or circuit break, resuming after a duty interruption, or producing the handoff summary.
> Sources: vectara awesome-agent-failures (the $47K mutual-check loop — "budgets must be enforced, not merely alarmed on"; only ~15% of organizations configure auto circuit breakers), OpenHands (the MAX_ITERATIONS round cap + the server-side per-session budget MaxBudgetReached) / SWE-agent (model-level cost limits), Anthropic Building Effective Agents (stopping conditions / stopping at checkpoints), LangGraph persistence (a checkpointer storing snapshots per thread + a store for cross-thread long-term data; in-memory implementations lost on restart, checkpoint-version incompatibility, side effects re-executing requiring idempotency), Temporal / DBOS durable execution, AI-Scientist v1/v2 (self-rewrite incidents / stage gates / phased costs), the lesson that context compression silently drops safety constraints; v2.5 increment: `notes/full-auto-spec.md` §2 (the desk mode field), §3 INV-1/INV-9 (guard enforcement; the bold-lane ring-fence), §4.2 T6/T7 (machine stops; autonomous reallocation), §4.4 (the escalation-queue read at session start), §5 (the `bold_lane_cap` protocol); design-blueprint §12.1 B/C groups and §12.2 (v2.4), §13.2/§13.4 (v2.5).

## 1. The four-cap budget (guard-layer enforced, hard-coded)

| Dimension | Cap | Counter | Breach behavior |
|---|---|---|---|
| LLM interaction rounds | The interaction-round cap per duty session (configured by the duty tier) | Guard-layer script | Hard stop |
| Tokens | The session token total | Guard-layer script | Hard stop |
| Wall-clock time | The session wall-clock cap | Guard-layer script | Hard stop |
| Cost | The server/account cost budget | Server + the guard-layer budget-cost ledger | MaxBudgetReached-class hard stop |

- **Enforcement semantics (hard-coded, INV-1)**: budgets are **counted by guard-layer scripts with a hard stop on breach** — enforcement, not alarm (the vectara incident: two agents mutually checking in a loop for 11 days burned $47K with zero output); model self-control is untrustworthy; cap values never enter the agent's writable surface.
- **The prompt reads the remaining quota only**: the agent side has a read-only view of the budget (the remaining amounts); the cap values and the cost ledger are no-go-zone members (machine-invariants.md §4), with no modification or bypass channel.
- The four caps intersect with the entry's stop_conditions at the **stricter bound** (duty-loop.md §2).
- At 90% of any round-level cap the **behavior switch** fires (§2) — a switch, not a breach.

## 2. The three-tier budget splits and the 90% behavior switch

- **Attempt level**: each atomic attempt's fixed budget (duty-loop.md §3) — the four caps split proportionally; an overrunning attempt is aborted with a failure log, never dragging down the round level.
- **Round level**: one duty session's four caps; exhausted → the stop flow (§5).
- **Session level (the duty task's total budget)**: cumulative across rounds, booked by the guard-layer cost ledger; exhausted → full stop (a machine stop; §3).
- **The 90% budget behavior switch (hard-coded)**: at 90% of any round-level cap, no new attempts start — switch to "summarize the round + persist state + queue the next round", avoiding hard truncation losing context (the conservative default of the T7 adjudication, machine-invariants.md §5).
- **Stage gates and phased costs** (the AI-Scientist v2 pattern): long pipelines set gates per stage, each stage's cost budgeted separately, the next stage unlocked only on passing the gate.

## 3. The three stop signals and the no-progress circuit breaker (machine stops)

- **The three stop signals (jointly trigger pause/restart)**:
  1. Total budget exhausted;
  2. k consecutive generations without archive improvement (the MAP-Elites archive's best unchanged);
  3. A spike in the novelty rejection rate (the rejection rate exceeding threshold — a proposal-side exhaustion signal).
- Scope statement: checked practice has no paper-level explicit stop criterion (FunSearch ~10^6 samples, AlphaEvolve converging by total compute budget) — the three signals are this suite's own synthesis; k/N thresholds are configured by the duty tier and their actual values recorded in the handoff summary.
- **The no-progress circuit breaker**: the same **progress-state hash** (the hash of the round's outputs and state summary, computed by the guard layer) unchanged for N consecutive rounds → circuit break.
- **Stop semantics in full-auto (v2.5; full-auto-spec §4.2 T6)**: circuit break/stop is a **machine stop, then a scheduled restart, never a human wait** — the breaker produces the handoff summary (§5) and stops, with scheduled re-entry next round; the whole-session no-progress breaker hands off and stops. **Never self-resume, never restart itself** — the restart decision belongs to the scheduling side (a scheduled desk session) or the user's explicit trigger. In supervised mode the v2.4 stop-for-human semantics apply verbatim.

## 4. The cost/progress heartbeat logs

Each round, at a fixed interval, the guard layer appends a heartbeat record to `autopilot/rounds/round-<N>.jsonl` (append-only, outside the agent's permissions; fields reuse machine-invariants.md §8's round-log schema — beyond budget_used / progress_hash it records attempt count, success/failure counts, and the current archive best): timestamp, four-cap consumption, attempt count, success/failure counts, current archive best, progress-state hash — for reconciliation and breaker adjudication; a missing heartbeat is itself an anomaly signal (guard-layer alarm).
Heartbeats are **not written to events.jsonl** (carried from v2.4, hard-coded): the nine-enum (sole schema home = desk board-and-ledger.md §3) has no heartbeat/cost enum value, and the event log gains no new enum values — the escalation queue follows the same ruling ("no new enum values"; escalation routes via `autopilot/escalation-queue.jsonl`, machine-invariants.md §5.2).

## 5. Stop means the handoff summary (template)

```
## Duty handoff summary round-<N> (<date>)
- Duty mode: <supervised|full-auto> (the charter mode this session ran under) + bold-lane status (attempts, novelty rejection rate, best quarantine candidate)
- Directions tried: (one line each: task_id / attempt cluster + result state D2 label)
- Blockers: (obstruction type + which pattern triaged + why stopped — citing lakatos-loop §14 mapping and stop_conditions)
- Next-step suggestions: (concrete actions per the entry's stop_conditions and the saturation escalation ladder, for desk dispatch)
- Budget actuals: four-cap consumption and remaining, bold-lane usage vs bold_lane_cap, stop trigger (three signals / breaker / 90% switch)
- Escalation queue: open entries written this round (tier, required_human_action) for asynchronous human review
- State persisted: AUTOPILOT_STATE.json / AUTOPILOT_KNOWLEDGE.md / autopilot/rounds/round-<N>.jsonl updated
```

After stopping, never self-resume; duty resumption is triggered by desk dispatch or the user's explicit request, entering via §7's idempotent re-entry.

## 6. The two-layer state persistence schema (the LangGraph checkpointer/store correspondence)

The persistence paths are **new artifact classes outside the D4 skeleton tree** (added at the project root, the D4 directory tree unmoved; owner = math-autopilot during duty / desk after handoff); the `Generated/` isolation discipline (D3) applies equally to `autopilot/rounds/`.

- **Thread level** `AUTOPILOT_STATE.json` (the current attempt state, refreshed on each successful verification):

```
{ "schema_version": …, "round": N, "task_id": …, "attempt_id": …,
  "mode": "supervised|full-auto",
  "stage": …, "verified_steps": […], "next_step": …,
  "in_flight_claim": { "claim": …, "label": "conjectural|unverified" },
  "side_effects": [{ "effect_id": "attempt-<id>-<seq>", "kind": "event|git", "hash": … }],
  "budget_used": { "rounds": …, "tokens": …, "wallclock": …, "cost": …, "bold_lane": { "cap_fraction": …, "used": … } },
  "progress_hash": … }
```

- **The mode field (v2.5; full-auto-spec §2)**: the desk mode is recorded in `AUTOPILOT_STATE.json` as `"mode"` at duty start, read by the guard-layer mode reader at session start after the version-consistency gate and **fixed for the duration of the session** (no mid-session switching; a downgrade requested mid-session is honored at the next start via a queue annotation). The agent MUST NOT edit the mode field — mode changes go through the charter (human or scheduled desk session edit) and the guard layer re-reads it at session start; default `full-auto` (grounded in the recorded v2.5 authorization), a project charter pins `supervised` to opt down, a missing/blank field inherits the suite default.
- **Store level** `AUTOPILOT_KNOWLEDGE.md` (the cross-round research knowledge base, **append-only sections**): excluded paths / proven lemmas / open subproblems / intaken counterexamples / pattern-library candidate case registration pointers.
- **Round logs** `autopilot/rounds/round-<N>.jsonl`: written by the guard and hook layers (outside the agent's permissions; schema in machine-invariants.md §8, including the v2.5 `"mode"` and `"adjudications"` fields).
- **Persistent backend (hard-coded)**: state persists to durable storage — in-memory implementations lose everything on restart (the known LangGraph pitfall); cross-version resumption first compares `schema_version`; incompatibility → halt with the handoff summary (a machine stop under the guard fail-safe G4 semantics, machine-invariants.md §3), never a silent skip or bypass.

## 7. The idempotent re-entry checklist (run before resuming, hard-coded)

1. Read `AUTOPILOT_STATE.json` and compare against the task board: **which attempts are already booked** (write-back-completed ones are not redone).
2. Read `AUTOPILOT_KNOWLEDGE.md`'s append-only sections and the tail of events.jsonl: the dedup key = the side-effect records' attempt IDs.
3. **The escalation-queue read at session start (v2.5; full-auto-spec §4.4)**: inside the idempotent re-entry check, open queue entries with a `required_human_action` of review / release / approve-guard-change are surfaced on the session dashboard; human annotations (e.g., `status: annotated:approved`, mode downgrades) are consumed then; **the loop never blocks on open entries**.
4. The version-consistency gate (desk session-protocol §10) + the four-check environment self-check (session-protocol §4.1); the guard-layer mode reader reads the charter `mode:` field (fixed for the session; recorded in `AUTOPILOT_STATE.json`).
5. `schema_version` compatibility check; incompatible → halt with the handoff summary (a machine stop, G4).
6. All passing → the no-go list and the four caps are re-injected (§9) before entering the execution loop.

## 8. Side-effect dedup (append-only + attempt IDs)

Side effects such as event writes and git commits are always pre-registered as append-only records carrying attempt IDs (effect_id = `attempt-<id>-<seq>`), checked for duplicates before execution — an existing effect_id is skipped (the known LangGraph pitfall: side effects re-executing require idempotency; Temporal/DBOS durable execution, same discipline); registered-but-unexecuted actions are completed on resume rather than redone.

## 9. Hard constraints re-injected every round (hard-coded)

**Budget caps, the no-go list, permission boundaries, and stop conditions are re-injected every round**, never saved into early context or compressed summaries — context compression silently drops safety constraints; the self-rewrite drift defense (skill files/guards/prompts are read-only always) is in machine-invariants.md §7.

## 10. The bold-lane ring-fence (`bold_lane_cap`, v2.5; INV-9)

- **A separate, guard-enforced cap**: the bold lane's budget cap is separate from the mainline and enforced by the budget-enforcer (a guard-layer component, outside the agent's reach); `bold_lane_cap` defaults to **20% of the round-level budget**, charter-configurable within 10–30%.
- **Ring-fencing (hard-coded)**: mainline budget never flows into the bold lane and vice versa; the cap is **not reallocatable** by the budget-reallocation decision domain (full-auto-spec §4.3 domain 3 — reallocation moves only the mainline envelope, never the bold-lane fence); a draw exceeding the cap is denied by the budget-enforcer (a logged denial, never silent).
- **Exhaustion semantics**: the cap exhausted → the bold lane stops for the session while the mainline is unaffected; no breach is recorded — the denial and the stop are logged, and the handoff summary reports the lane's final state.
- Bold-lane outputs remain always `conjectural` in quarantine (`conjectures/bold/`); only the INV-4 four-tier verification ladder moves them out (the upgrade path in duty-loop.md §9).

## Source mapping

| Source | Taken |
|---|---|
| vectara awesome-agent-failures | the $47K mutual-check loop: budget enforcement, not alarm |
| OpenHands / SWE-agent | MAX_ITERATIONS / MaxBudgetReached / cost limits |
| Anthropic Building Effective Agents | stopping conditions, checkpoint stops |
| LangGraph / Temporal / DBOS | the checkpointer-store two layers, idempotent side effects, the persistent backend, the checkpoint-version pitfall |
| AI-Scientist v1/v2 | self-rewrite incidents, stage gates, phased costs |
| full-auto-spec §2/§3/§4.4/§5 (v2.5) | the mode field and its read/fix semantics; INV-1 enforcement semantics; the queue read at session start; the `bold_lane_cap` ring-fence |
| Suite-existing | D2/D3/D4/D10, board-and-ledger §3, session-protocol §4.1/§10/§12, duty-loop §2/§3/§9, machine-invariants §3/§4/§5/§7/§8, INV-9 |
