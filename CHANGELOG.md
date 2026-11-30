# CHANGELOG — Frontier Math Suite

## v3.2.0 (2026-11-30) — Auto-research learning loop

- `scripts/auto_research.py`: new learn (fail counts + lessons → value deltas) /
  fanout (K-lane expansion) / adjudicate (WIN/CONTINUE/LOSE/DISCARD by evidence) /
  converge (recomputable stop rule) / run (one-command full-cycle driver with
  --execute hook); candidates accepts --learned; decide accepts --fanout.
- `notes/auto-research.md`: cycle upgraded to LEARN → GAPS → CANDIDATES → DECIDE →
  FANOUT → EXECUTE → ADJUDICATE → TRACE → CONVERGE, plus the `run` driver contract.
- math-autopilot step 3 drives via `run` (manual fallback documented); scripts/README
  documents all eight subcommands. Suite version 3.1.0 → 3.2.0.

## v3.1.0 (2026-11-30) — Proof archive + reinforced auto-research

- NEW `notes/auto-research.md`: reinforced no-ask auto-research protocol — auto-direction
  (GAPS → CANDIDATES → DECIDE → EXECUTE → TRACE), assumption protocol instead of any
  user question, deterministic value → cost → id ranking, machine-stop-only halts.
- NEW `scripts/proof_trace.py`: proof-reasoning archive (start/step/done/skip/report/gaps);
  states DONE-SUCCESS / FAILED / PARTIAL / SKIPPED / UNFINISHED / NOT-STARTED; failures
  require one-line lessons, skips require reasons, runs without closed traces count as not run.
- NEW `scripts/auto_research.py`: decision mechanics (candidates/decide/log-decision);
  `decide` exit 3 = park-with-lesson (never a question); binding ranking unless a recorded
  dual-verdict overrides it.
- math-autopilot: new no-ask auto-research workflow step (was step 3; old steps renumbered);
  description now states auto-direction without user prompts. math-idea-forge: new trace
  discipline step. math-verify-chain: new per-tier trace + coverage-report step.
  math-research-desk: session-end attaches the trace coverage report.
- Versions: 8 skill frontmatters + README bumped 3.0.0 → 3.1.0 (wording changed too).

## v3.0.0 (2026-11-30) — Deploy-ready English suite

First release cut for direct deployment. Derived from the v2.x Chinese lineage
(8 skills + 31 references + 4 notes files) with the following changes:

### Thinking core (new)
- Added `notes/independent-thinking.md`: suite-wide Explore → Select → Execute → Audit
  discipline (obstacle-first, 3 routes incl. 1 unconventional, elimination reasons,
  CoVe audit round, fresh-context re-derivation, anti-sycophancy, discard-don't-patch).
  Every SKILL.md carries the hook; vendor-neutral mechanism notes from `llm-deep-drive`
  are superseded by this file inside the suite.
- All 8 SKILL.md files rewritten in English with the thinking hook, short descriptions
  (duty + `Use when` + `Do NOT use for`), and version `3.0.0`.

### Enforceability (P0 fixes)
- NEW `scripts/`: `claim_gate.py` (atomic claim/release), `event_append.py` (nine-enum
  gate + D9 lesson enforcement), `budget_enforcer.py` (four caps; exit 3 = 90% switch,
  exit 4 = hard stop), `label_gate.py` (Tier-A interception with evidence checks),
  `frontier.py` (numeric frontier + contradiction check). INV-1/INV-4/INV-5 and the
  board protocol are now mechanically enforced; the autopilot points at `../../scripts/`.
- Guard readiness stays a hard prerequisite: refuse duty when guards are missing,
  never self-build guards.

### Layout and routing fixes
- Fixed dangling `notes/...` citations: all skills use suite-root-relative
  `../../notes/...`; the verify-chain pointer card uses `../../math-idea-forge/...`.
  Layout `skills/<name>/` must be preserved on deploy.
- User-owned companions (`gpt-deep-drive`, `llm-deep-drive`) are NOT shipped in this
  directory; they remain separate optional sidecars.
- New `skills/math-*/` directories ship SKILL.md only here; `references/` are copied
  verbatim from v2.5 (English v2.5 set).

### Docs
- README rewritten as a 5-minute deploy + entry-decision-table doc; v2.x archaeology
  removed from the critical path (this file carries the history pointer instead).

### Known follow-ups (not in v3.0)
- Frozen stable pattern IDs (`P01_*` + alias table) for `notes/breakthrough-patterns.md`
  — recommended before the next pattern addition.
- MCP dependency matrix per skill; Lean/toolchain version pins with test baselines;
  checkpoint lint automation; near-miss gold evaluation set. None blocks deployment.
