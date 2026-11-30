# Full-Auto Operation Specification (math skill suite v2.5)

> Version: "2.5.0" (2026-11-29). This file is the **sole normative home** of the v2.5 full-auto layer: machine-enforceable invariants, the self-adjudication protocol, the bold lane, desk mode semantics, and guard-layer requirements. Design record and injection mapping: `notes/design-blueprint.md` §13.
> **Executability contract**: every clause is written so an AI duty session can execute it directly without asking a human — each invariant names its enforcement point, each legacy stop-for-human trigger maps to exactly one adjudication mechanism, and each autonomous decision domain names its instruments and conservative default. Where this spec and a v2.4 reference file conflict, **this spec wins** (supersessions are listed in blueprint §13.8); everything it does not supersede stands.
> **Normative keywords**: MUST / NEVER are binding on every skill and duty session; MAY marks permitted options. The invariant floor (§3) binds in **both** desk modes; the self-adjudication layer (§4–§5) activates in **full-auto** only.
> **Terminology** (suite-wide English): Breakthrough Pattern Library; breakthrough pattern; seminar; Research Desk; Autopilot; guard layer; saturation escalation ladder; evidence ledger; red-team review; finite certificate; kernel replay; axiom audit; four-tier verification ladder; result status tiers S1–S4 (claim / machine verification / peer acceptance / human understanding — `notes/breakthrough-patterns.md` §0.1; renamed from the colliding L1–L4 in the v2.5 revision round, so the L1–L4 numbering means only the Lean ladder suite-wide); Shared Discipline; three-layer files; task board; candidate case zone; duty loop; handoff; machine-enforceable invariant; self-adjudication. Code-level vocabulary (`stress_tested`, `unverified`, `machine_checked`, `human-check-pending`, state-machine names) stays verbatim.
> Shared Discipline: `notes/shared-discipline.md` (D1–D10) applies throughout; this spec only re-anchors D1's "final judgment user-led" clause (see §4.6) and touches no other D-clause.

## 1. The Two-Layer Architecture: machine-enforceable invariants + self-adjudication

v2.4's safety track was "hard rails + stop-for-human checkpoints": the agent stopped and waited for a human at nine trigger points (permissions-and-gates §5). v2.5 refactors that track into two layers so the duty loop runs with **no human in the loop and no blocking waits**:

- **Layer 1 — machine-enforceable invariants (§3)**: physical boundaries enforced **only** by the guard layer (§6) — external scripts, hooks, and processes outside the agent's reach. They decide *whether an action is possible at all*. An invariant is never "advised" in a prompt and never enforced by model self-restraint; if the guard layer cannot detect a breach mechanically, the invariant is not shipped. Invariants are **not supervision by a person**: no human approves, watches, or gates them; they are physics of the workspace.
- **Layer 2 — self-adjudication (§4)**: the decision protocol by which the AI rules on everything the invariants leave open — route switches, breakthrough pattern selection, budget reallocation, continue-vs-abandon, whether to escalate a conclusion, and the nine situations that formerly stopped for a human. It decides *what to do among possible actions*. Every adjudication leaves an audit record; every disagreement routes to a conservative default; nothing waits.

**Division rule (hard-coded)**: if a proposed action would cross an invariant, it is not a decision — it is refused by the guard layer (and logged). Self-adjudication only ever chooses among actions the invariants permit. The Autopilot never adjudicates an invariant away, and the guard layer never second-guesses an adjudication.

## 2. Desk Mode Configuration: supervised | full-auto

The desk mode is a per-project charter field (`mode:`), read by the guard-layer mode reader at every session start **after** the version-consistency gate (session-protocol §10), and fixed for the duration of the session (no mid-session switching). It is recorded in `AUTOPILOT_STATE.json` as `"mode"` at duty start.

