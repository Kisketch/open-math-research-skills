# session-protocol.md — Session protocol, project charter templates, and governance rules

> Load when: at session start or end; also when writing the project charter, doing periodic reviews, delegated merges, or version-consistency checks.

## 1. Apprenticeship tier declaration template (AMS apprenticeship-chain tiers)

```text
Tier (pick one of three; declare at project initiation; may change at periodic reviews):
- Strong apprenticeship: skill presets the problem — pick from the intake registry, user follows along
- Colleague-style: joint problem-setting — user and skill each propose candidates and score them together to fix the problem
- Hands-off: user sets the problem; skill does quality control only (statement review / counterexample pre-check / citation check; does not set problems on the user's behalf)
```

## 2. Two-bucket declaration template (D1)

```text
Bucket A taken-over scope (skill does it): LaTeX, code, literature prescreening, computation runs, formalization checks, polishing, event log maintenance...
Bucket B retained skills (kept by the user; skill only cross-checks, never does it for them): final review of theorem statements, proof-route decisions, training work the user explicitly reserves...
```

## 3. Thematic year three-phase rhythm → project schedule (IAS/SLMath)

| Thematic year phase | Project segment | Corresponding skill |
|---|---|---|
| Introductory Workshop + Learning Seminar (collective catch-up) | opening | math-intake (problem intake) + math-seminar (catch-up list) |
| Mid-year free research | attack | math-idea-forge loop + this skill's dispatch (task board / door picking) |
| Culminating Workshop (wrap-up summary) | culmination | math-paper-craft + math-red-team |

- The proportions of the three phases are fixed by the user and the scheduling role at initiation and written into START_HERE.md.
- Members' Colloquium (members reporting to each other) maps to the end reporting format: report progress to each other using frontier numeric changes.

## 4. start checklist (full text)

1. **Version-consistency check (before everything)**: the project's protocol version vs. the version recorded in the registry; on mismatch stop, and continue only after syncing (see §10).
2. Read START_HERE.md + the tail of events.jsonl (most recent N entries; N defaults to 20).
3. Produce the dashboard (format in §5).
4. **Pick doors**: at most 3 doors per round; literature sweeps (math-seminar) and computation (math-idea-forge) run in parallel — never bet a session round on a single door.

### 4.1 Four environment self-checks (v2.3 increment; run after start step 1's version-consistency check, results recorded into the dashboard)

> Source: v2.3 tool-operations survey environment self-check items (2026-11-29 local verification: `lean --version` → Lean 4.36.0; `which leanchecker` → ~/.elan/bin/leanchecker exists (merged into the toolchain since v4.28.0); `which sage` → not installed; `py -I` import of sympy 1.14.0 / flint / mpmath 1.3.0 passed). On a missing item, reroute — do not block the session; write missing items into the dashboard's "blockers" line.

1. `lean --version` — confirm the toolchain version matches the project's `lean-toolchain`.
2. `which leanchecker` — L3 kernel replay availability (if missing, final verification can only reach L2; acceptance grading downgrades per math-verify-chain references/lean-grading.md and is labeled truthfully).
3. `py -I -c "import sympy, flint"` — computation lane availability (print the sympy/mpmath/flint versions along the way).
4. `which sage` — **if not installed, reroute explicitly**: Sage-style algdep()/oeis() workflows switch to the already-verified SymPy + mpmath + python-flint route (recipe: math-idea-forge references/search-lane-checker.md §8.1); do not install Sage ad hoc.

## 5. Dashboard format (produced at start)

```text
## Dashboard @ <date> (session #N)
- Project phase: opening | mid-phase | culmination (protocol version vX, consistent with registry: yes/no)
- frontier: resolved <n>/<total> (last time <n'>, Δ = <±d>)
- Doors this round: [door1] [door2] [door3] (≤3 doors; tag literature/computation type)
- Task board: unclaimed <a> / in progress <b> / awaiting review <c>
- Blockers: <blocker or none> (D10: a blocker that failed ≥2 times for the same reason must be listed)
```

