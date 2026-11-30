# scripts/ — Guard-layer enforcement surface

Run everything with `python -I` (isolated: never load workspace modules).

| Script | Command | Exit codes |
|---|---|---|
| `claim_gate.py` | `python -I scripts/claim_gate.py <board.json> claim <id> <claimer>` · `... release <id> <claimer>` | 0 ok · 1 refused (already claimed / wrong holder / missing / lock busy) · 2 usage/board error |
| `event_append.py` | `python -I scripts/event_append.py <events.jsonl> <enum> <actor> <ref> <summary> [--provenance P]` | 0 appended · 1 rejected (bad enum / synonym verb / lesson-less abandon) · 2 usage/error |
| `budget_enforcer.py` | `init <ledger.json> --rounds R --tokens T --seconds S --cost C` · `consume <ledger.json> --rounds r ...` · `check <ledger.json>` | 0 within budget · 2 invalid action/option/amount/ledger, or `init` on an existing ledger · 3 at/over 90% (summarize+persist+queue) · 4 breached (hard stop) |
| `label_gate.py` | `python -I scripts/label_gate.py <label> --evidence <dir> [--l4]` | 0 granted, or a known lower label · 1 downgraded (reason printed) · 2 unknown label or usage error |
| `frontier.py` | `python -I scripts/frontier.py <task-board.json> [--out frontier.json]` | 0 ok · 1 contradiction (duplicate id — freeze) · 2 usage/board error |
| `prefix_freeze.py` | `freeze <prefix-file>` / `check <prefix-file>` (byte-exact SHA256) | 0 clean · 1 drifted · 2 unfrozen/error |
| `proof_trace.py` | `start` · `step` · `done` · `skip` · `invalidate (--scope S \| --assumption A) --reason R` · `report [--format json]` · `gaps [--format json]` | 0 ok (gaps do not change the exit code) · 1 rejected · 2 usage error or damaged record |
| `pattern_triage.py` | `match --blocker TEXT [--failed P1,P2]` · `scaffold --task T --statement S --blocker B` · `check-scaffold --input S.json [--require-audit]` | 0 ok/valid · 1 scaffold rejected (shallow/duplicate) · 2 usage error |
| `adjudicate_gate.py` | `dual-verdict --subject S --trigger T1..T7\|domain1..5 --ad1 A1 --ad2 A2 --producer-session SID [--queue Q.jsonl]` · `queue-add/list/resolve` · `novelty-check (--candidate TEXT \| --candidate-file F)` | dual-verdict: 0 EXECUTE, 3 CONSERVATIVE_DEFAULT · novelty-check: 0 no near-duplicate text found (not proof of novelty), 1 duplicate · 2 error |
| `subagent_dispatch.py` | `ready-batch --dag DAG.json [--board B.json] [--max-workers K] [--worktree DIR]` · `packet --dag DAG.json --node ID --session-id SID [--worktree DIR]` · `merge-check --packet P.json --result R.json [--dag DAG.json] [--worktree DIR --base FULL_COMMIT_ID] [--write-trace]` (`--write-trace` requires `--dag`, `--worktree` and `--base`) | 0 ok · 1 refused (scope, changes, evidence, label, audit, or a changed or stale dependency) · 2 usage error, or a file that cannot be read exactly |
| `auto_research.py` | `learn` · `candidates [--deadends D --quarantine DIR --plateau]` · `decide [--fanout K]` · `fanout` · `adjudicate` · `converge [--acceptance A.json]` · `run [--budget L.json --no-progress-limit 3 --handoff H.md --escalate Q.jsonl --parallel --execute CMD]` · `log-decision` | 0 ok/converged · 1 refused · 3 parked (decide/run) · 4 budget 90% switch / cap breach / invalid usage or ledger / no-progress breaker · 2 usage/file error |
| `guard_lib.py`, `worktree_state.py` | shared code loaded by the scripts above; not commands | – |

The shared code must stay in the same folder as the scripts. Except for `claim_gate.py`, which has no options,
the scripts that use it refuse unknown, repeated or incomplete options. Write a value that starts with `--` as
`--name=VALUE`.

Board format for `claim_gate.py` / `frontier.py`: `{"entries": [{id, status, claimed_by, ...}]}`.
`rg_scan.log` needs exactly one count line (`0 matches`, `N hits` or `total: N matches`). Each hit also
needs its own `EXEMPT: <file>:<line> <reason>` line (relative path; reason: 10+ characters); anything else is
refused. Logs must be UTF-8, so convert PowerShell's UTF-16 output first.
Evidence dir for `label_gate.py`: `L1.log, L2_axioms.log, L3_fresh.log, rg_scan.log`
(+ `L4.log` for `externally_verified`; non-empty `CERTIFICATE` + `RERUN.txt` for `verified_by_computation`).
Tests: `python -I -m unittest discover -s tests -v` (needs `git` on PATH).

## What these scripts do not check

- They are local checks, not a sandbox. `auto_research.py --execute` runs its command with your permissions.
- Session IDs, hook results and log files are self-reported. The gates check their form and consistency,
  not whether the work behind them happened. Keep the DAG, packets, board, ledger and trace where workers
  cannot change them: anyone who can edit those files can also change what the gates decide.
- `WIN`, `DONE-SUCCESS` and `converged` are not audits. `subagent_dispatch.py` treats a proof as verified
  only after a verifier or auditor node passes that submission, from a session that never submitted that scope.
- An audit covers the files recorded for that submission. `merge-check` compares the recorded files of every result
  used. `ready-batch` and `packet` do this only with `--worktree`, and `proof_trace.py` and `auto_research.py`
  never look at files. Each worktree must contain its dependencies' files unchanged, so a node must not edit
  files in the scope of a result it uses.
- `merge-check` does not see changes outside the worktree, files ignored by `.gitignore`, uncommitted changes to
  the executable bit, or changes between CRLF and LF. It checks the worktree at one moment, so stop the worker
  first, and merge only the reported commit plus the uncommitted changes that were checked.
- The locks work only between programs that use these scripts. Some network file systems do not support them
  between computers.
- Nothing has been tested on Windows or macOS.
- The novelty check compares text and can miss reworded routes. Always review dead ends by hand as well.
