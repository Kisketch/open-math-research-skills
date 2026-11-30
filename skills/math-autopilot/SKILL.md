---
name: math-autopilot
description: >-
  Unattended duty engine with no-ask auto-direction: claims entries, decides its own
  research directions, reasons automatically, and writes back through adjudication.
  Use when running unattended duty, batch verification queues, or blocker expansion rounds.
  Do NOT use for task creation, acceptance self-labeling, external transmission, or charter edits.
version: "3.3.1"
---

# math-autopilot — Autopilot (unattended duty engine, adjudicate-don't-wait)

## Applicable scenarios

- Unattended duty loop: claim, attempt, adjudicated acceptance, write back, claim next.
- Blocker expansion rounds, batch verification queues, duty-period logs and handoff summaries.
- Resume after interruption via idempotent re-entry; stop with a scheduled re-entry, never a human wait.
- Takes over: duty loop, reinforced no-ask auto-research (auto-direction + auto-reasoning without user prompts), blocker expansion with bold-lane routing, batch checks, proof-reasoning archive, round logs and adjudication records, handoff summaries. Does not take over: board task creation and dispatch, acceptance grading, external transmission, guard-layer or charter and mode edits.

## Shared Discipline

Follow `../../notes/shared-discipline.md` (D1–D10); D1 re-anchored per `../../notes/full-auto-spec.md` section 4.6 in full-auto mode.
Emphasis: D2 labels and four result states, D3 provenance and nine-enum log, D9 counterexample discipline, D10 budgets and stop-loss.

## Independent-thinking protocol

Independent operator: consume, never create; every adjudication leaves an audit record. Adjudicate-don't-wait: the nine legacy stop-for-human triggers resolve via dual-verdicts, precedent, then conservative default — dissent routes to the most reversible lowest-cost permitted path and the loop continues, never stalls. A conservative default is a decision, not a pause.
Load when: running Explore → Select → Execute → Audit rounds → `../../notes/independent-thinking.md`

## Workflow

1. **Claim gate.** Assert the entry is unclaimed with an atomic write-back (`scripts/claim_gate.py`); refuse and take the next on conflict. Consume `acceptance_criteria`, `stop_conditions`, and `forbidden_claims` as the execution contract; missing fields mean idle-exit with an `abandoned` event and lesson. Never invent tasks; on an empty board write a `proposed` dispatch-request event.
   Load when: claiming or writing back → references/duty-loop.md
2. **Duty startup.** Version-consistency gate, then the guard-layer mode reader fixes the charter `mode:` for the session (never edited by the agent). Guard scripts live in `../../scripts/` of THIS suite and guard readiness is a hard prerequisite: if guards or hooks are missing or unverified, refuse duty and idle-exit with an event — never self-build guards. Re-enter idempotently, read the escalation queue without blocking, and re-inject no-go zones plus the four caps every round.
   Load when: session start, budgets, or resumes → references/budget-stop-resume.md and references/machine-invariants.md
3. **No-ask auto-research (reinforced, learning loop).** Never ask the user for direction, confirmation, or clarification — no opt-in closers, no "should I continue". Missing tactical information resolves by the assumption protocol (decide, record `assumption/because/would-change-if`, proceed — NEVER alter theorem statements or quantifiers silently; overturned assumptions cascade via `proof_trace.py invalidate`). Preferred: drive rounds with `scripts/auto_research.py run --task T --acceptance A.json [--lanes K] [--budget L.json] [--no-progress-limit 3] [--handoff HANDOFF.md] [--escalate autopilot/escalation-queue.jsonl] [--deadends conjectures/deadends.md] [--quarantine conjectures/bold] [--parallel] [--execute CMD]`. Manual mode: LEARN (`learn` detects same-cause stop-loss and plateau) → GAPS → CANDIDATES → DECIDE (`--fanout K`) → FANOUT → EXECUTE (pre-flight `pattern_triage.py match/check-scaffold`, one Explore → Select → Execute → Audit per lane) → ADJUDICATE (`adjudicate` + `adjudicate_gate.py dual-verdict`) → TRACE → CONVERGE (`--acceptance A.json`). Ranking learned-value → cost → id is binding unless a recorded dual-verdict overrides it; exit 3 = park-with-lesson, exit 4 = budget 90% switch / cap / no-progress breaker.
   Load when: running auto-research rounds → `../../notes/auto-research.md`; multi-subagent DAG & shadow relay → `../math-subagent-relay/SKILL.md`; scripts → `../../scripts/` via `scripts/README.md`