## 6. middle checklist (full text)

1. The attack loop runs on math-idea-forge's main loop; the scheduling role only triages and records, never poaching the attack role.
2. **Log immediately**: after each completed step, write an event (within the nine enums, see board-and-ledger.md §3); archive reports verbatim with a provenance header (tool / input summary / date / verification status, D3) — never back-fill from memory afterwards.
3. A single door exceeds budget (D10 / entry stop_conditions) → log it → switch doors or escalate via the saturation escalation ladder (wiki-layers.md §6).
4. Two-loop rhythm (Orchestra): the attack loop (this section) alternates with the memory loop (end reads/writes the five-piece set / summary); the memory loop must never be skipped.

## 7. end checklist (full text)

1. Update the SOTA table (previous history preserved, wiki-layers.md §3) and FRONTIER.md — **report frontier changes with numbers** (resolved fraction + Δ); qualitative narratives never enter numeric fields.
2. Run consistency checks: three-way reconciliation of three-layer files ↔ task board ↔ events.jsonl (event types legal, claim mutual exclusion re-verified, frontier contradiction detection).
3. Update the five-piece handoff set (START_HERE / RESULT / PROBLEM / FACTS.ref / FRONTIER).
4. Confirm the session log can be exported (D8 disclosure feedstock).

## 8. Periodic review points (governance)

- **Conversion rule**: the mentor chain's discipline "re-review the mentoring plan every 8–12 months" converts, via the project's total session budget, to every N sessions (e.g., 40 sessions total → every 4–6).
- Review content: re-examine the apprenticeship tier and the two buckets (user skill growth → Bucket A shrinks); re-examine the three-phase schedule and the task board backlog.
- Write review conclusions into START_HERE.md and record a `modified` event.

## 9. Delegated-merge fast track (Mathlib delegated mode)

- Applies to: small, high-trust changes (pure re-formatting / notation unification / doc completion) — exempt from full-pipeline review (Mathlib ready-to-merge / delegated two-path mode).
- **Trace fields required**: change content, reason, approver, date (a `modified` or `review` event + "delegated" noted inside the task entry).
- Does not apply to: changes touching mathematical content (statements / proofs) always go through the full pipeline (math-verify-chain / math-red-team).

## 10. Version-consistency gate (jhzgjhzg mode)

- Before resuming, compare: the project's protocol version vs. the version recorded in the registry; **on mismatch stop**, and continue only after syncing.
- Milestone snapshots are immutable (bench-v{N} mode): corrections go into new versions; old snapshots are never edited.

## 11. Source mapping

| Source | Points absorbed |
|---|---|
| labyrinth-exploration | start/middle/end session protocol, ≤3 doors per round, numeric frontier |
| IAS/SLMath (org survey) | Thematic year three-phase rhythm, Learning Seminar catch-up, Members' Colloquium mutual reporting |
| AMS apprenticeship chain (org survey) | Tier declaration, session conversion of "re-review the plan every 8–12 months" |
| Mathlib (org survey) | delegated two-path mode, layered review authority |
| jhzgjhzg math_research | Version-consistency gate, five-piece handoff set |
| VeryMath AI4Math | stop_conditions (connects to D10) |
| Orchestra AI-research-SKILLs | findings.md cross-session memory, two-loop rhythm |
| equational_theories | maintainer=PI, task-creation authority restricted |
| notes/shared-discipline.md | D1 (tiers/two buckets), D3 (provenance), D4 (gate/snapshot/five-piece set), D8 (log export), D10 (budget stop-loss) |

## 12. Autonomous-mode interface of the handoff and resumption protocol (v2.4 increment: interfacing with math-autopilot)

