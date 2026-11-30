# scripts/ — Guard-layer enforcement surface

Run everything with `python -I` (isolated: never load workspace modules).

| Script | Command | Exit codes |
|---|---|---|
| `claim_gate.py` | `python -I scripts/claim_gate.py <board.json> claim <id> <claimer>` · `... release <id> <claimer>` | 0 ok · 1 refused (already claimed / wrong holder / missing) · 2 usage/board error |
| `event_append.py` | `python -I scripts/event_append.py <events.jsonl> <enum> <actor> <ref> <summary> [--provenance P]` | 0 appended · 1 rejected (bad enum / synonym verb / lesson-less abandon) · 2 usage/error |
| `budget_enforcer.py` | `init <ledger.json> --rounds R --tokens T --seconds S --cost C` · `consume <ledger.json> --rounds r ...` · `check <ledger.json>` | 0 within budget · 3 at/over 90% (summarize+persist+queue) · 4 breached (hard stop) |
| `label_gate.py` | `python -I scripts/label_gate.py <label> --evidence <dir> [--l4]` | 0 granted · 1 downgraded (reason printed) · 2 usage error |
| `frontier.py` | `python -I scripts/frontier.py <task-board.json> [--out frontier.json]` | 0 ok · 1 contradiction (duplicate id — freeze) · 2 usage/board error |
| `prefix_freeze.py` | `freeze <prefix-file>` / `check <prefix-file>` (byte-exact SHA256) | 0 clean · 1 drifted · 2 unfrozen/error |
| `proof_trace.py` | `start` · `step` · `done` · `skip` · `invalidate (--scope S \| --assumption A) --reason R` · `report [--format json]` · `gaps [--format json]` | 0 ok (report/gaps always 0) · 1 rejected · 2 usage error |
| `pattern_triage.py` | `match --blocker TEXT [--failed P1,P2]` · `scaffold --task T --statement S --blocker B` · `check-scaffold --input S.json [--require-audit]` | 0 ok/valid · 1 scaffold rejected (shallow/duplicate) · 2 usage error |
| `adjudicate_gate.py` | `dual-verdict --subject S --trigger T1..T7\|domain1..5 --ad1 A1 --ad2 A2 [--queue Q.jsonl]` · `queue-add/list/resolve` · `novelty-check (--candidate TEXT \| --candidate-file F)` | dual-verdict: 0 EXECUTE, 3 CONSERVATIVE_DEFAULT · novelty-check: 0 novel, 1 duplicate · 2 error |
| `subagent_dispatch.py` | `ready-batch --dag DAG.json [--max-workers K]` · `packet --dag DAG.json --node ID --session-id SID` · `merge-check --packet P.json --result R.json [--write-trace]` | 0 ok · 1 merge rejected (scope/evidence/label violation) · 2 error |
| `auto_research.py` | `learn` · `candidates [--deadends D --quarantine DIR --plateau]` · `decide [--fanout K]` · `fanout` · `adjudicate` · `converge [--acceptance A.json]` · `run [--budget L.json --no-progress-limit 3 --handoff H.md --escalate Q.jsonl --parallel --execute CMD]` · `log-decision` | 0 ok/converged · 3 parked (decide/run) · 4 budget 90% switch / cap breach / no-progress breaker · 2 usage/file error |

Board format for `claim_gate.py` / `frontier.py`: `{"entries": [{id, status, claimed_by, ...}]}`.
Evidence dir for `label_gate.py`: `L1.log, L2_axioms.log, L3_fresh.log, rg_scan.log`
(+ `L4.log` for `externally_verified`; non-empty `CERTIFICATE` + `RERUN.txt` for `verified_by_computation`).
Tests: `python -I -m unittest discover -s tests -v`.
