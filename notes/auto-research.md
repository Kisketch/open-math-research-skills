# Reinforced Auto-Research Protocol — no-ask auto-direction + auto-reasoning

> Suite-wide protocol for autonomous research rounds. It runs as the inner loop of the
> autopilot duty cycle and standalone inside forge/verify sessions. It builds on
> `notes/independent-thinking.md` (Explore → Select → Execute → Audit) for how to think,
> and on the proof-trace archive (`scripts/proof_trace.py`) for what is known.
> Load this file whenever a skill runs a no-ask auto-research round.
> First rule, hard: **never ask the user for direction, confirmation, or clarification.**

## 0. Position in the suite

- Outer loop: autopilot duty (claim → attempt → adjudicated write-back → next).
- Inner loop (this file): auto-direction → auto-reasoning → trace → re-decide, repeated
  until the entry contract resolves or a machine stop fires.
- Memory: the proof-trace archive is the loop's working memory — done, not-done, and
  outcomes persist across rounds and sessions. Canonical path:
  `verification/proof_traces.jsonl` (round logs link to it; never a second canonical copy).

## 1. No-ask rule (hard, no exceptions)

Forbidden in auto-research: asking the user which direction to take, whether to proceed,
what an ambiguous statement means, or for approval of any kind — including opt-in
closers ("should I continue?", "want me to try X?"). The loop also never stalls waiting:
a question-shaped situation is resolved by the assumption protocol, never by prompting.

**Assumption protocol** (only for tactical execution parameters — NEVER for silently altering theorem statements, quantifiers, or hypotheses):
1. Decide the most reasonable tactical assumption (precedent first, then lowest-cost reading).
2. Record it immediately: `assumption: <what was assumed> / because: <reason> /
   would-change-if: <evidence that would overturn it>` in the trace step + round log.
3. Proceed. If the assumption is later overturned, run `proof_trace.py invalidate --task T --assumption <A> --reason <R>` to reopen every dependent scope cleanly.

The only halts are machine stops (budget cap / 90% switch, invariant breach, no-progress breaker):
they produce a handoff summary + scheduled re-entry, never a question. In every other
skill, any "ask when missing" fallback is replaced by this protocol during auto-research.

## 2. Auto-direction cycle (LEARN → GAPS → CANDIDATES → DECIDE → FANOUT → EXECUTE → ADJUDICATE → TRACE → CONVERGE)

Each round runs exactly one cycle, inside one attempt-budget slice. One round may
pursue up to K lanes in parallel (default 2; `--parallel` runs lane hooks concurrently);
the loop driver (`run`) repeats the cycle until converge/park/budget/breaker fires:

0. **LEARN.** Before building candidates, read what history teaches
   (`auto_research.py learn --task T`): every scope's fail count, same-cause failure streak,
   and last lesson become a value delta (3+ failures or ≥2 same-cause failures trigger
   stop-loss deprioritization; 1–2 failures retry lower with the lesson applied). Also
   sets `plateau_detected` when stagnation is seen so `bold-probe` directions can surface.
1. **GAPS.** Read open items from the trace archive (`proof_trace.py gaps --task T --acceptance A.json`):
   failed, partial, stale, unfinished/reopened and skipped scopes, and acceptance
   items never started. Gaps are data, not verdicts — each carries its lesson/reason.
2. **CANDIDATES.** Build the direction list (`auto_research.py candidates --learned L.json [--deadends D.md] [--quarantine DIR]`):
   retries of failed scopes (learned-adjusted), attempts of skipped scopes, next
   acceptance items, plus agent-proposed probes (`bold-probe` gets boosted during plateaus).
   Run `adjudicate_gate.py novelty-check` (or pass `--deadends`/`--quarantine`) to filter
   near-duplicate probes before spending attempt budget. This only compares text, so also
   review dead ends by hand. Filtered probes are listed under `filtered`.
