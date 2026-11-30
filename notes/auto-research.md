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

**Assumption protocol** (the only legal response to missing information):
1. Decide the most reasonable assumption (precedent first, then lowest-cost reading).
2. Record it immediately: `assumption: <what was assumed> / because: <reason> /
   would-change-if: <evidence that would overturn it>` in the trace step + round log.
3. Proceed. If the assumption later breaks, the trace shows exactly what to unwind.

The only halts are machine stops (budget cap, invariant breach, no-progress breaker):
they produce a handoff summary + scheduled re-entry, never a question. In every other
skill, any "ask when missing" fallback is replaced by this protocol during auto-research.

## 2. Auto-direction cycle (GAPS → CANDIDATES → DECIDE → EXECUTE → TRACE)

Each round runs exactly one cycle, one direction, inside one attempt-budget slice:

1. **GAPS.** Read open items from the trace archive (`proof_trace.py gaps --task T`):
   failed scopes, partial scopes, explicitly not-started scopes, and acceptance items
   with no success record. Gaps are data, not verdicts — each carries its lesson/reason.
2. **CANDIDATES.** Build the direction list (`auto_research.py candidates`): retries of
   failed scopes, attempts of skipped scopes, next acceptance items, next verification
   tiers, plus agent-proposed probes (bold-probe kind allowed, scored explicitly low
   unless precedent says otherwise). Every candidate carries kind, target,
   expected value, cost estimate, dependency check, and rationale.
3. **DECIDE.** The script disposes (`auto_research.py decide`): it drops unmet
   dependencies and over-budget items, ranks by value-then-cost, breaks ties by id,
   and writes the decision record with every elimination reason. The ranking is binding
   unless a dual-verdict adjudication overrides it — itself recorded, never silent.
   No viable candidate is a park-with-event signal (exit 3), never a question.
4. **EXECUTE.** Run one Explore → Select → Execute → Audit cycle on the chosen direction
   (independent-thinking.md §1), inside the round's budget slice. Evaluator-is-truth:
   programmatic checkers override prose self-review; self-review only triages.
5. **TRACE.** Close every opened trace with outcome + evidence (failures carry the
   one-line lesson); mark considered-but-skipped scopes explicitly; log the decision
   to the round log (`auto_research.py log-decision`). Then re-decide — never drift
   into a second direction on momentum.

Deterministic tiebreak order (no stalls, ever): higher expected value → lower cost →
lexicographically smaller id. A tie is not a reason to ask; it is a reason to take
the cheaper one and record why.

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
| math-autopilot step 7 | Full cycle: gaps → candidates → decide → execute → trace → log-decision |
| math-idea-forge step 9 | Trace discipline per Lakatos round/checker run; gaps feed next direction |
| math-verify-chain step 8 | Trace per tier run; coverage report before write-back |
| math-research-desk step 5 | End-of-session: attach coverage report; frontier deltas cite traced successes |
| scripts/proof_trace.py | Archive I/O: start / step / done / skip / report / gaps |
| scripts/auto_research.py | Decision mechanics: candidates / decide / log-decision |
