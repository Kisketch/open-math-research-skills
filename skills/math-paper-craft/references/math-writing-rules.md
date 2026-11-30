# math-writing-rules — Structural writing and prose polishing rules (math-paper-craft)

Load when: writing the main text (the four reverse questions, the six-part skeleton, the reverse outline, amsthm/notation) or polishing and final-draft checking (six-layer polishing, the seven mechanical lint checks, the de-AI negative checklist, the high-tolerance red-line review, content preservation, three-part output); v2.1 incremental triggers — mandatory reading when making qualitative claims about open-problem outcomes (the §12 four-way wording table) or writing machine-verification/formalization outputs into a paper (the §13 readability-reconstruction procedure); v2.2 incremental triggers — read the corresponding section when writing contest/short-paper abstracts (§14, the per-paragraph word-budget variant and the per-number consistency gate), stratifying final-draft red lines (§15), or running the three-layer verification loop before submission (§16).

## 1. The four reverse questions first (Research-Paper-Writing-Skills Pre-Writing Questions, math edition)

Answer all four before writing; write only once they are answered:

1. Why has this problem stayed open so long? (the real structure of the obstacle)
2. Why does this route have a chance of success? (its axis of difference from the failed routes)
3. What is the core new idea? (one sentence)
4. What is the strongest proven version? (the abstract may claim no more than this)

Cannot answer question 3 → go back to math-idea-forge; do not force the writing.

## 2. The one-vote veto gate (Orchestra AI-research-SKILLs, verbatim)

> "If you cannot state your contribution in one sentence, you don't yet have a paper."

If the one-sentence contribution cannot be stated, there is no paper yet — fill in the idea first; no decorative writing.

## 3. The math six-part skeleton (check arrow by arrow: "every arrow must hold")

Skeleton: problem background → limitations of existing methods (≤3 items) → core difficulty → key idea → result statement → contributions (3–4 items, mapped to section numbers).

| Part | Function | Common failure |
|---|---|---|
| Problem background | Land on the specific problem | Overly broad setup that never lands; a textbook-style opening |
| Limitations of existing methods | Why the existing routes fall short | Criticizing strawmen; listing literature without synthesis |
| Core difficulty | The real blocking point | Disconnected from the limitations part; the difficulty has in fact been solved |
| Key idea | This paper's new thing | A vague idea; mismatch with the core difficulty |
| Result statement | The precise theorem statement (the strongest proven version) | A statement stronger than the proof; imprecise quantifiers/conditions |
| Contributions | 3–4 items mapped to section numbers | Contributions decoupled from main-text section numbers; overloaded adjectives |

Companions: one paragraph, one message + the first sentence states the paragraph's message; discuss prior work around "the core difficulty actually solved"; the 5-sentence abstract formula — the Abstract is exactly five sentences, each labeled with its function (problem → core difficulty → key idea → result → significance and boundary), merged into a paragraph only after labeling.

After writing, check paragraph by paragraph: the previous paragraph genuinely paves the way for the next — **every arrow must hold**.

## 4. The reverse-outline two-level mapping hard gate (Research-Paper-Writing-Skills)

After finishing each section: extract the main thesis + each paragraph's topic sentence + each paragraph's evidence points → check the two-level mapping (topic sentence → thesis, evidence → topic sentence) → delete or rewrite any paragraph that fails to map.

## 5. amsthm / notation consistency

- Unified amsthm environments: theorem / lemma / proposition / definition / corollary share one numbering scheme (a single counter or clear grouping); references in the text match the environment numbers ("Theorem 3.1").
- Theorem-lemma presentation order by dependency: the depended-upon item appears first; a lemma follows immediately after the theorem that uses it, or the lemmas are collected into their own section — pick one and stay consistent throughout.
- The notation table: build a table of all symbols in the text (symbol / meaning / first occurrence) for mechanical lint item 5; the same object keeps the same name throughout — switching notation mid-paper is forbidden.
- Cross-reference conventions: `\ref` types match (theorem environments cite theorem numbers, sections cite section numbers).

## 6. Six-layer polishing (theorist-toolbox proof-readability; pass through layer by layer)