> Source: v2.4 autonomy-layer survey (design basis notes/design-blueprint.md §12.1–§12.2; LangGraph two-layer persistence and idempotent side-effect dedup, the AI Scientist incident of editing its own code on timeout → hard constraint of re-injection every round, Karpathy autoresearch atomic attempts, the vectara mutual-check loop incident: "budgets must be enforced, not merely warned"). Duty persistence paths are new artifact classes outside the D4 skeleton tree (the D4 directory tree is untouched; owner = math-autopilot during duty, desk after handoff). This section only registers unattended variants; the existing checklists in §4–§7 and §10 receive zero rewrites.

Autonomous duty sessions **reuse the start / middle / end skeleton**; the three interface points follow.

### 12.1 start interface: two-layer state idempotent re-entry check + re-injection of forbidden zones / budget caps

The existing start skeleton steps run as usual (version-consistency gate §10 before everything, four environment self-checks §4.1); three steps are then added (duty sessions only):

1. **Two-layer state idempotent re-entry check**: read `AUTOPILOT_STATE.json` (thread-level current attempt state) + `AUTOPILOT_KNOWLEDGE.md` (store-level research knowledge base, append-only section) — compare which attempts have already been credited; side effects such as writing the event log or git commits are deduplicated via an append-only record carrying attempt IDs, and must never be executed twice.
2. **Re-injection of forbidden zones / budget caps**: the forbidden-zone list and the four-dimensional budget caps are re-injected every round, **never entrusted to early context or compressed summaries** (context compression silently drops safety constraints).
3. **Guard-layer readiness as a hard prerequisite (v2.4 revision note)**: guard-layer scripts and hooks have been installed and verified by a human (autopilot permissions-and-gates §1) — if not ready, refuse to enter duty and exit idly leaving an event; the duty agent never builds guards itself.

### 12.2 middle interface: door count and budgets enforced by entry stop_conditions + guard-layer four-dimensional caps

- Human sessions keep the "at most 3 doors per round" rhythm (§4 step 4); **unattended stretches do not follow the human "≤3 doors per round" rhythm but consume the entry queue continuously** (claim → attempt → write back → claim the next item).
- Door count and budgets are not agent-controlled: entry `stop_conditions` (required field, board-and-ledger.md §1) + the guard layer's four-dimensional caps (per-round LLM interaction rounds / tokens / wall-clock time / cost) are counted by guard-layer scripts and hard-stopped on breach; **the agent prompt only reads the remaining quota**. Sticking-point expansion still escalates via the saturation escalation ladder (wiki-layers.md §6) and is never relaxed because the session is unattended.

### 12.3 end interface: duty handoff summary + four result states written back to the task board

- On stop or circuit-break, produce a **duty handoff summary** (directions tried / sticking points / next-step suggestions), run in parallel with the §7 end checklist (numeric SOTA/frontier updates, three-way reconciliation, the five-piece set all proceed as usual — never skipped because this is a duty session).
- Write results back to the task board by the **four result states** (D2: PROVED / DISPROVED / PARTIALLY_RESOLVED / UNRESOLVED); events go to `events.jsonl` (nine enums, sole schema home = board-and-ledger.md §3); each duty round's round log lands in `autopilot/rounds/round-<N>.jsonl`.

### 12.4 Division of labor hard-wired (invariant)

- **desk charter dispatch**: task-creation authority is restricted to the scheduling role (board-and-ledger.md §2); **math-autopilot executes unattended and self-expands, with no task-creation authority** — it only consumes existing entries, claiming goes through mutual-exclusion validation (board-and-ledger.md §2), and with no entries it exits idly leaving an event, never inventing tasks.
- **Acceptance grading still belongs to math-verify-chain**: L1–L4 and conclusion labels are written by the verifier process; the duty agent has no right to self-attach them, and automatic outputs default to conjectural/unverified; L2+ conclusions record review status as human-check-pending, and must not be claimed externally or announced complete before human confirmation.

## 13. Desk mode configuration: supervised | full-auto (the v2.5 increment)