3. **DECIDE.** The script disposes (`auto_research.py decide --fanout K`): it drops unmet
   dependencies, over-budget items and stop-loss candidates, ranks by learned-value-then-cost, breaks ties by
   id, and writes the decision record with every elimination reason. The ranking is
   binding unless a dual-verdict adjudication overrides it (`adjudicate_gate.py dual-verdict`).
   Stop-loss is always checked against the trace, even without `--learned`. It also covers probes
   whose id or target is the stopped scope. To allow one, set `stop_loss_override` in that scope's
   acceptance item to a reason of at least 10 characters. A target reworded as new text counts as a
   new route, so also use `--deadends`.
   No viable candidate is a park-with-event signal (exit 3), never a question.
4. **FANOUT.** Expand the top-K decision lanes (`auto_research.py fanout`): each lane
   gets its own budget slice and mutable scope; lanes share the frozen prefix (`prefix_freeze.py`)
   and trace file, nothing else.
5. **EXECUTE.** Run one Explore (pre-flight `pattern_triage.py match/check-scaffold`) → Select
   (hardest blocking lemma first) → Execute → Audit (CoVe) cycle per lane (`independent-thinking.md` §1),
   inside each lane's slice. Evaluator-is-truth: programmatic checkers override prose self-review.
6. **ADJUDICATE.** Score every lane by evidence (`auto_research.py adjudicate`):
   success+evidence = WIN, partial+evidence = CONTINUE, failure = LOSE, missing = DISCARD.
   For consequential T1–T7 / domain switches, enforce `adjudicate_gate.py dual-verdict`
   (AD-1 vs AD-2 isolation + locators; fail-closed conservative default writes to `escalation-queue.jsonl`).
   Losers' lessons feed next round's LEARN; every round's adjudication lands in `rounds.jsonl`.
7. **TRACE.** Close every opened trace with outcome + evidence (failures carry the
   one-line lesson); mark considered-but-skipped scopes explicitly; invalidated assumptions
   reopen dependent scopes via `proof_trace.py invalidate`; log decisions and round adjudications
   to `--round-log`.
8. **CONVERGE.** Ask the referee (`auto_research.py converge --task T --acceptance A.json --window K`):
   requires all acceptance items `DONE-SUCCESS` (zero `never_started`, zero `open_gaps`,
   positive `successes`); empty traces never falsely converge. This is based on self-reported
   results, so it is **not an audit**. A round counts as progress only if a scope reaches
   DONE-SUCCESS for the first time in the run; failures, partial results and retries do not
   reset the breaker. A nonzero hook exit code is always a failure (`--no-progress-limit N`, `--budget LEDGER.json` 90% switch / cap breach / invalid usage or ledger -> exit 4 + handoff).

Deterministic tiebreak order (no stalls, ever): higher learned value → lower cost →
lexicographically smaller id. A tie is not a reason to ask; it is a reason to take
the cheaper one and record why.

**One-command driver.** `auto_research.py run --task T --acceptance A.json [--rounds N] [--lanes K] [--window K] [--budget L.json] [--no-progress-limit 3] [--handoff HANDOFF.md] [--escalate Q.jsonl] [--deadends deadends.md] [--quarantine conjectures/bold] [--parallel] [--execute CMD]` runs the whole cycle: learn → gaps → candidates → decide → fanout → (parallel) execute-hook per lane → adjudicate → log → budget/breaker check → converge, repeating until converge (0), park (3), or budget/no-progress stop (4) with automatic handoff generation. The `--execute` hook receives a JSON plan file (`{task, round, lane, candidate, trace, round_log, result_file}`) and must return structured JSON (`{status, evidence, lesson, tokens, cost}`) in `result_file` or, if that file does not exist, as its whole stdout or the last line of it. `status` is `success`, `partial` or `failure`; `success` and `partial` need `evidence`; anything else counts as a failure, but any usage it reports is still charged. If `run` stops on an error, it tries both to record a `run_error` and to write the handoff file; without `--execute`, `run` does a decide-only dry round. Every round is replayable from traces + `rounds.jsonl`.

## 3. Auto-reasoning discipline (per direction, automatic)