1. **Architecture**: the section structure serves the main line (the six-part arrows hold, the reverse-outline mapping passes).
2. **Signposting**: each section's first sentence tells the reader where they are and where they are headed ("This section proves…", "We now handle the edge cases").
3. **Line-level argumentation**: every inference step complete; announced steps = actual steps; the "obvious / easy" list re-checked one by one.
4. **Notation**: consistent with the notation table; no undefined symbols.
5. **Intuition**: an intuition follows each key theorem (never a substitute for the rigorous statement).
6. **Grammar**: spelling/grammar through the LTeX community fork.

## 7. The seven mechanical lint checks (script whatever can be scripted)

1. Cross-reference type check (`\ref` points to a matching environment/number).
2. Announced steps = actual steps ("in three steps" is exactly three steps).
3. Appendix restatements verbatim-identical to the main text (if a theorem statement is repeated in the appendix, diff shows zero differences).
4. The undefined-symbol audit (every symbol in the text locatable in the notation table or an earlier definition).
5. Zero occurrences of symbols outside the notation table.
6. Citation numbering continuity (`\cite` never dangles; numbering has no gaps).
7. Complete figure/table references (every figure / table is referenced in the text).

## 8. The de-AI negative checklist (awesome-ai-research-writing; modeled on Wikipedia's "Signs of AI writing")

- No em dashes (—) as parentheticals; use subordinate clauses / appositives instead.
- No `\item`-list argumentation; arguments must be coherent prose (especially theorem proofs).
- Avoid connective piling (chains of Moreover / Furthermore / Additionally).
- No noun possessives: METHOD's → the performance of METHOD.
- No contracted forms: it is rather than it's; do not rather than don't.
- Do not expand domain acronyms (LLM stays LLM).
- No self-added bold/italic emphasis.
- Watch for: promotional tone (revolutionary), hollow -ing (groundbreaking findings reshaping…), vague attribution (some researchers), rule-of-three piling.

## 9. High-tolerance red-line review (final-draft mode)

Presume the draft has already survived N rounds of polishing. Report only the three "must-fix" categories:

1. Logical gaps that block comprehension;
2. Terminology renames (conflicts with the notation table);
3. Severe grammatical errors.

Nitpicking of the "a fancier word would be better" kind is strictly forbidden. When clean, output the fixed line: **"[Check passed, no substantive issues]"**.

## 10. The content-preservation invariant (theorist-toolbox)

- Never alter mathematical content.
- On a suspected proof gap: **stop and report to math-idea-forge**; never quietly patch in a non-rigorous argument.
- Controversial edits (contradiction → direct proof, re-splitting lemmas, adding/removing assumptions): list proposals only, never execute; wait for the user's ruling.

## 11. The Chinese-English bilingual three-part output protocol (awesome-ai-research-writing)

- Part 1: the result text (the finished English draft).
- Part 2: the Chinese back-translation — sentence by sentence, so the author can check whether the meaning has drifted.
- Part 3: the Chinese change log — what changed, why, and which paragraphs were affected.

## 12. The four-way claim-strength wording table (v2.1 increment, injection mapping #9)