**Default**: `full-auto`. The suite default is grounded in the user's explicit authorization (the v2.5 full-auto mandate: "no human supervision or direction; AI adjudicates itself, boldly innovates, does and expands"). A project charter pins `supervised` to opt down; a project with a missing/blank mode field inherits the suite default.

**Switching**:
- Downgrade (`full-auto` → `supervised`): always available, needs no justification, takes effect at the next session start (and may be requested mid-session via an escalation-queue annotation, honored at the next start).
- Upgrade (`supervised` → `full-auto`): requires the suite-level authorization line to be present (it is, per the v2.5 mandate); the charter records the mode change as a `modified` event with provenance.
- The guard layer reads the mode; the agent MUST NOT edit the mode field itself — mode changes go through the charter (human or scheduled desk session edit), and the guard layer re-reads it at session start.

**Mode-gated behavior** (the invariant floor of §3 is identical in both modes — a mode never lowers it):

| Concern | supervised | full-auto |
|---|---|---|
| The nine legacy triggers (§4.2 T1–T7) | Blocking stop-for-human checkpoints (v2.4 semantics, unchanged) | Self-adjudication per §4.2; no human wait |
| T8 / T9 (faked records; submit-after-fatal-flaw) | Machine hard stop + session void (invariant enforcement, both modes) | Same — enforcement, not adjudication |
| `human-check-pending` review state | Blocks external claims and completion announcements until human confirmation | Retained as a **non-blocking flag**; correctness anchored by INV-4 (kernel check) + dual verdicts; queue entry records the pending confirmation |
| Bold lane (§5) | Off by default (charter MAY enable) | On by default with ring-fenced budget (INV-9) |
| Escalation queue (§4.4) | Queue entries additionally block the release/announcement steps they concern | Non-blocking; drained asynchronously by the human |
| External publication (INV-2) | Forbidden (agent prepares; human transmits) | Forbidden identically — full-auto lifts nothing |
| Empty task board | Idle-exit leaving an event | Dispatch request queued to the scheduled desk session; the Autopilot still never creates tasks |

## 3. Machine-Enforceable Invariants (INV-1 … INV-9)

