# ToT/GoT search layer detailed rules

> Load when: divergence or pruning is needed. Carries SKILL.md step 3; when evaluating for pruning, tag each branch's obstruction type and reroute per §10.
> Sources: princeton-nlp/tree-of-thought-llm (the BFS main loop, propose/sample, the three-tier assessment and value_map), spcl/graph-of-thoughts (the GoT operation set and Prompter), leanprover-community repl (env-number backtracking).

## 1. The ToT BFS main-loop skeleton

1. Node = an intermediate proof/attack step (thought).
2. The main loop = BFS layer by layer: **generate candidates → assess and score one by one → take top-k by descending score to prune**.
3. Finally selected candidates run one **independent binary check** (valid/invalid), separate from scoring.

## 2. Dual generation modes, switched by phase

- `propose`: a single prompt enumerates multiple candidate steps in order — saves tokens; fits structured derivation and the convergence phase.
- `sample`: n independent samples — fits the divergence phase of open-ended proof strategies.

## 3. The sure / likely / impossible three-tier assessment

- **Three qualitative tiers are more stable than numeric scoring**; pair each tier with one few-shot example before assessing.
- Mathematical semantics: "proven lemmas + whether the remaining goal state looks likely to lead to a complete proof".
- Mapped numbers are **for pruning order only**; copy the official value_map verbatim = `{'impossible': 0.001, 'likely': 1, 'sure': 20}` (princeton-nlp/tree-of-thought-llm `tot/tasks/game24.py`; impossible takes a small nonzero value to prevent log(0)).
- few-shot templates (illustrative format; fill in per the concrete problem):
  - sure: "X₁ and X₂ proven; the remaining goal follows exactly by directly combining the two → sure";
  - likely: "the remaining goal is a polynomial inequality chain; existing tactics will most likely close it → likely";
  - impossible: "an analytic estimate of unknown type must be proven first, beyond the current toolbox → impossible".

## 4. Explicit state advancement

Per-step output format: "**new conclusion (remaining: unproven propositions / conditions to verify)**" — the evaluator need not recompute history.

## 5. Backtracking: repl env numbering opens multiple branches

- Backtracking = referencing an earlier state number to **open multiple branches from the same premise and explore in parallel**, rather than retrying linearly.
- repl JSON protocol: first send `{"cmd": "theorem t : P := by sorry"}`, take the state number from the response's `sorries[].proofState`, advance with `{"tactic": "...", "proofState": N}` one at a time; the `env` number can return to any earlier state to open branches (repl details and pitfalls in `references/prove-lane-lean.md` §4).

## 6. Equivalent intermediate-state cache dedup

The same lemma state recurring → reuse it from cache or assign 0 directly, saving evaluation calls.

## 7. GoT (the graph is not a tree)

- Multiple predecessors sharing one successor = dependency merging; the branch structure upgrades to a graph.
- **Aggregate**: merge multiple lines of thought (several partial lemmas → synthesize a stronger intermediate result).
- **ValidateAndImprove(num_tries=3)**: validate → on failure improve → revalidate, at most 3 times; still failing loops back.
- **KeepBestN**: keep only the best N branches, suppressing branch explosion.
- Full operation set: Generate / Aggregate / Refine / Improve / ValidateAndImprove / KeepBestN (spcl/graph-of-thoughts).

## 8. The Prompter's five prompt classes (template system)

`generate_prompt` (divergent candidates) / `aggregation_prompt` (merge lemmas) / `improve_prompt` (refine proofs) / `validation_prompt` (check derivations) / `score_prompt` (compare candidates).

## 9. JSON thought graph to disk (replayable research log)

Append-export `conjectures/thought-graph.json` each step; node structure:

```json
{"id": "t-017", "thought": "…", "score": 20, "validity": "sure|likely|impossible|valid|invalid", "obstruction_type": "none|Constant divergence / averaging collapse|Rigid hypotheses lock up induction|Degenerate/sticky configurations defeat the estimates|The general case unreachable in one step|Only an auxiliary object is missing|The tools fail collectively|Invariant equivalence fails|No structural entry point|Combinatorial explosion / proof size overrun", "cost": 3, "parents": ["t-011", "t-012"], "pruned": false, "prune_reason": ""}
```