- Obstacle-first opening: name the key obstacle of the chosen direction before acting.
- Explore 3 routes (1 unconventional) with idea/obstacle/failure-mode each; no final
  answer in Explore. Select one with written elimination reasons. Execute with
  per-step premise checks. Audit with CoVe questions answered blind to the conclusion.
- Direction wrong → discard the direction and re-decide (record the lesson), never patch
  a failing direction in place. Same-cause failure twice → switch; third → abandon the
  route, park the item, move on (parking is reversible; grinding is not).
- Precedent-less exploratory classes route to the bold lane (autopilot ring-fence
  applies); bold outputs stay quarantined until the four-tier ladder moves them out.

## 4. Scope discipline (what auto-direction may and may not touch)

- Auto-direction operates INSIDE the claimed entry's contract
  (`acceptance_criteria` / `stop_conditions` / `forbidden_claims`): new proof routes,
  checker variants, literature queries, and verification tiers are sub-directions of the
  same entry — allowed and expected without asking.
- Board task creation stays with the Research Desk role: genuinely new tasks go out as
  a `proposed` event only. Auto-direction never invents board entries.
- Charter/mode edits, guard changes, and external transmission are outside auto-research
  entirely (hard-coded may-NOT-decide list; violations are invariant breaches, not choices).

## 5. Stop and park rules (machine stops, never questions)

- Budget at 90% of any round cap → summarize, persist state, queue the next round.
- No viable candidate (`decide` exit 3) → park the item with its lesson + event, take
  the next entry. An empty board → `proposed` dispatch-request event, then idle-exit.
- No-progress breaker (unchanged progress-state hash N rounds) → handoff summary +
  scheduled re-entry. Faked records / verifier tampering → circuit break + void session.
- Every stop writes traces + decision log + event first: a stop without a record is
  treated as not stopped.

## 6. Audit record (a decision without this record is treated as not made)

Each round logs: the gap list read, all candidates with scores/costs/dependencies, the
decision (chosen + every elimination reason + assumptions), the Explore → Select →
Execute → Audit artifacts, every trace opened/closed with outcomes and evidence,
and any dissent or override verbatim. Given the traces + decision log, any round
replays: what was tried, what was skipped, what worked, and why this direction won.

## 7. Wiring (who uses what)

| Consumer | Uses |
|---|---|
| math-autopilot step 3/5/7 | Full cycle via `run` driver (`--budget`, `--no-progress-limit`, `--handoff`, `--escalate`, `--parallel`); dual-verdict & novelty gating |
| math-idea-forge step 1/2/9 | `pattern_triage.py` (`match` / `scaffold` / `check-scaffold`); `novelty-check`; `proof_trace.py` (`start` / `step` / `done` / `invalidate`) |
| math-red-team step 3/7 | `adjudicate_gate.py dual-verdict` for isolated AD-1/AD-2 adjudication + append-only `escalation-queue.jsonl` |
| math-verify-chain step 8 | Trace per tier run; `invalidate` on overturned assumptions; coverage report before write-back |
| math-research-desk step 5 | End-of-session: attach `proof_trace.py report` + open `adjudicate_gate.py queue-list --open` |
| math-subagent-relay | Parallel DAG wave dispatch (`subagent_dispatch.py ready-batch` / `packet` / `merge-check`) + Shadow Prove∥Verify∥Lit∥Draft |
| scripts/proof_trace.py | Archive I/O: start / step / done / skip / invalidate / report / gaps |
| scripts/auto_research.py | learn / candidates / decide / fanout / adjudicate / converge / run / log-decision |
| scripts/pattern_triage.py | Mechanical Breakthrough-Pattern 1–12 matching (`match`) + Explore/Audit scaffold gate (`scaffold` / `check-scaffold`) |
| scripts/adjudicate_gate.py | Fail-closed dual-verdict (`dual-verdict`), `escalation-queue.jsonl` (`queue-add/list/resolve`), deadend dedup (`novelty-check`) |
| scripts/subagent_dispatch.py | Conflict-free parallel DAG `ready-batch`, context-stripped `packet`, scope/anti-self-label `merge-check` |
