# Frontier Math Suite v3.3 — Open-Problem Mathematics Research Skills

Deploy-ready English skill suite for the full workflow of open-problem mathematics research:
topic intake → literature seminar → breakthrough forging → rigorous verification →
adversarial review → evidence-bound writing, with a research desk for project state
and an autonomous duty engine for unattended periods.

Every skill reasons as an **independent researcher** (Falsify First → Explore → Select → Execute → Audit),
anchored by `notes/independent-thinking.md`. Every conclusion exits through the single
acceptance gate: the Lean four-tier verification chain (math-verify-chain).

## 1. Deploy (copy this directory as-is)

```
frontier-math-suite/
├── README.md / CHANGELOG.md
├── notes/      shared-discipline.md · independent-thinking.md · auto-research.md · full-auto-spec.md · breakthrough-patterns.md
├── skills/     9 × math-*/  (SKILL.md + references/)
├── scripts/    11 guard & autonomy scripts + 2 shared modules (stdlib-only, python -I safe)
└── tests/      unit & end-to-end verification suite
```

**Do not rearrange, rename, or flatten.** Cross-skill links (`../../notes/...`,
`../../math-idea-forge/...`, `../../scripts/...`) assume exactly this layout.
Optional companions (`llm-deep-drive` / `gpt-deep-drive`) ship separately and are NOT
part of this directory — add them side-by-side only if you want them.

## 2. Entry decision table (start here)

| Your situation | Enter through |
|---|---|
| Vague field, looking for a workable open problem | math-intake |
| Concrete statement but vague quantifiers/bounds | math-intake steps 3–4 |
| Need prior-art / novelty check | math-seminar |
| Statement frozen, need attack ideas or proof strategy | math-idea-forge |
| Have Lean output that needs grading | math-verify-chain |
| Have a draft that needs hostile review | math-red-team |
| Verified results ready to become a paper | math-paper-craft |
| Accelerating a paper's proof/verify/writing pipeline via parallel subagents | math-subagent-relay |
| Starting/owning a project, resuming across sessions | math-research-desk |
| Leaving the machine unattended with a pending board | math-autopilot |

New projects start at **math-research-desk** (sole owner of the project skeleton);
problem selection goes through **math-intake**; then the relay runs
seminar → forge → verify → craft → red-team (or concurrently via **math-subagent-relay**). Gaps and dead ends always write back
to the registry. For unattended periods, enter through **math-autopilot** — it consumes
board entries only, never creates tasks.

## 3. The 9 skills

| Skill | Duty in one line |
|---|---|
| math-intake | Front desk: vague interest → precise, source-traceable registry entry + attack plan |
| math-seminar | Bourbaki-style seminar: reproducible search, fidelity reading, restatement, criticism, citations |
| math-idea-forge | Breakthrough workshop: Lakatos loop + ToT/GoT, prove lane / search lane, exit via verify-chain |
| math-verify-chain | **Sole acceptance gate:** L1 compile → L2 axiom audit → L3 kernel replay → L4 independent checker |
| math-red-team | Hostile review: gatekeeper → full referee → cross-model adversarial → kill memo → disclosure |
| math-paper-craft | Evidence-bound writing: ledger first, exactly-one-anchor per claim, programmatic BibTeX, LaTeX |
| math-research-desk | Project layer: skeleton, task board, append-only event log, session protocol, handoff |
| math-autopilot | Unattended duty: claim → attempt → adjudicated write-back → next; invariants + self-adjudication |
| math-subagent-relay | Parallel paper accelerator: DAG wave scheduling, stripped worker briefs, shadow prove/verify/lit/write & gated merges |

## 4. How thinking works here (read once)

Each SKILL.md carries an **Independent-thinking protocol** hook loading
`notes/independent-thinking.md`: **Falsify First & Step Back → Explore → Select → Execute → Audit**.

- **Falsify First & Step Back:** name the structural obstacle, run degenerate/counterexample checks (`n=0,1,2`, vacuity), and query `pattern_triage.py match` (cheap-clever Pattern 10 first).
- **Explore:** 3 orthogonal routes from distinct patterns incl. 1 unconventional/bold route (with blocking lemma & falsification test; validated by `pattern_triage.py check-scaffold`). No final answer.
- **Select:** one mainline tackling the hardest blocking lemma first; every rejection carries a concrete reason.
- **Execute:** advance step by step; re-check premises; statement/quantifier safety valve forbids silent weakening.
- **Audit (CoVe + Blind Gate):** 3–5 independently answerable check questions → answer blind → cross-check mismatches → isolated dual-verdict gate (`adjudicate_gate.py dual-verdict`).

