# Review Toolbox (gatekeeper checklist · referee report template · DA protocol · memo · triage · failure checklist · AUDIT seven sections)

Load when: writing the referee report, running the gatekeeper scan, the DA concession protocol, the rejection memo, triage triaging, or writing the AUDIT audit report (SKILL.md steps 1/2/4/5/6 and step 7's AUDIT seven-section format); v2.2 increment — review-output discipline and comment layering (§10) execute together with writing the referee report.

## 1. Quick-opinion gatekeeper checklist (first stage of the two-stage review, cheap quick scan)

- Quick-scan three items: ① **suitability** — is the manuscript within the agreed scope and does it match the target outlet; ② **veto items** — the main statement is wrong (quantifier/bound/domain errors), the core lemma is circular (the lemma depends on the conclusion it is supposed to prove), clearly beyond the agreed scope; ③ **completeness** — are the necessary materials (statements, proofs, verification reports) all present.
- **If the gate fails, return it directly, no deep review** (saves the deep-review budget); the return note states which veto items were hit. Review-authority layering follows the Mathlib pattern: the gatekeeper (reviewer) need not be the deep reviewer (maintainer).
- **Keep the review confidential throughout** (journal referee ethics): the manuscript enters only the user-consented controlled review loop; do not share it with any party outside the loop, do not use its unpublished material, do not upload it to public databases or third-party services without consent.

## 2. Full referee report structure template (second stage)

1. Stance statement (verbatim): **"Start from the assumption that the work is broken somewhere"**.
2. Overall score 1–10 + verdict three states (ready / almost / not-ready; finally mapped by code, rules in adversarial-protocol.md §4).
3. Weakness list ranked by severity: each entry = severity + file:line evidence + minimal fix; weakness statements without file:line do not count.
4. Five-dimension scoring (each dimension 1–10, **start from 5 and cite evidence for any move**; mechanism arguments may get 8–9 but must be labeled "mechanism-based, not yet confirmed by data"): **proof rigor / novelty / clarity of exposition / related-work coverage / scope honesty**.
5. 25-question adversarial self-review (§3).
6. **CRITICAL short-circuit**: on finding a problem that "warrants rejection on its own and cannot be repaired within the project's lifetime" → output the rejection conclusion immediately and skip the remaining scoring — **don't decorate a rejection**.

## 3. 25-question adversarial self-review (5 questions per dimension; answer each with in-text evidence, labeled pass / needs revision / needs new proof)

**Proof rigor**
1. Does every theorem have a complete proof path, with no undeclared lemma citations?
2. Is there circular reasoning or a hidden assumption (a condition the proof uses but the statement does not list)?
3. Do the key steps have a justification for swapping the order of limits/sums/intersections?
4. Do the Lean/verification-report conclusions match the statements in the text verbatim (guard against silent proof swaps)?
5. Does the proof hold for degenerate cases (empty set/zero parameters/boundary)?

**Novelty**
6. Is the axis of difference from the nearest-neighbor precedent stated explicitly (not just "the title differs")?
7. Has the core idea already been realized in literature the author cites themselves?
8. Is the result a "new theorem" or a "new arrangement of a known theorem" — does the strength claim match it?
9. Is there concurrent work that was not searched for (was the search boundary recorded)?
10. Is the technical contribution the same thing as the claimed contribution?

**Clarity of exposition**
11. Does the notation table cover all symbols in the text, with no undefined symbols?
12. Does the theorem-lemma presentation order match the dependency order (used first ⇒ proved first)?
13. Are intuitive explanations and rigorous statements separated, neither passing itself off as the other?
14. Can every proof step be checked independently (the reader need not mentally fill in skipped steps)?
15. Does the strength claimed in the abstract/introduction match the strength proved in the body?

**Related-work coverage**
16. Are textbook-standard results cited to their sources, or treated as self-evident?
17. Are all citation entries retrieved programmatically, with stable identifiers (D6)?
18. Does every citation actually support the claim attached to it (no overclaiming)?
19. Are preprints labeled "not peer-reviewed"?
20. Do "nothing found" conclusions qualify the search boundary?

**Scope honesty**
21. Are special-case results written up as general results (scope overclaiming)?
22. Are unproved parts labeled explicitly (conjectural / unproven) rather than mixed in?
23. Is the assumption list minimal and each assumption actually used (an unused assumption is a signal the proof is flawed)?
24. Does numerical evidence come with all three of precision/interval/counterexample-search range?
25. Are failed attempts and applicability boundaries disclosed honestly (not hidden)?

## 4. Devil's Advocate concession-threshold protocol (full text)

- Score each rebuttal 1–5 (high = the attack points at a concrete counterexample or a specific step that cannot be derived; low = convention difference / wording preference).
- **Concede only at ≥4** (acknowledge and revise); **at ≤3, restate the original attack** and give a more precise defense — no glossing over.
- **No consecutive concessions**: if you conceded last round, this round must score 5/5 before you concede again.
- Single-checkpoint concession rate **>50%** → pause, ask yourself "am I being too soft", re-score item by item, then continue.
- Fixed output line every round, every item: `[DA-DECISION: Score X/5 | ACTION | REASON]`; record the concession rate per round into REVIEW_STATE.json.

## 5. 200-word rejection memo (kill-argument, six mathematical axes)

- Open a **zero-context** thread (carrying no prior review information), pick the **harshest** of the six axes, and write a **≤250-word (target ~200 words) coherent rejection argument, which must be a coherent paragraph, not a list**:

| Six axes | Probing question |
|---|---|
| Theorem validity | Is the statement itself wrong (quantifiers/bounds/domain)? |
| Assumption-claim mismatch | Are the assumptions not strong enough, or do they give more than is used? |
| Missing proof obligation | Which step was skipped as "obvious"? |
| Limit-order ambiguity | Is there a basis for swapping the order of taking limits/sums/intersections? |
| Claim-evidence gap | Does the conclusion's strength exceed the evidence's strength? |
| Scope overclaiming | Was a special case written up as a general result? |

- Attacks **must give file:line evidence** (pointing at specific lines of the manuscript/proof files); attack sentences without an evidence anchor are dropped.
- A **second thread** splits the memo into **3–7 atomic points** and adjudicates them one by one: answered_by_current_text / partially_answered / still_unresolved — **"fan out the evidence, not the verdict"** (what is fanned out is the evidence, not the adjudication).
- All still_unresolved atomic points enter the `review/REVISION_PLAN.md` fix list.

## 6. Adversarial-output triage, three-way split (theorist-toolbox codex-math)

- **"Every output is a lead, not a verdict"** — verify item by item (locate it back in the original text, run counterexamples, check against the hypothesis ledger); never adopt or dismiss outright because the reviewer's tone is forceful.
- Three-way split: before verification, record everything as a **lead**; after verification, classify into a **real problem** (gives a concrete counterexample / points at a specific step that cannot be derived) or a **false positive** (convention difference / demands superfluous regularity / already stated elsewhere in the paper).
- **Run verification again** on proofs the verifier wrote itself (whoever claims it must pass verification).
- **Dual-model audit of key results**: two models from different families review the same conclusion independently; check disputed places step by step by hand.

## 7. 7-pattern failure checklist (mathematical version; keep the detection-question form throughout and walk item by item; source list = Lu et al. 2026 "AI Scientist limitations" seven patterns, cataloged via academic-research-skills, rewritten as the mathematical version)

1. **Fabricated results**: does every numerical result have saved logs / exit code 0 backing it? Is the numerical evidence suspiciously clean — "theorems" with no counterexample-search record, constants sitting exactly at a boundary, roundings like exactly 0.5 / exactly 2x baseline?
2. **Implementation-bug blind spots**: is the checker's verify() independent of solve()? Was the candidate solution substituted back into the original expression to validate it?
3. **Shortcut substitution**: was the rigorous derivation/construction that should have been run quietly replaced by a statistical approximation, a heuristic fit, or "it holds numerically"?
4. **Bugs taken as insight**: for counterintuitive conclusions (surprisingly / unexpectedly), were counterexamples and known contradictions checked? Was an implementation error packaged as a research finding?
5. **Method fabrication**: does the method the report describes match the scripts/seeds/parameters actually run ("what was written" ≠ "what was run")?
6. **frame-lock**: looking back now, would you still hold the originally locked proof strategy? Is the whole pipeline locked onto a wrong premise nobody questioned?
7. **Citation fabrication**: do citations have programmatically retrieved sources and stable identifiers? (This item is carried by the D6 citation floor and the `math-seminar` citation-verification gate.)

All hits go into `review/REVISION_PLAN.md`.

## 8. AUDIT seven-section output (challenged-step audit report format; freeze protocol in audit-and-reconciliation.md §3)

| Section | Content |
|---|---|
| 1 Verdict | Overall adjudication (e.g., unsupported from step k onward / holds as a whole) |
| 2 Claim | The original claim of the challenged step (quoted verbatim) |
| 3 First unsupported step | Location of the first unsupported step (file:line) |
| 4 Why | Why the step is unsupported (which lemma/assumption/order argument is missing) |
| 5 Counterexample | Give a counterexample when one can be constructed; if not, state the searched range |
| 6 Lean verification | Lean check results for the relevant statements/counterexample (or mark "not done") |
| 7 Repair | Minimal fix (which lemma to add / restate / downgrade the label) |

## 9. Sources

Supervisor-Skills (pre-submission-reviewer: five-dimension + 25-question mechanism, CRITICAL short-circuit, fresh-context verifier; CC BY-NC-SA 4.0, mechanisms absorbed with wording rewritten); academic-research-skills (Devil's Advocate, 7-pattern failure checklist; CC BY-NC 4.0, only the review segments extracted, not installed wholesale); theorist-toolbox codex-math (triage three-way split, dual-model audit); mathproof-skill (AUDIT seven sections); ARIS (kill-argument memo, atomic-point adjudication); Tao (the red-team stance sentence, the too-smooth red flag — the latter handed to `math-verify-chain`); Mathlib review layering (reviewer need not be maintainer, delegated dual paths); organizational research (Bourbaki critique culture: criticism is work independent of creation).

## 10. Review-output iron rules and comment layering (v2.2 increment — §10.2 #12)

> Source: academic-paper-reviewer (github.com/Imbad0202/academic-research-skills) Iron Rules (#6 READ-ONLY) and the anti-pattern table (#7 generic feedback, #4 rubber-stamp re-review, #6 editing the manuscript directly), plus the DA-specific report structure (strongest opposing argument 200–300 words + CRITICAL/MAJOR/MINOR grading + neglected alternative paths); the red-line layering criteria share a source with math-paper-craft references/math-writing-rules.md §15. Complementary to the existing sections, not replacing them: §2 item 3's file:line requirement, §5's kill-argument memo, and the independent referee protocol in audit-and-reconciliation.md are all preserved verbatim.

- **READ-ONLY iron rule**: the reviewer never edits the manuscript; all output is an independent report (same for self-review/review, see disclosure-submission.md §5.1). Combined with §2 item 3: every finding, beyond its location, **must give a suggested fix** — the trio "where it is wrong + location anchor (file:line / theorem number / citation entry / proof step) + fix"; criticism sentences lacking a fix are downgraded to leads and do not count toward the weakness list.
- **Fixed "strongest opposing argument" section**: the full referee report (§2) ends with a fixed 200–300-word **strongest opposing argument** — assume you are rejecting, and give the most forceful coherent argument; attach CRITICAL/MAJOR/MINOR grading and a "neglected alternative paths" list. Complementary to §5's kill-argument memo: §5 is the zero-context second-thread independent rejection attacker (atomic-point adjudication), this section is a fixed structure inside the report; the two do not replace each other.
- **Three-tier comment layering (mechanical / minor / major)**: mechanical — script-checkable red lines (anonymity violations, numerical consistency, citation completeness, page-limit overruns) are always routed back to the script layer and the veto items; the layering criteria connect to math-paper-craft references/math-writing-rules.md §15 ("whether it can be written as a deterministic check" decides script layer vs judgment layer), and the script specs connect to its §16 three-layer verification loop, so they do not consume human review bandwidth; minor — wording/anchoring level; major — needs a new proof or new experiments. Sort the full referee weakness list by this layering; the CRITICAL short-circuit rule (§2 item 6) is unchanged.
