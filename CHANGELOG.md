# CHANGELOG — Frontier Math Suite

## v3.3.1 (2026-11-30) — Gate fixes (fail closed)

This version fixes the problems found by a first code review and by two independent reviews of
the fixes, which found 18 and then 19 more groups of problems. Where a complicated case could not
be checked safely, it is now refused instead.

**Behavior changes** (update any callers):
- `subagent_dispatch.py merge-check --write-trace` now requires `--dag`, `--worktree` and `--base`. `--base`
  must be the full ID of the commit the worker started from. It refuses `..`, absolute paths, `.git`, names that
  Windows would change, symlinks that leave the scope, and scopes that overlap the shared read-only files.
- A packet and its result belong to one version of the DAG node. Editing anything in the node except `priority` and
  `cost` (so also its statement, checker, dependencies, role or scope) refuses old packets and makes finished or
  audited work `STALE`. `proof_trace.py` and `auto_research.py` do not read the DAG, so they do not notice such edits.
- Changes are found by the new `worktree_state.py`. It reads every file on disk and checks the hashes of the base
  commit and its trees, instead of trusting the worker's git index, flags, replace refs, tags, file times, exclude
  files or filters. No filter or hook from the worktree's git config runs. It also compares the index and the current
  commit with the base. The current commit must be the base or at most 200 ordinary commits on top of it: merge
  commits and unfinished merges are refused, because merging such a branch could undo other work.
- It also refuses repositories with any submodule, sparse checkouts, unsafe names in trees or the index, files over
  256 MiB, over 500,000 paths, and files swapped for something else while they are opened. Files that git rewrites
  with a filter (such as Git LFS) look changed. Not checked: files ignored by `.gitignore` (a new or changed
  `.gitignore` is itself reported) and uncommitted executable-bit changes. Only UTF-8 text without NUL whose lines
  all changed from LF to CRLF counts as unchanged, so any other line-ending change, such as one in a binary file,
  is found.
- Prover, explorer and writer results stay unverified until a verifier or auditor passes them
  (`audit_verdicts`), from a session that never submitted that scope. A submission records a hash of every tracked
  or non-ignored file in its scope. An audit covers only that submission and those files. `merge-check` applies the
  same rules to the files in its worktree, which must contain, unchanged, the files of every result used, of their
  audits (the reports too), and of everything those used. With `--worktree`, `ready-batch` and `packet` check this
  too; without it, changed files are found only at `merge-check`.
- A `FAILED` verdict re-opens the scope whatever the result's `status`, even after another audit passed it;
  `PASSED` needs `status: success`. An audit stops counting if the audit itself, or anything else it used, is
  invalidated or changes. A result becomes `STALE` if a result it used changes or is no longer verified. All three
  trace scripts now share these rules (`guard_lib.py`), and `STALE` is an open gap. Checking a large graph no
  longer takes exponential time or exceeds the recursion limit.
- Every submission has its own version, even one recorded with `proof_trace.py done`, so redoing a result always
  makes the results that used the old one `STALE`.
- Traces written before this version have no session, node or file data, so that work must be redone and audited.
- Trace and queue records are split only at line feeds, so U+2028, U+2029 and U+0085 in a text field no longer
  split a record. A damaged record now stops every command that reads the file (exit 2) instead of being skipped;
  repair it by hand. `proof_trace.py report` and `gaps` can therefore exit 2. Writers lock the file, and write all
  of their records or none. If the file was replaced while they waited for the lock, they use the new file.
- JSON that gives the same key twice is refused everywhere, because `"FAILED"` followed by `"PASSED"` used to count
  as `"PASSED"`. So are queue records that are repeated, or annotations that come before their entry.
- `proof_trace.py invalidate` refuses an unknown scope or assumption instead of reporting success.
- DAGs and task boards are checked as a whole. An unknown or null role, a duplicate id or a wrongly typed field is
  an error (exit 2). An active claim whose scope is missing, null or not a path blocks the batch. Entries with a
  closed status (such as done, proved or abandoned) can no longer be claimed or dispatched until the status is set
  back to `unclaimed`.
