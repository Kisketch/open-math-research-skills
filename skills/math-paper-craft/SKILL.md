---
name: math-paper-craft
description: >-
  Evidence-bound mathematical writing workshop, from evidence ledger to submission-ready LaTeX.
  Use when verified results must become papers, or when polishing prose and managing BibTeX.
  Do NOT use for adversarial review, filling proof gaps, or retrieval and novelty audits.
version: "3.3.1"
---

# math-paper-craft — Evidence-Bound Writing Workshop

## Applicable scenarios

- Verified results (machine-checked or externally verified) are to become papers, handouts, or notes.
- Theorem statements need rewriting, proof prose needs polishing, citations and BibTeX need management, or disclosure and submission materials need preparation.
- Covers six-part structure, mechanical lint, programmatic BibTeX export, trust-tag layering, and LaTeX engineering for arXiv or journals.
- Takes over: ledger construction, gated drafting, structural writing, polishing, citation export, disclosure drafting, submission checks. Does not take over: adversarial review and rebuttal, proof-gap filling, or retrieval and novelty auditing.

## Shared Discipline

Follow `../../notes/shared-discipline.md` (D1–D10) throughout.
Emphasis: D5 claims carry evidence with strength never exceeding evidence; D2 six-tier trust tags written in layers; D8 structured disclosure plus the independent-explanation self-check.

## Independent-thinking protocol

Adversarial stance toward your own draft: start from "this draft overclaims somewhere" and anchor every claim before keeping it. No sycophancy: never upgrade wording to flatter the result. Controversial edits are proposals only, never silent executions; suspected proof gaps stop the line and are reported, not patched. CoVe audit round: list 3-5 independent check questions on the key claims, answer each from the evidence alone, cross-check mismatches, then revise.
Load when: running Explore → Select → Execute → Audit rounds → `../../notes/independent-thinking.md`

## Workflow

1. **Evidence ledger first.** Confirm graded `verification/VERIFICATION_REPORT.md`, the `survey/` registry, and a ready `writing/` directory; build `writing/evidence_ledger.json` with S/C/N/M/O/R classes carrying `verification_state` and `evidence_locator`; every theorem, lemma, and assertion carries exactly one of three anchors: (a) Lean proof path plus L1–L4 level, (b) registry Source ID, or (c) `\unproven{}` tag; final-stage `used_in_final` entries must all be terminal. When running incremental drafting alongside ongoing proving/verifying (Shadow Pipeline), assemble isolated fragments strictly via `../math-subagent-relay/SKILL.md` so only the Coordinator edits `paper.tex`.
Load when: building or consulting the ledger → references/evidence-ledger.md
2. **Evidence-gated drafting.** Admit only user materials, verified retrieval, and number-and-name-free common knowledge; model memory is never a source; unsourced claims go retrieve, rewrite, or delete with no placeholders; bind every factual sentence as `[claim:Cxxx][evidence:Exxx]`; stop writing the moment a red-flag rule fires.
Load when: drafting sentence by sentence → references/evidence-ledger.md
3. **Six-part structural writing.** Answer the four reverse questions first (why it stayed open, why this route can work, the core new idea, the strongest proven version); then write background, limitations (at most 3), core difficulty, key idea, result statement, and 3–4 numbered contributions mapped to sections; enforce the reverse-outline two-level gate and the one-sentence-contribution veto.
Load when: writing the main text → references/math-writing-rules.md
4. **Polishing with 7 lint checks.** Apply six-layer polish plus mechanical checks (cross-reference types, announced steps equal actual steps, verbatim appendix restatements, defined symbols, notation-table discipline, citation continuity, complete figure and table references); high-tolerance review reports only must-fix findings; preserve content and report gaps instead of patching; keep controversial edits as proposals.
Load when: polishing or final-draft checking → references/math-writing-rules.md
5. **Programmatic BibTeX only.** Never write BibTeX from memory; export only from the citation registry; run five-state verdicts (VERIFIED / METADATA_MISMATCH / NOT_FOUND / OVERCLAIM / INCONCLUSIVE) where tool error never equals not-found and INCONCLUSIVE never deletes a real reference; disclose any verification-ladder downgrade.
Load when: verifying citations or exporting BibTeX → references/evidence-ledger.md
6. **Layered trust tags and disclosure.** Present six-tier tags in layers without mixing; claim only the strongest proven version in the abstract; route `\unproven{}` items to an Open-obligations appendix; record tools, purpose, scope, and covered parts plus the independent-explanation self-check; mark undelivered review status honestly as review-pending.
Load when: tagging trust or disclosing → references/disclosure-submission.md
7. **Pre-submission final check and LaTeX.** Run the five-dimension 25-question self-review with in-text evidence for each answer; engineer the build with tectonic or latexmk with `-Werror`, texlab and LTeX community fork, pandoc conversion, and arxiv-latex-cleaner cleanup; reserve Typst for handouts and notes only; write open questions back to the registry.
Load when: final checking or submission engineering → references/disclosure-submission.md
8. **LaTeX tool quick reference.** Compile, configure, diagnose errors, convert, and clean submissions with the tool commands.
Load when: driving LaTeX tools → references/latex-tool-quickref.md

## Checkpoints

- CP1: Ledger complete with exactly one valid anchor per claim; no planned entry presented as verified.
- CP2: Every factual sentence bound to evidence; wording strength within evidence; no placeholders.
- CP3: Six-part structure and reverse-outline gate passed; notation and amsthm environments consistent.
- CP4: Seven lint checks and high-tolerance review done; gaps reported, not patched; controversial edits proposal-only.
- CP5: BibTeX fully programmatic with five-state verdicts; trust tags layered; disclosure and self-check complete; open questions written back.

## Common pitfalls

| Pitfall | Countermeasure |
|---|---|
| BibTeX written from memory | Export programmatically from the registry only |
| Tool error treated as not-found | Verdict INCONCLUSIVE, keep the reference, report the error |
| Placeholders in the final draft | Retrieve, rewrite, or delete; never insert placeholders |
| Claim strength overshooting evidence | Apply the claim-strength table; only machine-checked and above says proved |
| Quietly patching proofs while polishing | Stop and report the suspected gap instead of patching |
| Nitpick rewrite barrage in final review | High-tolerance mode reports only must-fix categories |
| Confusing writing basis with scientific basis | Methodology sources stay M-class and out of the evidence chain |
| Planned entries leaking into the final stage | Run the lifecycle-gate lint before delivery |
| Stale LTeX upstream or incompatible templates | Use the community LTeX fork; avoid unvetted third-party templates |
| Typst used for journal submission | Typst for handouts and notes only; journals stay LaTeX-first |
