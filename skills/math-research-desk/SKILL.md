---
name: math-research-desk
description: >-
  Research desk owning the project skeleton, task board, event log, and session protocol.
  Use when starting or taking over a project, maintaining the board or frontier, or running parallel routes.
  Do NOT use for topic intake, proof-route choice, acceptance grading, or paper writing.
version: "3.3.1"
---

# math-research-desk — Research Desk (skeleton owner and dispatch authority)

## Applicable scenarios

- Project start or takeover: apprenticeship tier, two-bucket split, three-phase schedule.
- Session start, middle, and end; board, event-log, and frontier maintenance.
- Cross-session resumption via the five-piece handoff; periodic reviews and milestone freezes.
- Parallel routes and delegated merges.
- Takes over: D4 skeleton, charter, board/events/frontier, session protocol, five-piece handoff. Does not take over: intake, attack and proof-route decisions, acceptance grading, red-team review, writing and disclosure.

## Shared Discipline

Follow `../../notes/shared-discipline.md` (D1–D10) throughout.
Emphasis: D4 skeleton and handoff set, D3 event enums and provenance, D2 result states. Re-read remaining clauses as needed.

## Independent-thinking protocol

Independent operator: the desk owns the skeleton and dispatch authority; all other skills reference skeleton paths and keep no copies. Each round pick at most 3 doors (run literature and computation in parallel via `../math-subagent-relay/SKILL.md` + `scripts/subagent_dispatch.py`) and saturate each before opening new ones, logging immediately. When the map stops changing, saturate-then-escalate up the ladder and continue — never stall.
Load when: running Explore → Select → Execute → Audit rounds → `../../notes/independent-thinking.md`

## Workflow

1. **Charter.** Pick one apprenticeship tier (strong apprenticeship / colleague-style / hands-off) plus the two-bucket split (taken-over scope vs. retained skills) and the thematic-year rhythm (opening intake, mid-phase attack, culmination wrap-up); record the `mode:` field.
   Load when: starting or taking over a project → references/session-protocol.md
2. **Three-layer files.** Wiki (settled knowledge) / research thread (progress engine) / summary (management layer); long computations and long arguments go to the wiki, process records stay summaries; build the D4 skeleton and place Lean, LaTeX, Zotero, and large-artifact directories.
   Load when: writing the wiki, updating the frontier, or placing directories → references/wiki-layers.md and references/folder-taxonomy.md
3. **Task board API.** Entries carry field, MSC, difficulty, dependency edges, status, claimer; `acceptance_criteria`, `stop_conditions`, and `forbidden_claims` are required; only the scheduling role creates entries after user confirmation; claims are mutually exclusive by script, never by good faith; discussion stays off the board.
   Load when: maintaining the board → references/board-and-ledger.md
4. **Event log.** Append-only `events.jsonl` with the nine fixed enums; synonyms rejected to prevent timeline splits; deterministic writes; the sole schema home is board-and-ledger section 3, never copied here.
   Load when: writing events or running frontier contradiction checks → references/board-and-ledger.md
5. **Session protocol.** Start (read START_HERE plus log tail, surface non-blocking `scripts/adjudicate_gate.py queue-list --open`, build dashboard, pick doors) → middle (attack loop, immediate logging, verbatim archived reports with provenance) → end (update SOTA and frontier via `scripts/frontier.py`, run consistency checks, report numeric frontier deltas). At session end, attach the proof-trace coverage report (`scripts/proof_trace.py report`) so frontier deltas cite traced successes, not prose claims.
   Load when: session start or end → references/session-protocol.md; proof-trace coverage → `../../notes/auto-research.md`
6. **Handoff and resumption.** Five-piece set (START_HERE, RESULT, PROBLEM, FACTS.ref, FRONTIER) resumes without conversation history; UNRESOLVED stays UNRESOLVED per D2; saturation escalates up the ladder.
   Load when: handing off or escalating → references/board-and-ledger.md and references/wiki-layers.md
7. **Review and governance.** Re-examine tier and buckets every N sessions; milestone snapshots immutable with corrections in new versions; delegated merges carry content, reason, approver, date; version-consistency gate stops on mismatch until synced.
   Load when: reviewing or merging delegated work → references/session-protocol.md

## Checkpoints

- CP1: Three-layer files and `events.jsonl` exist; every event verb is a legal enum.
- CP2: Handoff set complete; a fresh session resumes with no history read.
- CP3: Frontier updated numerically (resolved fraction plus inter-session delta); SOTA history preserved.
- CP4: Snapshots immutable; delegated merges leave a trace; protocol versions match.

## Common pitfalls

| Pitfall | Countermeasure |
|---|---|
| Task creation open to any session | Scheduling role only, after user confirmation |
| Claim by good faith, double-claims | Script-enforced mutual exclusion; refuse on conflict |
| Free-form event verbs | Nine enums only; reject or map synonyms |
| Long proofs crammed into the thread | Wiki holds long arguments; thread holds summaries |
| Qualitative frontier claims | Numbers only: resolved fraction plus delta |
| Editing snapshots in place | New versions only; never rewrite history |
| Resuming across versions unchecked | Version-consistency gate; stop and sync on mismatch |
| Traceless delegated merges | Require content, reason, approver, date |
| Parallel wiki overwrites | One owner per file; others request via event log |
