# prove lane: Lean proof-development detailed rules

> Load when: writing proofs in the prove lane. Carries SKILL.md steps 4/5.
> Sources: lean4-skills (search the library before proving, the bounded loop, gap-by-gap filling, proposition immutability), lean-lsp-mcp (the five-step decision tree, multi_attempt), mathproof-skill (the hypothesis ledger, certified refutation, fidelity), theorist-toolbox (the AlphaProof five phases, mechanistic verifiability), leanprover-community repl, ARIS proof-orchestrator (goal freeze / handoff package), MathOverflow (Snyder) and Buzzard practice, alphaproof-nexus-results (optional).

## 1. Search the library before proving (hard gate, before any proof attempt)

1. You must run **≥2 search tools** and record which path worked (gate source: the lean4-skills hard rule; no coverage quantification — claims like "60% of axioms already have theorems in mathlib" have no reliable statistical source and serve only as directional motivation).
2. **The five-step search decision tree** (lean-lsp-mcp, execute in order):
   - Local existence → `lean_local_search`;
   - "I need a lemma saying X" → `leansearch` (natural language);
   - Search by type pattern → `loogle` (e.g. `|- tsum _ = _ * tsum _`);
   - Concept to Lean name → `leanfinder` (semantic search);
   - "What can close this goal" → `hammer_premise`.
3. **After finding a name you must verify with local_search + hover to see the signature** — if the signature does not match the goal, do not apply it directly.
4. General-mathematics literature search (paper-level precedents) goes to math-seminar; citations go through its register (D6).
5. Pitfalls: external search (leansearch/loogle/leanfinder/hammer) is rate-limited to 3 requests/30 seconds — local first (`LEAN_LOOGLE_LOCAL`); local Loogle is Unix-only (Windows needs WSL) and indexing takes about 13 GiB of memory; run `lake build` manually before starting the MCP to avoid timeouts.

## 2. The AlphaProof five-phase pipeline (theorist-toolbox)

1. **Formalize**: first write the exact formalized statement of the hypotheses and conclusion, making implicit assumptions explicit.
2. **Retrieve**: list the theorems you will cite and confirm one by one that they "have a public source" (the level of having a Wikipedia page or being taught in an undergraduate course); lemmas that fall short of a public source must be proven within this project.
3. **Generate**: decompose into sub-assertions, prove each independently, then assemble; at assembly time check one by one that the hypotheses at each call site are satisfied.
4. **Verify** → 5. **Iterate**: on failure **do not patch — switch paths**; repeated small fixes at the same proof position are an antipattern.

Planning rules: **the hardest step first**; prove the n=1 special case first as scaffolding, and **label explicitly** that it is scaffolding, not the main proof.

## 3. The hypothesis ledger and cost audit (mathproof-skill)

1. Register three items per hypothesis: source, strength, cost.
2. **The seven-item cost audit** (go through item by item):
   - Consistency: exhibit an instance satisfying all hypotheses;
   - Non-circularity: hypotheses implying the goal are forbidden;
   - Scope-collapse detection (combinations like "PSD + nilpotent ⇒ A=0" that trivialize the proposition);
   - Strength: **an unused hypothesis is a signal the proof is wrong**;
   - Downstream fit;
   - Quantitative cost (e.g. the bound failing when the condition number 1/μ degenerates);
   - Reachability.
3. hard-to-reach condition elimination ladder: `drop` (delete it, rerun, and find the breaking step) → `derive` (derive the proof from a checkable condition) → `replace` (swap in a computable sufficient condition and state what is lost) → `keep labeled` (keep it, labeled explicitly in the adjudication).
4. **Adding a hypothesis forces proving a nonemptiness witness** `∃ x, hyp₁ x ∧ … ∧ hypₖ x` (guards against vacuous truth under contradictory hypotheses).
5. Automatically scan AI-generated proofs for implicit unproven assumptions and output one of three states: **proven / conditionally true ("if hypothesis X (unproven) then Y") / unverified**.

## 4. The bounded exploration loop (lean4-skills bounded loop)

1. Without a complete workflow, do only **one bounded pass**: read the goal → ≤2 searches → the tactic cascade `rfl→simp→ring→linarith→omega→exact?→apply?→grind→aesop` → verify.
2. Read before writing (lean-lsp-mcp): each step starts with `lean_goal` (status has three states: goals / complete / no_goal_at_position) + `lean_diagnostic_messages` (category='linter' is style noise that does not block compilation; 'sorry' marks unproven declarations; "no goals to be solved" = delete the superfluous tactics); for large files pass `timeout_s` and poll with `partial:true` instead of erroring.
3. repl JSON protocol: first send `{"cmd": "theorem t : P := by sorry"}`, take the state number from `sorries[].proofState`, advance with `{"tactic": "...", "proofState": N}` one at a time; empty goals means the proof is done; the `env` number lets you backtrack and open multiple branches. Pitfalls: tactic mode self-labels experimental and term-mode sorry produces no proof state — the proof-backfill stage needs a manual fallback.
4. set_option combos for large proofs: `maxHeartbeats 0/200000`, `maxRecDepth 4000`, `synthInstance.maxSize 128`, `relaxedAutoImplicit false`, `autoImplicit false`.

## 5. Blocked-Goal Triage (stuck triage)