> ⚠️ Pattern-number note (added in the v2.3 revision): the pattern numbers in this section are **v2.1-era numbers** (old numbers from before the Breakthrough Pattern Library's v2.1→v2.2 library-wide renumbering); in the current library (the 564-line notes/breakthrough-patterns.md) **locate patterns by name**, never by number; for old→new mapping examples see the README §3.3 numbering note.

> Source: notes/breakthrough-patterns.md — breakthrough pattern 11, checklist item 4 "outcome labels not overstated (record improvement ≠ conjecture solved)" and breakthrough pattern 12's four-tier status labels (claim / machine verification / peer acceptance / human understanding). Case anchors (author+year+case): Alweiss–Lovett–Wu–Zhang 2019 (sunflower), Gilmer 2022 (union-closed sets), Romera-Paredes et al. DeepMind 2023 (the FunSearch cap set record), Novikov et al. DeepMind 2025 (AlphaEvolve), Daura Serrano et al. 2026 (LeBrun–Salamon), Alpöge 2026 (the RH/GRH claim).

When classifying the outcome on an open problem, the four labels are **forcibly distinguished and never mixed** — one conclusion carries exactly one label throughout the paper, and upgrading from a weaker label is forbidden:

| Label | Allowed claim | Forbidden upgrade | Case anchors |
|---|---|---|---|
| Fully solved | The original conjecture statement proven in full | (no upgrade ban at this tier, but the evidence must be machine_checked or above) | the Kahn–Kalai conjecture (Park–Pham 2022); Duffin–Schaeffer (Koukoulopoulos–Maynard 2020) |
| Decisive breakthrough | The first nontrivial improvement / first bound, **the same sentence states what remains open** | writing it as "solved the conjecture" | the sunflower bound's first change in 60 years w^w→(log w)^w — "a decisive breakthrough; the c^w conjecture remains open" (ALWZ 2019) |
| Record improvement | A construction/extremal record is broken; **state the record object and the old value→new value** | writing it as "proving/solving" the conjecture | the cap set n=8 record 496→512 is a record, not the cap set conjecture solved (FunSearch 2023); 4×4 matrix multiplication 49→48 multiplications, the 11-dimensional kissing number 592→593 (AlphaEvolve 2025) |
| Conditional result | Proven under an explicitly unproven assumption (a conditional/averaged version); **the assumption's name and its status are written down together with the conclusion** | deleting the assumption to state the result unconditionally | prove the log-averaged Elliott/Chowla intermediate proposition first, then assemble the main problem (Tao 2015 EDP; breakthrough pattern 6 allows conditional/averaged versions) |

Mandatory rules:

- **Not accepted ⇒ not counted as solved**: results at only the "claim/machine-verification" level without peer acceptance (the Alpöge 2026 RH/GRH claim — roughly 17 million lines of Lean verification passed, but the human-readable full proof is unpublished and community acceptance is in progress) must not take any "solved"-type label from the four categories; write "author claim, machine verification passed, peer acceptance in progress, not counted as solved" (written per breakthrough pattern 12's four-tier status labels; the machine-readable primary key remains the D2 six-tier mutually exclusive tags — mapping in breakthrough pattern 12).
- **Preprints are always marked "not peer reviewed"**: whenever citing or claiming a preprint result, annotate in the same sentence — Wang–Zahl 2025 three-dimensional Kakeya (no journal acceptance on record; check the community verification chain separately), Gilmer 2022 (no journal marker on the original arXiv page), Ji et al. 2020 MIP*=RE (a 160-page preprint), Daura Serrano et al. 2026 (arXiv:2610.06336), Alpöge released 2026-11.
- This table governs **problem-level classification** (outcome labels for open problems) and is orthogonal to evidence-ledger.md §6 claim-strength alignment (four-tier claim strength: sentence-level claims vs evidence); both layers must pass; the problem-level part of CP2 "trust tags layered with no mixing" executes per this table.
- Outcome labels in the abstract/contribution list must match the result statement in the main text; a single conclusion's label may not drift across the paper (the abstract says "solved" while the main text says "breakthrough" = CP2 fails).

## 13. The readability-reconstruction procedure (v2.1 increment, injection mapping #10)

> ⚠️ Pattern-number note (added in the v2.3 revision): the pattern numbers in this section are **v2.1-era numbers** (old numbers from before the Breakthrough Pattern Library's v2.1→v2.2 library-wide renumbering); in the current library (the 564-line notes/breakthrough-patterns.md) **locate patterns by name**, never by number; for old→new mapping examples see the README §3.3 numbering note.

> Source: notes/breakthrough-patterns.md breakthrough pattern 12 — "readability reconstruction" is a mandatory post-verification procedure (operation step 4, failure-mode countermeasure 3, checklist item 4 "a readability-reconstruction plan exists once verification passes"); the lesson from the Alpöge RH/GRH claim case: "machine verification passed ≠ human understanding" (2026; Granville and Radziwill criticized that the proof is still understood by no one — the only entry in the case collection without completed peer acceptance). Dual-representation comparison material: the alphaproof-nexus-results read-only material library (prose-proof comparisons for machine-solved Erdős problems). Closing linkage: math-verify-chain's "machine evidence + human-readable explanation" two-piece set (Tao ICM 2026: "a verified proof no one can explain should be regarded as incomplete").

**Trigger**: whenever `machine_checked` / `externally_verified` / `verified_by_computation` output or Lean formalization artifacts are to be written into the paper's main text/appendix, run this procedure before writing — machine verification passing grants no exemption (breakthrough pattern 12's mandatory procedure). Certificate-based exhaustive-search products (no prose proof exists) go through this procedure too: a certificate cannot replace a prose proof; add readability reconstruction per breakthrough pattern 12 (breakthrough pattern 10's failure-mode countermeasure).

**The procedure (the AI can follow it step by step)**:

1. **Input inventory**: get the conclusion's lemma dependency graph (the blueprint) and the formalization files from math-verify-chain; list each lemma's proposition statement, dependencies, and proof tactic path.
2. **Lemma-by-lemma reconstruction**: using the "prose proof ↔ formalization file" dual-representation comparison, write back two things for each lemma — the **motivation** (why the lemma exists, where it sits in the overall assembly) and the **elimination order** (the unfolding order in which key terms are controlled/eliminated, semantifying the tactic chain into mathematical steps).
3. **Dual-representation comparison**: diff the prose and formalized versions' statements and dependency structures lemma by lemma; on finding a weakened statement (trivially true), a silently swapped proof, or an added assumption → stop and report to math-verify-chain for re-review; never rewrite quietly (links to the §10 content-preservation invariant).
4. **Presentation-order restoration**: the presentation order follows "the depended-upon item appears first" (§5) and matches the blueprint dependency graph; announced steps = actual steps (mechanical lint item 2).
5. **Placement of machine-only artifacts**: tactic chains, certificates, and search logs stay out of the main text and become "machine-verification notes" (citing formalization file paths / certificate types and third-party re-verification entry points); the main text keeps only the prose proof.

**Acceptance gate (must pass before entering final)**:

- The prose proof is self-sufficiently readable without the formalization files (a reader can check it line by line without Lean); each lemma's motivation and elimination order have been written back; the "obvious/easy" spots re-checked one by one (§6 line-level argumentation).
- Lemmas that cannot be written back as prose → the conclusion is tagged "machine-verified, human-readable explanation missing"; under the two-piece-set rule it counts as incomplete and must not enter the abstract/contributions as an understood result.
- Reconstruction changes only wording, never mathematical content (§10 remains in force); the correspondence between the machine-verification notes and the prose proofs is traceable (lemma numbers match the blueprint dependency graph).

## 14. The abstract per-paragraph word-budget variant and the "abstract–main-text per-number consistency" gate (v2.2 increment, injection mapping §10.2 #7)

> Source: mathmodel-paper docs/writing-rules.md (the five-part abstract with per-paragraph word budgets and a writing-essentials table), mathmodel-exemplar SKILL.md (the general-specific-general three-part abstract formula + formula 8 "abstract numbers match the main text number by number"; counterexample: the abstract says "negatively correlated" while the main-text heatmap shows +0.27), math-modeling modeler references (the CUMCM five-part abstract, 600–900 words). This section is the **short-paper/contest variant** of §3's "5-sentence abstract formula"; long papers (journal/preprint) still follow §3 — pick one of the two variants per exit, never mix them.

**The five-part abstract (contest/short-paper variant, per-paragraph word budgets)**:

| Part | Budget | Writing essentials |
|---|---|---|
| ① Hook opening | 80–120 words | go straight into the problem itself; boilerplate openings forbidden |
| ② Method chain and novelty | 100–150 words | the method chain + one sentence of novelty |
| ③ Question-by-question results | 400–500 words | give results question by question, **decimal places matching the main text** |
| ④ Robustness | 60–100 words | write only robustness checks actually computed |
| ⑤ Conclusion mapping | 60–100 words | map the conclusions back to the problem; "of great significance"-style closers forbidden |

- The general-specific-general three-part form (the exemplar formula): the general paragraph gives the method-conclusion mapping; each question paragraph opens bold with "For question X", **each with ≥2 concrete numbers**.
- The CUMCM tier (600–900 words): background → problem → method → results → innovation, all five parts present.

**The abstract–main-text per-number consistency gate (mechanically checkable)**: every number in the abstract must be locatable in the main text/figures at the same value with the same decimal places; any mismatch = CP2 fails (the counterexample above is this gate's target); the §16 three-layer verification loop's item 2 executes this gate mechanically.

## 15. The red-line stratification principle (v2.2 increment, paired with the §9 high-tolerance review)

> Source: the mathmodel-exemplar patterns red lines and anti-pattern lists (mechanically checkable red lines go through scripts and the one-vote veto — page-limit overruns / missing keywords / abstract–main-text numerical contradictions / anonymity violations including PDF metadata), mathmodel-paper SKILL.md's pre-delivery red lines and the deai gate ("only exit code 0 counts as passing"). The §9 high-tolerance review text is unchanged; this section only defines the **stratification criteria**.

- **Mechanically scriptable red lines are always judged by script with the one-vote veto**: anonymity violations (including PDF metadata), page-limit overruns, missing keywords, abstract–main-text numerical contradictions (the §14 consistency gate), dangling citations, the seven mechanical lint checks (§7) — a nonzero script exit code blocks delivery; no human judgment, no "high-tolerance" exemptions.
- **Only judgment-call red lines enter §9's three must-fix categories**: logical gaps that block comprehension, terminology renames, severe grammatical errors — high-tolerance mode and the fixed pass sentence (§9's original text) unchanged.
- The stratification criterion: can the red line be written as a deterministic check (regex / diff / numeric comparison)? Yes → the script layer; no → the judgment layer. Both layers must pass before entering the disclosure-submission.md §8 master checklist.
- Same-lineage reviewer-side formulation: math-red-team references/referee-instruments.md §10's mechanical/minor/major stratification of review comments.

## 16. The three-layer verification loop script spec (v2.2 increment; the mechanized end point of evidence-bound)

> Source: mathmodel-exemplar SKILL.md's "solve first, write second" and the three-layer verification loop (the code runs → the paper cites its numbers → a checking script verifies the PDF text matches results.json; cf. check_papers.py: key numbers present in the PDF + the abstract-page number whitelist + control-character/anonymity scans). Continuing §11's three-part output protocol and D5: the three-part protocol handles "the author checking meaning"; this section handles "the machine checking numbers".

At writing close-out (final-draft mode), run the **three-layer verification loop** (an executable script spec; artifacts and logs stored in `writing/`):

1. **Numeric back-check**: grep the final-draft PDF text for each key number produced by the runnable code under results/ (same value, same decimal places); any missing or mismatched number breaks the chain and blocks delivery — the paper cites only code output; writing the paper first and inventing numbers later is forbidden.
2. **Abstract number whitelist**: the mechanized form of the §14 consistency gate — reconcile the abstract-page number set against main-text locations; any number outside the whitelist fails.
3. **Anonymity and hygiene scan**: control characters, author-identity leakage, missing AI disclosure (submission version).

- All three layers must pass before entering the disclosure-submission.md §8 master check; any layer failing → fall back to the §10 content-preservation invariant (report the gap; never quietly change numbers, never insert placeholders).

## Sources

Research-Paper-Writing-Skills (the reverse outline, Pre-Writing Questions, the output contract; last updated 2026-06, somewhat stale — methodology absorbed, no direct dependency install), theorist-toolbox proof-readability (six-layer polishing, mechanical lint, the content-preservation invariant, the `\unproven{}` macro), awesome-ai-research-writing (the de-AI negative checklist, the three-part back-translation, high-tolerance review; no license — methodology absorbed, wording rewritten), Orchestra AI-research-SKILLs (the one-vote veto gate, the 5-sentence abstract formula, citation discipline).

v2.1 incremental sources (§12/§13): notes/breakthrough-patterns.md (breakthrough pattern 11's checklist "outcome labels not overstated", breakthrough pattern 12 "readability reconstruction", and the representative cases: ALWZ 2019 sunflower, Gilmer 2022 union-closed sets, DeepMind FunSearch 2023 / AlphaEvolve 2025, Daura Serrano et al. 2026 LeBrun–Salamon, the Alpöge 2026 RH/GRH claim — case facts taken from the case collection, not independently verified by this suite, credibility limits preserved as stated); the alphaproof-nexus-results material library (prose-proof ↔ formalization comparisons, read-only material); Tao ICM 2026 (the two-piece-set close-out, linked via math-verify-chain's closing section).

v2.2 incremental sources (§14/§15/§16): mathmodel-paper docs/writing-rules.md (the five-part abstract's per-paragraph word budgets and writing essentials, ◆ normative source); mathmodel-exemplar SKILL.md and patterns (the general-specific-general three-part formula, formula 8's abstract per-number consistency gate, mechanical red lines judged by script with the one-vote veto, the "solve first, write second" three-layer verification loop / check_papers.py, ◆ normative source); math-modeling modeler references (the CUMCM five-part abstract, 600–900 words, ☆); awesome-ai-research-writing (the three-part back-translation, already in §11); — entries in this section carry three-tier evidence-strength annotations from v2.2 onward (★ ≥5 sources / ☆ 2–4 / ◆ normative source; the mathmodel-exemplar patterns convention), i.e. the ready-made instances injected by "exemplar-library organization" (the shelving rules' canonical home is math-research-desk references/wiki-layers.md §8.1).
