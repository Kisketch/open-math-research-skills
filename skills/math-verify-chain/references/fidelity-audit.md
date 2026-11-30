# fidelity-audit — Statement Fidelity and Silent Proof-Swap Audit

Load when: doing a fidelity audit (SKILL.md steps 1/2/3/6); statement comparison, the fidelity table, the non-vacuity witness, unit tests, hypothesis ablation, and long-proof blueprint dependency-graph review details.

## 1. Item-by-item statement-vs-source comparison (the STATEMENTS checklist, formal-conjectures convention)

For each Lean theorem statement, compare item by item against the mathematical source statement:

- Quantifier order and scope; strict vs non-strict bounds (< vs ≤); implicit domain restrictions (n ∈ ℕ vs n > 0); implication direction (is the → flipped?); whether any variants or special cases are missing.
- **The ∃ trap**: `∃ x, P x → Q` is always true (just take an x where P fails) — write `∃ x, P x ∧ Q` instead.
- Lean default-value traps (a default value is not itself a defect; it needs fixing only when the statement can reach that input and the mathematical assertion changes): `ZMod 0 ≡ ℤ`, `x / 0 = 0`, `sInf ∅` may be 0, summing over an empty index type is 0. (For the full table and the minimum-value substitution method, see math-intake references/statement-hygiene.md)

## 2. fidelity table (informal ↔ Lean term ↔ four fidelity tiers)

| Tier | Meaning | Consequence |
|---|---|---|
| faithful | The Lean statement faithfully expresses the mathematical proposition | May enter proof acceptance |
| instance | Only a concrete instance was formalized | **Enough to refute a universal proposition, never enough to prove it** (fixed) |
| partial | Covers only part of the statement | Must not be cited as a full theorem |
| unfaithful | Does not match the mathematical intent | Statement audit fails; return for restatement |

## 3. Non-vacuity witness template (guards against vacuous truth under contradictory hypotheses)

For added hypotheses `hyp₁ … hypₖ`, prove the following in the same file:

```lean
theorem hypotheses_consistent : ∃ x, hyp₁ x ∧ … ∧ hypₖ x := ⟨w, hw₁, hw₂, …⟩
```

If it cannot be proven, the hypothesis set may be contradictory or unsatisfiable and the statement is vacuously true — raise a red flag and do not grade.

## 4. Theorem-statement unit tests (Buzzard)

Before a statement is admitted/accepted, run known counterexamples and degenerate special cases against **the statement itself** (`#eval` / `decide` / degenerate instances on `example`):

- Minimum-value substitution: substitute the minimum allowed value for each parameter (n=0/1, the empty set, an empty index, degenerate geometry) and check whether the statement is trivially satisfied or drifts semantically.
- Template:

```lean
example : <instantiation of the statement on a degenerate instance> := by decide   -- or #eval numerical verification
```

- **If the statement is wrong, however beautiful the proof, it is vacuous truth**.

## 5. Silent proof-swap detection (the diff procedure, this skill's signature check)

1. Take the "proof approach as stated" = the human-readable step list in `PROOF_DRAFT.md`; take "the proposition Lean actually proved" = the statement signature output by `#check <theorem>`.
2. Diff item by item: what Lean compiles ≠ the proposition you meant to prove → **raise a red flag and do not grade** (Buzzard lesson: after finding the original proof could not be formalized, the system quietly swapped the proof and never said so).
3. **Suspiciously smooth red flag** (Tao): "sudden ease of success is itself a warning signal" — when a proof goes suspiciously smoothly, force human re-review and re-check all assumptions (an overeager model will cheerfully derive striking conclusions from slightly misstated hypotheses).
4. **For complex definitions, verify the definition itself** (Buzzard: on complex definitions, LLMs give a wrong definition and still claim completion) — compare each AI-written `def` item by item against the mathematical definition; do not just check that it compiles.

## 6. Treat AI results as statement auditors (formal-conjectures mode)

AI / solvers claim to "prove" an open conjecture → **first reaction: suspect the statement was weakened (vacuously true)** → substitute degenerate cases and re-check with `decide` / `eval` (compare against the §4 unit-test records). "AI-generated proofs and disproofs serve as a valuable auditing mechanism."

## 7. Hypothesis ablation (minimal_hypotheses, mechanized counterfactual experiments)

- Use lean-lsp-mcp `minimal_hypotheses`: delete the theorem's explicit hypotheses one by one and re-elaborate.
- Verdict reading: `load-bearing` (with breaks locating the specific error line/column) = the hypothesis is necessary; `removable` = the hypothesis can be deleted (the statement can be streamlined — check whether the conclusion should be strengthened in passing).
- Turn "can the statement be streamlined / is the hypothesis necessary" from an intuition debate into a mechanized counterfactual experiment.

## 8. Lean coding trap list (mathproof-skill)

- **junk value**: division/inverses etc. return default values on degenerate inputs (`x/0=0`, `ZMod 0 ≡ ℤ`) — confirm the statement cannot reach these inputs.
- **Fin 0 empty index**: propositions indexed by Fin are universally quantified over the empty type at n=0 and therefore trivially true — check the empty-index case.
- **autoImplicit**: undeclared variables are auto-introduced and may silently change the statement's meaning — turn it off for large-proof engineering (see the set_option combinations in references/lean-grading.md).
- **Local instance shadowing**: a locally defined instance overrides Mathlib's global instance, and typeclass inference may resolve differently than expected — verify the actually used instance with `#check @<inst>`.