- Pruning must carry `prune_reason`; the file carries a provenance header (D3).
- Purpose: across sessions you can replay "why this branch was taken at the time", for math-red-team audits and reuse in follow-up attack briefs.
- The node schema adds `obstruction_type` (the obstruction-type tagging field): when evaluating for pruning, tag each branch with the obstruction type it hit; the tags persist with this JSON thought graph for audit replay; for the enumeration and rerouting rules see §10.

## 10. Obstruction-type tagging and rerouting by the pattern library (interfaces with breakthrough-patterns.md)

> Source: `notes/breakthrough-patterns.md` usage instruction item 1 (diagnosis) + design blueprint §9.3 injection #6. Representative cases (author + year + case): Piccirillo 2020 (Conway knot non-sliceness), Wang–Zahl 2025 (three-dimensional Kakeya; no journal acceptance on record), Tao 2015 (Erdős discrepancy problem).

> ⚠️ Pattern-number note (added in the v2.3 revision; registered as a v2.4 gap-fill): the pattern numbers cited by this section's rerouting arrows are **v2.1-era numbers** (old numbers from before the library-wide renumbering v2.1→v2.2; go by the pattern names noted after the arrows). The current library (the 564-line notes/breakthrough-patterns.md) locates patterns **by pattern name**, not by number — tool failure→Pattern 7 two-way translation; hypothesis lock→Pattern 7 two-way translation, the "relax–recycle" sub-pattern; configuration degeneracy→Pattern 5 structure reassembly (counterexample structure theorem + framework upgrade + layered exclusion); missing auxiliary object→Pattern 4 dedicated construction of nearby symmetric structures; for old→new mapping examples see README §3.3 numbering notes.

- **Mandatory tagging when evaluating for pruning**: fill `obstruction_type` per branch; the enum values are the **Blocker labels of `references/lakatos-loop.md` §14's mapping table, verbatim** (9 rows, e.g. `The tools fail collectively` / `Rigid hypotheses lock up induction` / `Degenerate/sticky configurations defeat the estimates` / `Only an auxiliary object is missing`), plus `none` for a branch with no blocker — the enum value **is** the §14 table row word for word, so duty-loop §8 step 1's "mechanically execute §14" matches enum value to table row without translation (v2.5 revision round: the pre-revision enum labels were `tool-failure` / `hypothesis-lock` / `configuration-degeneracy` / `missing-auxiliary-object`; the 1:1 old→new mapping is tool-failure→The tools fail collectively, hypothesis-lock→Rigid hypotheses lock up induction, configuration-degeneracy→Degenerate/sticky configurations defeat the estimates, missing-auxiliary-object→Only an auxiliary object is missing, so pre-revision thought-graph.json records stay readable).
- **On a hit, reroute — do not deepen the search in place**: branches hitting an obstruction type reroute per the pattern-library mapping — `The tools fail collectively`→Pattern 1 (equivalent translation); `Rigid hypotheses lock up induction`→Pattern 4 (relax-and-recycle); `Degenerate/sticky configurations defeat the estimates`→Pattern 5 (counterexample structure theorem); `Only an auxiliary object is missing`→Pattern 7 (dedicated construction); example rerouting moves: change measure / change representation / relax and recycle / dedicated construction. For the full mapping and triage order (first check the pattern's operation steps and checklist, then fall to the math-research-desk saturation escalation ladder tier) see `references/lakatos-loop.md` §14.
- **Persistence and audit replay**: `obstruction_type` and the rerouting destination persist with `conjectures/thought-graph.json` (§9); across sessions you can replay "why the reroute happened at the time", for math-red-team audits and reuse in follow-up attack briefs; new branches created by rerouting enter §3's three-tier assessment normally, without inheriting the original branch's score at a discount.