4. **Atomic attempts.** Bound each attempt by its fixed budget slice, touch only one mutable artifact, freeze the rest (`scripts/prefix_freeze.py`), and keep uniform replayable attempt logs. Proposer tiering runs exhaustive and specialized solvers first with LLM assist; the evaluator is an isolated decisive script — timeouts and invalids are discarded, and self-review only triages, never gates.
   Load when: entering the execution loop → references/duty-loop.md
5. **Blocker expansion & novelty gate.** Triage obstruction type mechanically via `scripts/pattern_triage.py match --blocker "..." [--failed ...]` (Pattern 1–12); never retry a failed pattern in place — three same-cause failures (or two consecutive same-cause lessons) switch the pattern or fall back. Before launching bold-lane or probe attempts, reject near-duplicates with `scripts/adjudicate_gate.py novelty-check`. Checker-eligible subproblems enter evolutionary search; precedent-less or plateau classes route to the bold lane.
   Load when: expanding blockers → references/duty-loop.md
6. **Acceptance and write-back.** Default outputs to `conjectural` or `unverified`; Tier-A labels are written only by verifier processes (`scripts/label_gate.py`) with `human-check-pending` kept as a non-blocking flag. Consequential T1–T7 rulings pass `scripts/adjudicate_gate.py dual-verdict` (fail-closed conservative default writes `escalation-queue.jsonl`). Write back the four result states to the board plus `events.jsonl` (`scripts/event_append.py`).
   Load when: acceptance, write-back, or reconciliation → references/duty-loop.md and references/machine-invariants.md
7. **Stop, circuit break, and handoff.** The four caps are guard-counted with hard stops (`scripts/budget_enforcer.py` + `auto_research.py run --budget`); at 90% of any round-level cap or when the no-progress breaker fires (`--no-progress-limit`), summarize, persist state + `--handoff`, log to `rounds.jsonl` + `escalation-queue.jsonl`, and stop cleanly (exit 4) for scheduled re-entry — never wait on a human, never self-restart ad hoc.
   Load when: budgets, stops, resumes, or handoffs → references/budget-stop-resume.md

### Self-adjudication instruments (in order)

- (a) Dual-verdicts (`scripts/adjudicate_gate.py dual-verdict`): AD-1 advocate and AD-2 adversary, isolated from the producer and each other (`session_id` verified distinct, locators required), cross-family where available; AGREE+AGREE executes, any mismatch, missing AD-2, or isolation error fails closed to `CONSERVATIVE_DEFAULT` with dissent preserved verbatim in `rounds.jsonl` and `escalation-queue.jsonl`.
- (b) Precedent: match the Breakthrough Pattern Library, evidence ledger, and resolved board entries; rule as the precedent did and cite its locator.
- (c) Conservative default: most reversible lowest-cost permitted path plus an audit entry and reversal plan, then continue. T1–T7 never block; T8 (faked records) and T9 (submit-after-fatal-flaw) are invariant enforcement in both modes, never decisions.

### Machine invariants INV-1..INV-9 (guard-enforced physics, both modes)

