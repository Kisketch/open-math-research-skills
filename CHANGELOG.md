# CHANGELOG — Frontier Math Suite

## v3.3.1 (2026-11-30) — Gate fixes (fail closed)

**Behavior changes** (update any callers):
- `subagent_dispatch.py merge-check --write-trace` now requires `--worktree` and `--base`. It compares all
  committed, staged, unstaged and untracked changes with the allowed scope and declared artifacts, and
  refuses `..`, absolute paths and symlinks that leave the scope. Git-ignored files are not checked.
- Prover, explorer and writer results no longer count as verified until a verifier or auditor from another
  session passes that exact submission (`audit_verdicts`). A failed audit re-opens the scope. If a dependency
  changes, results that used it, including its audits, become stale. Traces written before this version have
  no session or version data, so that work must be redone and audited.
- `ready-batch --board` respects the scopes of active claims; a claim with an unknown scope blocks the batch.
- `label_gate.py` previously accepted "10 matches" as zero. It now needs one exact count and a separate
  exemption for each hit, and refuses empty scans, unrecognized lines and unknown labels.
- `auto_research.py`: a nonzero hook exit code is always a failure, and a hook that cannot start is recorded
  as one. Failures and retries no longer reset the no-progress breaker, and stop-loss candidates are dropped
  unless a `stop_loss_override` reason is recorded. Invalid usage values from hooks count as 0, and rounds
  are no longer sorted as text.
- `adjudicate_gate.py dual-verdict` without `--producer-session` falls back to CONSERVATIVE_DEFAULT.
  `novelty-check` compares route columns, splits Chinese text into bigrams and refuses missing paths;
  `auto_research.py` uses the same comparison. It can still miss reworded routes. Inline JSON is no longer
  checked as a file path, which wrongly rejected it on some file systems (such as sshfs).
- `claim_gate.py` holds a cross-process file lock from read to write. Previously, two processes could both
  claim the same entry, or overwrite each other's claims.
- `budget_enforcer.py` refuses unknown actions and options, negative, NaN or infinite amounts, and `init` on
  an existing ledger.
- `pattern_triage.py check-scaffold` requires a `no_counterexample_in_range` outcome; with `--require-audit`,
  every answer must also have `"consistent": true`.
- `proof_trace.py` and `auto_research.py`: a step added after a scope is closed re-opens it.

Other changes:
- NEW `tests/test_gate_regressions.py`. The reported failures were reproduced on v3.3.0 before the fixes.
  Two tests in `tests/test_suite.py` relied on the old unsafe behavior and were updated.
- The READMEs now say which external guards are not included and what the scripts cannot check.
- All 9 `SKILL.md` versions: `3.3.0` → `3.3.1`.

## v3.3.0 (2026-11-30) — Hardened autonomy, deep-thinking gates & invariant fixes

- NEW `scripts/pattern_triage.py`: parses `notes/breakthrough-patterns.md` (Patterns 1–12), ranks patterns by obstruction signals (with Pattern 10 cheap-clever priority and `--failed` exclusion), builds Explore+Falsification+CoVe scaffolds, and rejects shallow/paraphrased routes (`check-scaffold`).
- NEW `scripts/adjudicate_gate.py`: mechanically enforces `full-auto-spec.md` §4.1/§4.4/§5 — isolated AD-1 vs AD-2 `dual-verdict` (fail-closed `CONSERVATIVE_DEFAULT` on missing AD-2, shared session, same-family when required, missing locators, or disagreement), append-only `escalation-queue.jsonl` (`queue-add`/`list`/`resolve`), and `novelty-check` rejection sampling against `deadends.md` and `conjectures/bold/`.
- NEW `skills/math-subagent-relay/` (`SKILL.md` + `references/relay-topologies.md`) & `scripts/subagent_dispatch.py`: multi-subagent parallel relay skill (4 topologies: Diverge-Converge Explore+Falsify, Blueprint Lemma-DAG, Shadow Prove∥Verify∥Literature∥Draft, Stripped Dual-Blind Audit) with conflict-free `ready-batch`, context-stripped `packet` builder, and scope/label-safe `merge-check`.
- `scripts/auto_research.py` hardened:
  - Fixed empty-trace & partial-acceptance false-convergence bug (`converge` accepts `--acceptance A.json` and computes `never_started` accurately; empty traces never converge).
  - Chronological `scope_stats`, same-cause failure streak detection (`stop_loss_triggered`), plateau detection boosting `bold-probe` candidates, duplicate `retry-skipped` suppression, and optional `--deadends`/`--quarantine` filtering.
  - `run` now enforces `--budget` (90% behavior switch + cap breach -> exit 4), `--no-progress-limit` circuit breaker (exit 4), Windows/POSIX `shlex.split` hook commands, optional `--parallel` lane execution, structured JSON hook output, persistent `round_adjudication` records in `rounds.jsonl`, automatic `--handoff` generation, and `--escalate` queue append.
- `scripts/proof_trace.py`: chronological state computation (later failures/re-opens supersede earlier `DONE-SUCCESS`) + new `invalidate` subcommand (by `--scope` or cascading `--assumption`) + `--format json` on `report`.
- `scripts/label_gate.py`: fixed bypass letting custom non-`sorryAx` axioms pass `machine_checked`; now parses `depends on axioms: [...]` strictly against whitelist, checks `L1.log`/`L2_axioms.log`/`L3_fresh.log` for errors/non-empty content/`--fresh` negation tricks, and rejects empty `CERTIFICATE`.
- `scripts/prefix_freeze.py`: switched from `read_text` to `read_bytes` for byte-exact SHA256 (catches CRLF/LF drift).
- `notes/independent-thinking.md` & `notes/auto-research.md`: strengthened with Falsify-First pre-flight, Statement Hygiene safety valve, anti-anchoring stripping, and wiring to the new scripts.
- NEW `tests/`: zero-dependency `unittest` suite (`python -I -m unittest discover -s tests -v`). All 9 `SKILL.md` versions bumped `3.2.0` → `3.3.0`.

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