1. First classify the blocker into the **fixed category table** (frozen at kickoff; no ad-hoc additions or deletions):

   | Blocker category | Disposition |
   |---|---|
   | Missing lemma | Go back to §1's five-step decision tree to search the library |
   | Type or representation mismatch | Change representation or generalize |
   | Missing intermediate assertion | Split into subgoals |
   | Hypotheses insufficient or unused | Go back to §3's hypothesis-ledger audit |
   | The proposition itself is suspect | Go back to the entry's certified falsification pre-check (SKILL.md step 1 / lakatos-loop §2) |
   | Beyond automation's reach | Escalate to humans |

2. Test at most **3 low-cost candidates**; **2–3 same-cause failures mean switch strategy**; **a single goal over 15 minutes forces escalation** (report and switch routes or hand to humans).
3. `blocker_signature` prevents spinning: the same blocker signature must not retry the same pattern without new evidence.
4. Stuck branches: first run a counterexample pre-review via Gowers' seven methods (table in `references/lakatos-loop.md` §8), confirming the proposition has not been falsified before further investment.

## 6. Fill gaps one at a time (lean4-skills)

1. For multiple gaps, **enumerate all of them into TODOs** first, then fill one by one. Use the prompt verbatim: "**Fill in Sorry #01. DO NOT MOVE ON TO OTHER SORRY'S BEFORE THIS ONE IS FILLED.**"
2. **Compile immediately after each fill** to verify.
3. At most 3 candidates per gap, diff ≤80 lines; 0/3 passing means skip or dig deeper and escalate.

## 7. multi_attempt strategy screening (exploration and commitment separated)

For one proof position, submit an array of candidate strategies at once (e.g. `["simp","ring","omega"]`); each returns its goal state and diagnostics; **write it down only after selecting** — trial-and-error submissions one by one are not allowed.

## 8. Routine outsourcing and quick idea checks (MathOverflow Snyder battle-tested phrasings + Buzzard)

1. **Quick idea check**: when the user says "I think I can prove X using idea Y", the AI specifically checks for missed subtle conditions or extra hypotheses — the highest-frequency use.
2. **Routine lemma outsourcing**: lemmas that are "routine for others but unfamiliar in your area" can be proven by the AI, but **must be verified before you cite them**.
3. When the AI explains proofs poorly, **ask it to explain the argument through concrete examples**.
4. Error-type awareness: the AI makes "human-collaborator-style recognizable errors" (missing technical hypotheses, citing wrong literature conclusions); stay especially alert when it actually only says "Y holds if hypothesis X (unproven)" — mark it conditionally true per §3 item 5.
5. Expert asymmetry (Buzzard): expert mode allows high-leverage quick gap-filling/finding constructions/finding counterexamples, but **traceability is a hard requirement: any AI result without a checkable derivation path is downgraded to an `unverified` lead and must not enter the formal argument chain**.

## 9. Proof-status classification and handoff

1. Correctness audit five-way classification: `proved / imported / conjectural / repaired / unsupported` — annotate every lemma and theorem in PROOF_DRAFT.md item by item (draft-level audit classification, not acceptance labels).
2. fidelity table: informal ↔ Lean term ↔ faithful/instance/partial/unfaithful, compared item by item; **instance-level formalization only suffices to refute a universal proposition and never suffices to prove it**.
3. Line-by-line mechanistic verifiability (theorist-toolbox): before writing each line, ask "could this step in principle be encoded into Lean without adding new hypotheses"; pair it with a Lean sorry skeleton as a diagnostic tool (where encoding fails is exactly where the proof has gaps; it benefits you even without a compiling build); mark unproven steps explicitly with the `\unproven{...}` macro.
4. When stuck, produce the "**minimal isolated obligation**" handoff package: a self-contained prompt (with all definitions and proven facts) + the `END_GPT_PRO_OUTPUT` completeness marker + a source list.
5. After the draft is complete, hand it to **math-verify-chain** for four-tier acceptance (L1→L4); this lane only guarantees "zero known-gap awareness" (all sorries enter the TODO list) and **never self-applies acceptance labels**.

## 10. The counting-inequality mechanization paradigm (optional; alphaproof-nexus-results read-only material)

- Reduce "proving f(n)→∞" to explicit numeric inequalities: define a family of counting functions, prove local lemmas one by one, collect all inequalities in a `have` chain, and close with `omega`.
- The "local→global" template: verify the polynomial inequality pointwise for each window, then sum.
- Dual-representation learning: read the PDF prose proof first, then cross-check against the Lean file.

## 11. Output contract

`proofs/PROOF_DRAFT.md` (provenance header + fidelity table + hypothesis ledger + five-class status classification + the three-state list of implicit assumptions) + the Lean project (immutable statements with frozen version numbers + the sorry skeleton + the TODO fill list; Generated/ and ManuallyProved/ in separate directories, see D3/D4) + the handoff package (when stuck) + dead ends written to `conjectures/deadends.md` (a one-line lesson).

## 12. Lean file writing conventions (v2.2 increment pointer)

Load when: creating/modifying `.lean` files (file header/docstring, import grouping, naming, namespace layout, deprecation aliases) or configuring the lakefile and CI → references/lean-file-conventions.md (the Mathlib style guide + official project templates + Audit.lean/#guard_msgs + lean-action CI + the full grep-import replay table). This file governs only **proof advancement**; lean-file-conventions.md is the sole canonical text for file-layer conventions, and acceptance-adjudication semantics still belong to math-verify-chain references/lean-grading.md.