Plus: no sycophancy (challenge, don't flatter), anti-anchoring context stripping, novelty rejection sampling against deadends (`adjudicate_gate.py novelty-check`), direction-wrong → discard and redo (never patch), external verifier beats prose self-review. History of these mechanics: the original vendor-neutral mechanism notes (`llm-deep-drive`) are superseded by `notes/independent-thinking.md` in this suite.

## 5. Trust labels (D2 — the only vocabulary for "done")

`machine_checked` (L1–L3 + rg zero-hits) · `externally_verified` (L4) ·
`verified_by_computation` (exact-checker certificate) · `accepted_by_review` ·
`conjectural` · `unverified`. Review state (`unreviewed → under-review → refereed →
human-check-pending → human-checked`) is an independent axis: AI review raises review
state only, never the conclusion tier. Minimum citable standard: L2.

## 6. Guard scripts (the invariants are enforced, not advised)

`scripts/` is the enforcement surface for INV-1/INV-4/INV-5 and the board protocol:

| Script | Enforces |
|---|---|
| `claim_gate.py` | Claim/release on the task board under a cross-process file lock (writers that bypass the script are not covered) |
| `event_append.py` | Sole legal `events.jsonl` writer: nine-enum validation, synonym rejection, D9 lesson on abandon |
| `budget_enforcer.py` | Four-cap ledger (rounds/tokens/seconds/cost): exit 3 = 90% switch, exit 4 = hard stop |
| `label_gate.py` | Tier-A label interception: checks the L1–L4 logs (each must end with `exit code: 0`) and the axiom whitelist |
| `frontier.py` | Numeric frontier from the board; duplicate-id contradiction check; `--out` writes atomically |
| `prefix_freeze.py` | Byte-exact SHA256 prefix-freeze sentinel (`read_bytes`); detects CRLF/LF drift |
| `proof_trace.py` | Chronological proof-reasoning archive (`start/step/done/skip/invalidate/report/gaps`) with assumption cascade reopen |
| `pattern_triage.py` | Mechanical Breakthrough-Pattern 1–12 matching & Explore/Audit scaffold orthogonality check |
| `adjudicate_gate.py` | Isolated AD-1/AD-2 fail-closed dual-verdict gate, append-only `escalation-queue.jsonl`, deadend novelty gate |
| `subagent_dispatch.py` | Conflict-free waves that also respect active claims; proofs need an independent audit of those exact files, for that exact version of the node, before dependents start; `merge-check` compares the worktree's files with the starting commit |
| `guard_lib.py`, `worktree_state.py` | Shared code (not commands): strict input, locks, trace state, budget ledgers, and the worktree check |
| `auto_research.py` | Autonomous loop (`learn → candidates → decide → fanout → run`) with `--budget` 90% switch, no-progress breaker, parallel lanes & handoff |

**Not included:** the external components named in `notes/full-auto-spec.md`, such as
`net-policy-enforcer`, `fs-guard`, `invariant-hooks`, `verdict-recorder` and `log-writer`, and
`notes/design-blueprint.md`. Without the external guards, INV-2, 3, 5, 6, 7 and 8 are **not fully
enforced**, so math-autopilot must refuse duty. A project's own rules on human checkpoints and
independent review also take precedence over this suite.

Guard readiness is a hard prerequisite for math-autopilot: missing/unverified guards →
refuse duty, never self-build guards. Run everything with `python -I` (isolated, no
workspace shadowing), and verify with `python -I -m unittest discover -s tests -v`.
See `scripts/README.md` for exact commands and exit codes.

## 7. Version history

v3.0 (this release): full-English deploy layout; independent-thinking core in every skill;
deployable guard scripts; relative-path fixes; short descriptions with Do-NOT lines.
Details → `CHANGELOG.md` (including the recommended follow-up: frozen stable pattern IDs).
The v2.x Chinese lineage is archived upstream and is not shipped here.

## 8. License

Apache-2.0 — see [LICENSE](LICENSE).
