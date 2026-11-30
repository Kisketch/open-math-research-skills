# scripts/ — Guard-layer enforcement surface

Run everything with `python -I` (isolated: never load workspace modules).

| Script | Command | Exit codes |
|---|---|---|
| `claim_gate.py` | `python -I scripts/claim_gate.py <board.json> claim <id> <claimer>` · `... release <id> <claimer>` | 0 ok · 1 refused (already claimed / wrong holder / missing) · 2 usage/board error |
| `event_append.py` | `python -I scripts/event_append.py <events.jsonl> <enum> <actor> <ref> <summary> [--provenance P]` | 0 appended · 1 rejected (bad enum / synonym verb / lesson-less abandon) · 2 usage/error |
| `budget_enforcer.py` | `init <ledger.json> --rounds R --tokens T --seconds S --cost C` · `consume <ledger.json> --rounds r ...` · `check <ledger.json>` | 0 within budget · 3 at/over 90% (summarize+persist+queue) · 4 breached (hard stop) |
| `label_gate.py` | `python -I scripts/label_gate.py <label> --evidence <dir> [--l4]` | 0 granted · 1 downgraded (reason printed) · 2 usage error |
| `frontier.py` | `python -I scripts/frontier.py <board.json> [--out frontier.json]` | 0 ok · 1 contradiction (duplicate id — freeze) · 2 usage/board error |
| `prefix_freeze.py` | `freeze <prefix-file>` / `check <prefix-file>` | 0 clean · 1 drifted · 2 unfrozen/error |
| `proof_trace.py` | `start --task T --scope S` · `step --task T --scope S --detail D` · `done --task T --scope S --outcome success\|failure\|partial --evidence E [--lesson L]` · `skip --task T --scope S --reason R` · `report --task T` · `gaps --task T` | 0 ok (report/gaps always 0) · 1 rejected (missing evidence/lesson/reason, bad enum) · 2 usage error |
| `auto_research.py` | `learn --task T` (fail counts + lessons → value deltas) · `candidates --task T --acceptance A.json [--learned L.json]` · `decide --candidates C.json [--fanout K]` · `fanout --decision D.json --lanes K` · `adjudicate --fanout F.json --results R.json` (WIN/CONTINUE/LOSE/DISCARD) · `converge --task T [--window K]` · `run --task T --acceptance A.json [--rounds N] [--lanes K] [--execute CMD]` (full loop driver) · `log-decision` | 0 ok · 3 parked (decide/run: no viable candidate — lesson + event, never a question) · 2 usage/file error; run exit 4 = budget/stop |

Board format for `claim_gate.py` / `frontier.py`: `{"entries": [{id, status, claimed_by, ...}]}`.
Evidence dir for `label_gate.py`: `L1.log, L2_axioms.log, L3_fresh.log, rg_scan.log`
(+ `L4.log` for externally_verified; `CERTIFICATE` + `RERUN.txt` for verified_by_computation).