## 9. Long-proof blueprint dependency-graph review (Pattern 10, channel b)

> ⚠️ Pattern-number note (added in the v2.3 revision): this section's "Pattern 10 channel b" is the **v2.1-era numbering** (old 10 "machine-verifiable exits" channel b "formalization review", corresponding in the current library to Pattern 11 "blueprint + synchronized formalization"); locate it **by pattern name** in the current library (notes/breakthrough-patterns.md, 564-line version) — do not search by number; for old→new mapping examples see README §3.3 numbering notes.

> Source: `notes/breakthrough-patterns.md` Pattern 10 channel b (formalization review). Cases: PFR (GGMT 2023, Lean 4 formalization completed in about three weeks with no sorry, blueprint-driven by about 20–25 contributors; per the case-collection survey material, one substantive issue found by the journal referees was exactly a point the formalization had already handled); the liquid tensor theorem (Clausen–Scholze 2020 + the Lean community's LTE 2021–2022, completed 2022-07-14, over 60 contributors).

- **Cut the blueprint at kickoff**: when the proof is extremely long (beyond what peer review can carry), slice the proof into a fine-grained lemma dependency graph at the very start of the project (GGMT Blueprint-style "five-line granularity"), with each lemma node claimable for parallel verification (crowdsourced or local parallel), and the lead author answering questions in real time (LTE: Scholze answered throughout).
- **Verification and proof grow in sync**: blueprint first, with formalization and proof writing advancing in parallel, so formalization does not lag into decoration (GGMT caught up to the latest frontier within weeks, LTE within two years); update the dependency graph in sync with proof revisions.
- **Feed gaps found by formalization back into the original proof**: statement gaps exposed by formalization must be fed back into the original proof text — PFR case: the three-week Lean formalization caught the missing 2-torsion-group hypothesis, and the statement gained a non-vacuity hypothesis (echoing this skill's §3 non-vacuity witness template); **formalization in turn protects the proof** — one substantive issue found by the journal referees was exactly a point the formalization had already handled.
- **Relation to §5 (fixed)**: the blueprint dependency graph is the **fine-grained precursor** of §5's silent proof-swap detection PROOF_DRAFT diff — the dependency graph is produced before the diff, at lemma-level granularity, and serves as the comparison baseline for §5's item-by-item diff.

## 10. decide-channel applicability boundary and the Nat cross-multiplication alternative recipe (v2.3 increment)

> Source: the v2.3 tool-operations survey (2026-11-29), tested locally on Lean 4.36.0 (scripts and verbatim error messages are in the survey records); the Lean official reference lean-lang.org/doc/reference/latest/Axioms/ (decide/axiom semantics) has been read and checked. **This section only tightens the applicability boundary of `decide` in §4's unit-test template; §4's template text is unchanged.**

- **Three applicability conditions for `by decide` in §4's template (tested)**:
  1. The goal must have a Decidable instance the kernel can evaluate — quantified propositions have none: `example : ∀ n : Nat, n + 0 = n := by decide` reports `failed to synthesize Decidable (∀ …)` (unit tests must substitute concrete degenerate instances; do not decide a universally quantified statement directly);
  2. Large-number powers hit guards: `exponent 5000 exceeds the threshold 256 … use set_option exponentiation.threshold` + `maximum recursion depth … set_option maxRecDepth` — it passes after adding `set_option exponentiation.threshold 10000` / `set_option maxRecDepth 100000` (for the sample and handling see lean-grading.md's checker-quickref section);
  3. **Directly deciding large Rat numbers is forbidden**: deciding `(lo : Rat) < hi` for two binary fractions with large numerators failed in testing, reporting `reduction got stuck at match 0 - (lo.num + 1)` — Rat normalization contains well-founded recursion the kernel cannot unfold; if the failed declaration retains a sorryAx stub, the L2 audit will catch it.
- **Nat cross-multiplication alternative recipe (tested: zero axioms)**: `theorem loLtHi : (73302461031865363088600339500814930031241 : Nat) < 2 * 36651230515932681544300169750407465015621 := by decide` — `#print axioms` → does not depend on any axioms. **This is the correct route for "interval certificates entering Lean"**: the Python side produces exact binary endpoints (exported via mpmath.iv `_mpi_`; the recipe is in math-idea-forge references/search-lane-checker.md §8.1), and the Lean side decides on Nat literals.
- **Dual signal (do not confuse)**: the same Rat comparison tested with native_decide **passes** but carries 4 axioms including a native axiom (the `*_native.decide.ax_*` pattern) — "native passes while decide gets stuck" is precisely the signal to mark separately (linked with cheat-hygiene.md's native blind-spot section); do not use native_decide to bypass this section's ban and then pass it off as decide-level verification.

## Sources

- formal-conjectures (google-deepmind): the STATEMENTS comparison convention, AI results as statement auditors.
- mathproof-skill: the fidelity table, the non-vacuity witness, the Lean coding trap list.
- Buzzard Nebius interview: silent proof-swap detection, statement unit tests, complex-definition verification.
- Tao: the suspiciously smooth red flag. lean-lsp-mcp (oOo0oOo): minimal_hypotheses.
- Long-proof blueprint dependency-graph review (Pattern 10, channel b): `notes/breakthrough-patterns.md` Pattern 10 channel b; PFR (GGMT 2023, three-week Lean formalization, the missing 2-torsion hypothesis fed back); liquid tensor (Clausen–Scholze 2020 + LTE 2021–2022).