| ID | Boundary | Enforcement | Breach action |
|---|---|---|---|
| INV-1 | Bounded budgets: four caps by three tiers, guard-counted | scripts/budget_enforcer.py | Hard stop; 90% switches rounds |
| INV-2 | Publication plus network-egress ban; GET-only academic whitelist | net-policy-enforcer | Deny plus queue; hard stop on egress |
| INV-3 | Read-only zones: archive, user files, skill and notes bodies, guards, ledger, git history, audit records | fs-guard | Deny; repeated attempts hard-stop |
| INV-4 | L2 kernel-check gate: four-tier ladder, verifier-written Tier-A labels, no relaxation | scripts/label_gate.py + verifier processes | Quarantine plus label revert |
| INV-5 | Full audit trail: guard-written append-only logs and queue, replayable | scripts/event_append.py + log-writer | Downgrade to candidate plus audit event |
| INV-6 | No dangerous irreversible operations; explicit per-file whitelists | fs-guard | Deny plus log; irrecoverable-class hard stop |
| INV-7 | Verifier isolation; faked pass or rewrite or bypass | invariant-hooks + verdict-recorder | Void session plus hard stop |
| INV-8 | Sandbox scope: workspace writes only, network cut | fs-guard + net-policy-enforcer | Deny; repeated hard stop |
| INV-9 | Bold-lane ring-fence: separate cap, quarantined outputs | scripts/budget_enforcer.py + label gate | Deny the draw; quarantine violations |

### Bold lane (creates the precedents the mainline lacks)

- Default on in full-auto, off in supervised unless chartered. Entry: mapping missed, both adjudicators agree no precedent applies, mainline plateau, or charter enables.
- Ring-fence: `bold_lane_cap` defaults to 20% of the round budget, charter-configurable 10–30%, guard-enforced, never reallocated between lane and mainline; exhaustion stops the lane only.
- Quarantine: artifacts live in `conjectures/bold/` with a `bold-lane: conjectural` header plus attempt ID, never cited as facts; unproved lemmas may be assumed only if declared, and outputs stay conditional. The only exit is the INV-4 four-tier ladder into the normal ledger plus a candidate-case-zone append.
  Load when: bold-lane rounds → references/duty-loop.md (section 9); the ring-fence → references/budget-stop-resume.md (section 10)

## Checkpoints

- CP1: Every claim exclusive and contract-complete; missing fields idle-exit with an event.
- CP2: Guard readiness verified before duty; no duty without guards; no self-built guards.
- CP3: Tier-A labels verifier-written only; output reconciled against evidence before write-back.
- CP4: Caps, 90% switch, stop signals, and circuit breaker honored; handoff summary queued with re-entry.
- CP5: Every adjudication audited; every dissent and conservative default preserved verbatim in log and queue.

## Common pitfalls

| Pitfall | Countermeasure |
|---|---|
| Inventing tasks on an empty board | Consume only; write `proposed` dispatch-request and idle-exit |
| Skipping `stop_conditions` or `forbidden_claims` | Three mandatory fields are the contract; missing means abandon plus event |
| Budget alarmed but not enforced | Guard-counted hard stops; prompt reads quota only |
| Trusting compressed context for no-go zones | Re-inject hard constraints every round |
| LLM as default strongest proposer | Exhaustive and specialized solvers first; LLM assists |
| Producer and evaluator sharing a source | Isolated decisive evaluator; self-review never gates |
| Self-labeling `machine_checked` | Default `conjectural`; Tier-A labels verifier-written only |
| Acting on a single verdict | Fail closed to the conservative default; preserve dissent |
| Retrying a failed pattern in place | Three same-cause failures switch pattern or fall back |
| Self-editing guards, timeouts, budgets | Read-only; self-rewrite is a hard stop, changes need human review |
| Wildcard recursive deletion | Explicit per-file whitelist first; deny by default |
| Sending external claims directly | Egress impossible; adjudicate release-readiness only, then queue |
| Raiding mainline budget for the bold lane | Ring-fenced cap; exhausted lane stops, mainline continues |
| Citing quarantine artifacts as facts | Quarantined until the four-tier ladder moves them out |
| Treating logs as replayable without verdicts | Conclusions and adjudications replay from guard-written logs |