- Null, wrongly typed or invisible values never count as evidence, locators, answers, sessions or model families. Claim tiers
  must match exactly. Session IDs must be printable ASCII without spaces and are compared without case.
- All of these scripts except `claim_gate.py` (which has no options) refuse unknown, repeated, incomplete or empty
  options, including those of another command, so an unset shell variable cannot turn a check off. A value that starts with `--` must be written as `--name=VALUE`.
- `label_gate.py` previously accepted "10 matches" as zero. It now needs one exact count and a separate exemption
  for each hit, counting different spellings of a location once. It refuses unknown labels, logs that are not UTF-8
  or contain NUL characters (such as UTF-16), errors hidden by colour codes or carriage returns, and incomplete
  axiom lists. **`L1.log`, `L2_axioms.log`, `L3_fresh.log` and `L4.log` must now end with the line `exit code: 0`**,
  because searching for error text cannot find every failure. That text check remains as a second check.
- `auto_research.py`: a hook must report a valid structured result (see the script's notes). Missing output, plain
  text and damaged JSON are now failures, and so is any nonzero exit code, or a hook that cannot start. Failures and
  retries no longer reset the no-progress breaker. Stop-loss is always checked against the trace and covers probes
  whose id or target is the stopped scope, unless its acceptance item records a `stop_loss_override` reason. A probe
  whose target is reworded as new text counts as a new route. With `--budget`, invalid usage or an invalid ledger
  stops the run (exit 4). Each round is charged as soon as its hooks end, even if their reports are refused, and
  small amounts are no longer rounded away. If no report can be read, its usage is unknown and counts as 0. If `run`
  stops on an error, it tries both to record it and to write the handoff file, even if one of them fails. Malformed
  plans are errors.
- `adjudicate_gate.py dual-verdict` without `--producer-session` falls back to CONSERVATIVE_DEFAULT. Inline JSON is
  no longer checked as a file path, which wrongly rejected it on some file systems (such as sshfs).
- `novelty-check` compares route columns, headings, lines and paragraphs instead of whole files, so a long note no
  longer matches unrelated routes. It splits Chinese, Japanese and Korean text into character pairs, and refuses
  missing paths. It finds exact repeats of any length that are a whole heading, line, paragraph or table cell, or
  one of the parts of a heading or line separated by ":", "|" or a dash. `auto_research.py` uses the same comparison. It can still miss reworded or shortened routes.
- `claim_gate.py` and `budget_enforcer.py` hold a cross-process lock from read to write. Previously, two processes
  could claim the same entry, and concurrent updates could be lost. Rewritten files keep their permissions.
- `budget_enforcer.py` refuses unknown actions, negative, NaN or infinite amounts, invalid ledgers, and `init` on an
  existing ledger.
- `pattern_triage.py check-scaffold` requires a `no_counterexample_in_range` outcome; with `--require-audit`,
  every answer must also have `"consistent": true`. Repeated ideas are found in any script, and so are pattern IDs
  that differ only in case. `auto_research.py` compares failure lessons in the same way.
- A step added after a scope is closed re-opens it.

Other changes:
- NEW `scripts/guard_lib.py` and `scripts/worktree_state.py`: shared code, not commands.
- NEW `tests/test_gate_regressions.py`, `tests/test_review_regressions.py` and `tests/test_rereview_regressions.py`,
  one for each review. In `tests/test_suite.py`, three tests now supply the arguments, answers and exit codes that
  are required, and a fourth checks the new version number.
- The READMEs now say which external guards are not included and what the scripts cannot check. The dual-verdict
  example in the relay docs now includes the required `--subject`.
- All 9 `SKILL.md` versions: `3.3.0` → `3.3.1`.
- Not tested on Windows or macOS.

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