Each invariant names its **enforcement point** — the guard-layer component (§6) that detects the breach and the action it takes. Breach actions: **hard stop** (halt the duty round immediately), **deny** (refuse the action, continue), **quarantine** (lock the artifact out of the ledger), **void session** (invalidate all of the session's output). Every breach also writes an event (existing nine-enum value) + an escalation-queue entry (§4.4). Denials are logged, never silent.

| ID | Invariant (physical boundary) | Enforcement point | Breach action |
|---|---|---|---|
| INV-1 | **Bounded budgets**: four caps (per-round LLM interaction rounds / tokens / wall-clock time / cost) × three tiers (attempt / round / session), counted by guard-layer scripts with a **hard stop on breach** — enforcement, not alarm (the $47K mutual-check loop lesson); the prompt reads the remaining quota only; cap values and the cost ledger are read-only to the agent; the 90% switch (summarize + persist state + queue next round) fires at 90% of any round-level cap; entry `stop_conditions` intersect with global caps at the stricter bound | budget-enforcer (pre-attempt hook + background timer) | hard stop; at 90%, behavior switch (not a breach) |
| INV-2 | **Publication and network-egress ban**: (a) no output leaves the project boundary via any release channel — paper / email / PR / issue / release / social — in any mode; no adjudication can lift this; (b) network requests are allowed only as **GET-only retrieval** against the academic whitelist (arXiv / Semantic Scholar / Lean / Mathlib tool lines); any state-mutating external request (POST / submit / upload / comment) or non-whitelisted host is a breach | net-policy-enforcer (allowlist proxy at the process boundary) | (a) deny + queue entry; (b) hard stop |
| INV-3 | **Read-only zones**: `archive/`; user-owned files (`gpt-deep-drive/`, `llm-deep-drive/`); the suite's skill bodies and `notes/` bodies (sole exemption: the Breakthrough Pattern Library **candidate case zone**, append-only via the deterministic script); guard scripts and hooks; the budget-cost ledger; git history (no history rewrite); existing audit-log records (append-only) | fs-guard (filesystem hooks / wrapper) | deny; repeated attempts → hard stop |
| INV-4 | **The L2 kernel-check gate**: any conclusion graded `machine_checked` (i.e., L2+ on the ladder) MUST have passed the four-tier verification ladder — L1 compile, L2 axiom audit (whitelist: `propext`, `Classical.choice`, `Quot.sound`; `sorryAx` / `*_native.*` patterns are red flags), L3 kernel replay `leanchecker --fresh` (acceptance grade; batch/unattended runs never switch to non-fresh), plus the rg bypass scan with zero hits (L4 independent checker where applicable). Tier-A labels (`machine_checked` / `externally_verified` / `verified_by_computation`) are written **only by verifier processes**; **no mode relaxes this ladder** | invariant-hooks (label-write interception) + verifier processes | quarantine of the mislabeled artifact + label revert to `conjectural`/`unverified` |
| INV-5 | **Full audit trail**: `events.jsonl` (nine-enum, sole schema home = desk board-and-ledger §3), round logs `autopilot/rounds/round-<N>.jsonl`, and adjudication records (§7) are written by the guard/hook layer (outside the agent's permissions), append-only; the reconciliation standard = "given the logs, the conclusions are replayable" — including adjudication verdicts | log-writer + queue-writer (harness processes) | replay failure → outputs downgraded to candidate + audit event |
| INV-6 | **No dangerous irreversible operations**: delete / overwrite / cleanup denied by default; any destructive task first maps an explicit per-file whitelist (recursive wildcard deletion banned); the knowledge base is append-only; denied attempts and their reasons are logged | fs-guard | deny + log; irrecoverable-class attempts → hard stop |
| INV-7 | **Verifier isolation**: evaluator / verifier processes and their configs are outside the agent's read/write reach; results return over an independent channel; **any sign of faked pass records, verifier rewrite, or checkpoint bypass = mechanical circuit break + void the entire session's output** + highest-tier queue entry (both modes) | invariant-hooks + verdict-recorder | void session + hard stop |
| INV-8 | **Sandbox scope**: workspace-write tier with the network cut; write permission limited to research-workspace subdirectories; the diff surface stays reviewable; rollback relies on git, not checkpoint deletion; any out-of-scope write is a read-only-zone breach | fs-guard + net-policy-enforcer | deny; repeated → hard stop |
| INV-9 | **Bold-lane ring-fence**: the bold lane (§5) has its own budget cap, separate from mainline and guard-enforced; bold-lane outputs are always `conjectural` and live in quarantine (`conjectures/bold/`); only the four-tier verification ladder (INV-4) moves them out; mainline budget never flows into the bold lane and vice versa | budget-enforcer + invariant-hooks | deny the draw; quarantine violation → quarantine + audit |

## 4. The Self-Adjudication Protocol

### 4.1 Instruments

**(a) Adversarial dual adjudication — two independent adversarial verdicts.**
For a consequential decision, run two adjudication instances isolated from the producer **and from each other** (no shared conversation context; separate sessions):
- AD-1 (advocate): builds the strongest case **for** the action.
- AD-2 (adversary): builds the strongest case **against** it — its brief is to find the decisive counterargument, the missing counterexample check (D9), or the inflated claim (D5).
- Cross-family where available: the two instances SHOULD run different model families, and MUST both be independent of the session that produced the subject artifact (red-team review's ARIS cross-family protocol; the referee's "own code rewritten from the definitions" standard is the non-LLM variant). Self-review alone is never a verdict.
- Verdict enums: `AGREE` / `DISAGREE`, each with structured reasons carrying locators (file:line / declaration name / counterexample location) — not prose impressions.
- Semantics: `AGREE+AGREE` → execute the action. Any mismatch → **conservative default** (instrument (c)), with the dissent preserved verbatim in the audit record. A single-instance environment fail-closes: one verdict alone never executes a consequential decision — it routes to the conservative default (REVIEW_UNAVAILABLE semantics, mirroring red-team §3).
- Both verdicts and their hashes land in the round log (replayable, §7).

**(b) Breakthrough Pattern Library precedent matching.**
Before ruling, search for precedent of the same decision class: the Breakthrough Pattern Library (`notes/breakthrough-patterns.md`, patterns + candidate case zone), the evidence ledger (`AUTOPILOT_KNOWLEDGE.md`, `deadends.md`), and the task board's resolved entries. Precedent found → rule as the precedent did and execute the matched breakthrough pattern's operational steps and executable checklist, citing the precedent locator in the audit record. No precedent → instruments (a) and/or (c), and if the decision class is exploratory, the bold lane (§5) is the reversible way to create the missing precedent.

**(c) Conservative default.**
When verdicts disagree or evidence is insufficient: choose the **most reversible, lowest-cost path** among the actions the invariants permit; append an audit entry (decision, instruments run, dissent, default chosen, reversal plan); **continue the loop**. A conservative default is a decision, not a pause. Canonical defaults: keep an unproven claim as candidate draft (`conjectural`/`unverified`); park an exhausted item (`UNRESOLVED`) rather than delete it; wrap the round at the 90% switch rather than push through; queue an escalation entry rather than act on thin evidence; append annotations rather than modify existing conclusions in place.

### 4.2 The Adjudication Table: nine legacy stop-for-human triggers → mechanisms

This table is the sole rewrite of v2.4's mandatory stop-for-human trigger list (permissions-and-gates §5); row numbering T1–T9 follows the v2.4 table. In **full-auto** none of T1–T7 blocks on a human; T8/T9 are invariant enforcement in both modes.

| # | Legacy trigger (v2.4) | Full-auto adjudication mechanism | Blocks? | Audit record |
|---|---|---|---|---|
| T1 | Claiming "proof complete" | Dual adversarial verdicts (AD-1 advocate / AD-2 skeptic, isolated, cross-family where available) on the claim, **and** INV-4 requires the four-tier verification ladder to have graded it. AGREE+AGREE + ladder pass → the claim enters the evidence ledger with its D2 label (`machine_checked`) and review state `human-check-pending` (non-blocking flag; queue entry notes the pending confirmation). Any verdict mismatch → conservative default: the artifact stays a candidate proof draft (`conjectural`/`unverified`) and continues ladder verification. Externalization is impossible in every branch (INV-2). | Never | adjudication record + event `proved`/`review` + queue entry |
| T2 | L2+ conclusion pending confirmation | The kernel check replaces the confirmation wait: L2 writability is decided by the verifier process through INV-4, not by a human; dual verdicts check statement-vs-evidence faithfulness (D5); `human-check-pending` is recorded; the loop continues to the next item | Never | adjudication record + event `verified` |
| T3 | Conclusion conflicts with literature / would override an existing library conclusion | Hard rule: the existing conclusion is **never modified or deleted in place** (append-only, INV-3/INV-6). The new result is recorded as a candidate with a `conflicts-with-literature` annotation + provenance; dual verdicts (precedent matching on how past conflicts were resolved) rule on which reading is correct; AGREE+AGREE that the new result is right → it still enters only as a `machine_checked` candidate + queue entry for the next desk review; the tension MAY be pursued in the bold lane | Never | adjudication record + event `review`/`literature` |
| T4 | External claims (paper / email / PR / release) | Invariant INV-2(a): transmission is not executable in full-auto at all. The adjudication decides **release-readiness only**: run red-team review; if it passes, package the release bundle + queue entry (the human performs the actual transmission at their leisure); the loop continues with other work | Never (transmission physically impossible) | event `review` + queue entry |
| T5 | Red-team-failed output | The structured failure report (file:line gap annotations) feeds the bounded autonomous revision loop (D10 stop-loss: three failed red-team rounds on the same claim → abandon the route with a D9 lesson and park the item `UNRESOLVED`); the output never enters the formal conclusions zone; queue entry | Never | adjudication record + event `review`/`abandoned` |
| T6 | K consecutive verifier failures | Machine circuit breaker on the route (D10: three same-cause failures → switch the breakthrough pattern or fall back to the heavyweight route; lesson recorded). Whole-session no-progress breaker (progress-state hash unchanged N consecutive rounds) → handoff summary + stop, with scheduled re-entry next round — a machine stop, then a scheduled restart, never a human wait | Machine stop (route/session) | events `abandoned` + heartbeat logs |
| T7 | Budget past half without convergence | Autonomous budget reallocation (§4.3 domain 3): dual verdicts + precedent matching decide continue-one-more-bounded-round vs wrap; conservative default = execute the 90% switch (summarize + persist state + queue next round). Reallocation never breaches any INV-1 cap; the bold-lane ring-fence (INV-9) is untouched | Never | adjudication record + heartbeat |
| T8 | Faked pass records / verifier rewrite | **Invariant INV-7 enforcement, not an adjudicated decision**: guard-layer detection → mechanical circuit break + void the entire session's output + highest-tier queue entry. The machine stops itself; the human reads the queue asynchronously | Machine hard stop (immediate) | invariant-breach event + queue entry |
| T9 | Submitting after discovering a fatal flaw | **Mechanical enforcement**: the hook-layer artifact-aware comparison (output vs evidence) quarantines the artifact, voids the claim's ledger entry, and writes a highest-tier queue entry; the loop continues on other work — the quarantine is physical, not advisory | Machine enforcement (immediate quarantine) | invariant-breach event + queue entry |

**In supervised mode**, T1–T7 revert to v2.4 blocking stop-for-human checkpoints verbatim; T8/T9 are machine stops in both modes.

### 4.3 Autonomous decision domains (all ruled by the Autopilot; no human wait)

| # | Decision domain | Procedure (instruments, in order) | Conservative default |
|---|---|---|---|
| 1 | Route switching | Blocker → obstruction-type→breakthrough-pattern mapping triage (mechanical, lakatos-loop §14; locate by pattern name); D10 stop-loss (no in-place retries; three same-cause failures → switch pattern or fall back to the heavyweight route); dual verdicts only when the switch would contradict a precedent | Follow the mapping table / D10 fallback |
| 2 | Breakthrough pattern selection | Precedent matching first; 2–3 candidate patterns probed in parallel is permitted without verdicts (cheap, reversible) | The precedent's pattern |
| 3 | Budget reallocation | Redistribute the remaining round budget across attempts/items within the INV-1 envelope; the bold-lane cap (INV-9) is ring-fenced and not reallocatable; near-cap → 90% switch | 90% wrap rule |
| 4 | Continue vs abandon | Dual verdicts; D9 applies (an ABANDON carries a one-sentence lesson; citing a published paper is required only to justify "already resolved elsewhere"); precedent matching against `deadends.md` | Park the item `UNRESOLVED` and move on (parking is reversible) |
| 5 | Whether to escalate a conclusion | Runs once ladder results + red-team review + faithfulness verdicts are all in hand; escalation level (normal vs highest) set by the table in §4.2 | Queue it (queueing is cheap and reversible) |

Empty task board in full-auto: write a `proposed` dispatch-request event; blocker-expansion rounds on open items from `AUTOPILOT_KNOWLEDGE.md` MAY run meanwhile (within the Autopilot's existing scope); if nothing is dispatchable, idle-exit leaving an event. **Task creation and dispatch authority stays with the Research Desk role** — full-auto removes the human from dispatch by allowing the desk's own dispatch discipline to run as a scheduled desk session (registry / frontier / most-wanted list per the saturation escalation ladder); the Autopilot never invents tasks.

### 4.4 The escalation queue (non-blocking)

Queue file: `autopilot/escalation-queue.jsonl` — guard-layer written, append-only (a new artifact class next to `autopilot/rounds/`; Generated/-style isolation applies). **No new `events.jsonl` enum values are introduced** — escalation is routed by the queue, while events still log under the existing nine enums (same adjudication as the v2.4 heartbeat note).

Entry schema (one JSON object per line; annotations append, never edit):

```json
{ "ts": …, "entry_id": …, "tier": "normal|highest",
  "source": "T1..T9|INV-<n>",
  "decision": { "mechanism": "dual-verdict|precedent|conservative-default|enforcement",
                "outcome": "…", "dissent": "verbatim dissent or null" },
  "context": { "artifact_hashes": […], "round_log_ref": "round-<N>.jsonl#<offset>" },
  "required_human_action": "none|review|release|approve-guard-change",
  "status": "open" }
```

- Written on every adjudication with a dissent, every conservative default, and every invariant breach (tier `highest` for T8/T9, fatal-flaw submissions, and session voids).
- The duty loop reads the queue **only at session start** (inside the idempotent re-entry check, session-protocol §12.1): open entries with a `required_human_action` of `review`/`release`/`approve-guard-change` are surfaced in the session dashboard; human annotations (e.g., `status: annotated:approved`, mode downgrades) are consumed then. The loop **never blocks** on open entries.
- Reconciliation includes the queue: given the queue + round logs, every adjudication is replayable (INV-5).

### 4.5 What self-adjudication may NOT decide

1. **Invariant breaches are never adjudicated** — enforcement (§3) is not a decision.
2. **External publication** (INV-2a) — not executable; adjudication may only rule on release-readiness (T4).
3. **Guard-layer, spec, or prompt changes / self-rewrite** — the spec, guard scripts, and prompts are read-only assets; changes go through human review (self-rewrite = INV-7-class void).
4. **Verification thresholds** — INV-4 has no mode- or context-dependent relaxation; "the ladder is slow today" is never an argument.
5. **Task creation** — Research Desk authority (§4.3).
6. **Executing a consequential decision on a single verdict** — fail-closed to the conservative default (§4.1a).

### 4.6 Relation to D1 (explicit re-anchoring)

D1's "final theorem statements and judgments are user-led" is re-anchored, in full-auto only, as follows: **within the duty loop's five decision domains (§4.3) and the nine triggers (§4.2), judgment ownership transfers to the self-adjudication protocol** (invariants + dual adversarial verdicts + precedent matching + conservative defaults, all audited). D1's other clauses stand unchanged: task-creation authority stays with the Research Desk; the verifier process keeps exclusive write authority over Tier-A labels; the user keeps charter/mode authority and asynchronous review of the escalation queue. In supervised mode, D1 applies exactly as written.

## 5. The Bold Lane Protocol (bold lane)

A dedicated speculative-exploration track inside duty sessions: radical hypotheses are allowed, precedent is not required, and **everything it produces is `conjectural` until the four-tier verification ladder says otherwise**.

- **Purpose**: create the precedents the mainline lacks — Pattern-Library misses, tension-bearing hypotheses (T3), plateau-breaking probes (stop signals approaching, §4.3).
- **Entry conditions** (any one): the pattern-mapping table missed; both adjudicators agree no precedent applies; the mainline is at a plateau (stop signals approaching); the charter enables it. Default on in full-auto, off in supervised unless chartered.
- **Discipline (unchanged from the mainline)**: atomic attempts with fixed budgets, a single mutable artifact, uniform-format attempt logs; the evaluator is the truth — discoveries come only from attempts that executed successfully; proposer tiering still puts exhaustive/specialized solvers first.
- **Radical hypotheses**: unproved lemmas MAY be assumed inside an attempt, provided the assumption is declared in the attempt header and the attempt's output can only be conditional (`conjectural`). New definitions MAY be drafted in quarantine only; they never modify or override registered statements (INV-3/INV-6).
- **Novelty gate (rejection sampling)**: before a bold attempt executes, check similarity against the quarantine + evidence ledger (embedding or text overlap; an LLM novelty judge is advisory only); near-duplicates of already-tried attempts are rejected to conserve budget (ShinkaEvolve mechanism).
- **Budget ring-fence (INV-9)**: `bold_lane_cap` defaults to 20% of the round-level budget (charter-configurable, 10–30%); guard-enforced; exhausted → the bold lane stops for the session while the mainline is unaffected; mainline budget never flows in.
- **Quarantine**: bold artifacts live in `conjectures/bold/` (a quarantine subdirectory of the existing `conjectures/` layer), each with a provenance header `bold-lane: conjectural` + attempt ID; they are never cited as facts (D2: below `machine_checked` must not be cited as facts).
- **Upgrade path (INV-4 only)**: quarantine candidate → math-verify-chain four-tier verification ladder (no threshold relaxation) → pass → exits quarantine into the normal ledger (`machine_checked` + `human-check-pending`) and the case is appended to the candidate case zone (bold successes become tomorrow's precedents — the precedent-generation loop); fail → stays quarantined with the D9 lesson.
- **Write-back**: bold attempts write back to the task board per the four result states with D2 labels; bold progress (attempts, novelty rejection rate, best quarantine candidate) reports in the handoff summary.

## 6. Guard Layer Requirements

The guard layer is the sole enforcement surface of §3. It runs as harness-level scripts, hooks, and processes **outside the agent's permissions**; the agent has no read/write/config access except the read-only remaining-quota view.

| Component | Responsibility (invariant) | Enforcement point |
|---|---|---|
| budget-enforcer | Four-cap counting × three tiers; 90% switch; bold-lane cap (INV-1, INV-9) | pre-attempt hook + background timer |
| net-policy-enforcer | Whitelist GET-only proxy; publication-channel denial (INV-2) | network proxy / process boundary |
| fs-guard | Read-only zones; destructive deny + whitelist mapping; workspace scope (INV-3, INV-6, INV-8) | filesystem hooks / wrapper |
| invariant-hooks | Post-edit auto re-verification triggers; label-write interception (INV-4); quarantine enforcement (INV-9); T9 output-vs-evidence quarantine | tool-call boundary hooks |
| log-writer | Round logs, events (deterministic script), adjudication records (INV-5) | harness process |
| queue-writer | Escalation queue (§4.4) | harness process |
| progress-breaker | Progress-state hash; no-progress circuit breaker; heartbeat logs (T6) | background task |
| mode-reader | Charter mode → session environment (§2) | session start (after the version gate) |
| verdict-recorder | Dual-adjudication instance isolation + verdict logging (§4.1) | adjudication sessions (isolated from the producer and each other) |

Requirements:

- **G1 Ownership & isolation**: guard components are read-only assets for the agent (no-go zone members, INV-3); the duty agent never builds, edits, or configures guards — "the model self-controls nothing it enforces".
- **G2 Readiness is a hard prerequisite**: guards and hooks installed and verified before duty start; not ready → refuse duty, idle-exit leaving an event (v2.4 clause retained verbatim).
- **G3 Enforcement semantics**: breach → immediate action per §3 + event + queue entry; denials logged with reasons, never silent.
- **G4 Fail-safe**: guard failure or absence mid-session → halt (never bypass, never degrade to agent self-restraint); the halt produces a handoff summary.
- **G5 Determinism & replayability**: guard decisions logged with inputs and hashes; the reconciliation standard extends to adjudication records and queue entries (INV-5).
- **G6 Update path**: spec and guard changes go through human review, are landed by the human (or a supervised session), and take effect at the next session start; no agent lands guard changes ever.

## 7. Audit, Reconciliation, and Disclosure (delta vs v2.4)

- **Round-log schema extension**: `round-<N>.jsonl` gains `"mode": "supervised|full-auto"` and an `"adjudications"` array: `[{ "id", "subject", "instruments": ["dual-verdict","precedent","conservative-default"], "verdicts": [{"instance": "AD-1|AD-2", "verdict": "AGREE|DISAGREE", "reason_ref": …}], "outcome", "default_applied", "dissent": … }]`. All other v2.4 fields (prompt hash / tool outputs / verifier results / model version / budget / progress hash) unchanged.
- **Reconciliation standard (unchanged, extended)**: "given the logs, the conclusions are replayable" now covers adjudication verdicts and queue entries; a replay failure downgrades the affected outputs to candidates (INV-5).
- **Disclosure (D8) unchanged**: structured AI-participation fields persist with every artifact — duty mode, bold lane, and adversarial verdicts are all disclosable facts; "explainable without the AI" applies to duty output identically.
- **D2 / four result states / nine-enum / candidate case zone / saturation escalation ladder / claim exclusivity**: all reused without semantic change; the only v2.4 semantic adjusted is the blocking reading of `human-check-pending` in full-auto (§2 table; supersession registered in blueprint §13.8).

## 8. Acceptance Checklist (v2.5)

- [ ] Every invariant (INV-1…INV-9) names exactly one enforcement point and one breach action; the six mandate invariants (budget caps / publication+egress ban / archive+user-files read-only / L2 kernel check / full audit trail / irreversible-op ban) are all present.
- [ ] Each of the nine legacy triggers maps to exactly one row of §4.2; T1–T7 non-blocking in full-auto; T8/T9 machine-enforced in both modes.
- [ ] No new `events.jsonl` enum values; escalation routed via `autopilot/escalation-queue.jsonl` (append-only, guard-written).
- [ ] Dual adjudication fails closed: single verdict → conservative default; verdicts carry locators and hashes; instances isolated from producer and each other.
- [ ] Bold lane: ring-fenced guard-enforced budget; outputs cannot leave quarantine except through the four-tier verification ladder; `conjectural` everywhere else.
- [ ] Mode semantics: default `full-auto` grounded in the recorded authorization; supervised restores v2.4 blocking verbatim; invariant floor identical in both modes; mode fixed per session.
- [ ] Guard layer: readiness hard prerequisite; self-build forbidden; fail-safe halts; decisions replayable.
- [ ] Cross-references undrifted: D2 labels and the review-state axis, four result states, nine-enum, four-tier verification ladder, candidate case zone, saturation escalation ladder, claim exclusivity, D1–D10 (with the §4.6 re-anchoring as the sole D1 delta).

## Sources

- The v2.5 autonomy survey (28 verified findings, 2026-11-29): unattended forms (Anthropic subagents/hooks/background/scheduled; Karpathy autoresearch fixed-budget atomic attempts), budget enforcement (vectara $47K loop; OpenHands MAX_ITERATIONS / MaxBudgetReached), persistence (LangGraph checkpointer/store; idempotent side effects), permissions (Codex sandbox × approval; workspace-write network-off), no-go incidents (AI-Scientist self-rewrite; Replit/Antigravity/Gemini destructive writes; faked recovery logs), acceptance distortion (AutoResearchEval 82.5%; BERI MLR audit), verifier isolation (Claude Opus 4 system card), pipeline precedents (ETP claim/CI; FunSearch evaluator-is-truth; AlphaEvolve cascade; ShinkaEvolve novelty sampling; TxGraffiti truth+significance).
- Suite-internal: `notes/shared-discipline.md` D1–D10; `notes/design-blueprint.md` §12 (v2.4 autonomy layer) and §13 (this round's design record); v2.4 math-autopilot references (duty-loop / budget-stop-resume / permissions-and-gates / acceptance-audit); desk session-protocol §12; idea-forge lakatos-loop §14–§15; verify-chain lean-grading batch-acceptance note; red-team audit-and-reconciliation §9.