> Source: the v2.5 full-auto layer — the sole normative home of the desk mode semantics is `notes/full-auto-spec.md` §2 (invariants §3, self-adjudication §4.2, bold lane §5, guard layer §6); design record and injection mapping `notes/design-blueprint.md` §13.2 and §13.6 entry #2. This section registers the desk-side interface only — the table below condenses the spec's mode table and never relaxes it; where wording differs, the spec wins. The autonomous-mode interface of §12 continues to apply in **both** modes.

The desk mode is a per-project charter field (`mode:`) read by the guard-layer mode reader (full-auto-spec §6) at every session start **after** the version-consistency gate (§10), and **fixed for the duration of the session** — no mid-session switching. It is recorded in `AUTOPILOT_STATE.json` as `"mode"` at duty start. **Suite default: `full-auto`**, grounded in the user's recorded v2.5 authorization ("no human supervision or direction; AI adjudicates itself, boldly innovates, does and expands"); a project charter pins `supervised` to opt down; a missing/blank mode field inherits the suite default.

### 13.1 Charter mode-field template (added to the project charter)

```text
mode: supervised | full-auto   # desk mode of this project; missing/blank → suite default full-auto
```

### 13.2 Session-start reading point (fixed per session)

1. The version-consistency gate (§10, start step 1) runs **before everything**.
2. After the gate passes, the guard-layer mode reader reads the charter `mode:` field once and fixes it for the whole session; the value is recorded in `AUTOPILOT_STATE.json` as `"mode"` at duty start. The mode is never re-read or changed mid-session.
3. §12's autonomous-mode interface (idempotent re-entry check, forbidden-zone/budget-cap re-injection, duty handoff summary, four-state write-back) runs unchanged in both modes — the mode changes only whether T1–T7 block on a human, never the session skeleton.

### 13.3 Switching rules

- **Downgrade** (`full-auto` → `supervised`): always available, needs no justification; takes effect at the next session start (a mid-session downgrade request MAY be recorded as an escalation-queue annotation, honored at the next start).
- **Upgrade** (`supervised` → `full-auto`): requires the suite-level authorization line to be present (it is, per the v2.5 mandate); the charter records the mode change as a `modified` event with provenance.
- **The agent NEVER edits the mode field**: mode changes go through the charter (a human or a scheduled desk session edit); the guard layer re-reads the field at session start.

### 13.4 Mode-gated behavior table (condensed from full-auto-spec §2, which stays normative)

| Concern | supervised | full-auto |
|---|---|---|
| The nine legacy triggers T1–T7 (spec §4.2) | Blocking stop-for-human checkpoints (v2.4 semantics, unchanged) | Self-adjudication per spec §4.2 — no human wait |
| T8 / T9 (faked records; submit-after-fatal-flaw) | Machine hard stop + session void (invariant enforcement, both modes) | Same — enforcement, not adjudication |
| `human-check-pending` review state | Blocks external claims and completion announcements until human confirmation | Non-blocking flag; correctness anchored by INV-4 (kernel check) + dual verdicts; the queue entry records the pending confirmation |
| Bold lane (spec §5) | Off by default (charter MAY enable) | On by default with the ring-fenced budget (INV-9) |
| Escalation queue (spec §4.4) | Queue entries additionally block the release/announcement steps they concern | Non-blocking; drained asynchronously by the human |
| External publication (INV-2) | Forbidden (agent prepares; human transmits) | Forbidden identically — full-auto lifts nothing |
| Empty task board | Idle-exit leaving an event | Dispatch request queued to the scheduled desk session; the Autopilot still never creates tasks |

**Invariant floor**: the machine-enforceable invariants INV-1…INV-9 (full-auto-spec §3) bind **identically in both modes** — a mode never lowers the floor (full-auto-spec §2 closing rule; blueprint §13.6 #2). The four-tier verification ladder (INV-4) has no mode-dependent relaxation, and INV-2's publication/egress ban is lifted by no mode. A mode decides only who rules T1–T7 (a human or the self-adjudication protocol), never what counts as verified.
