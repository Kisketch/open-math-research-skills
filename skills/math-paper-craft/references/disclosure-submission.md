# disclosure-submission — Disclosure · readiness separation · pre-submission final check rules (math-paper-craft)

Load when: generating disclosure materials, delivering or handing off for review, or running the pre-submission final check (writing trust tags in, Open obligations, the 25-question self-review, LaTeX engineering, arXiv cleanup, the pre-delivery master checklist); v2.2 incremental triggers — read the corresponding section when a Word revision must be delivered (§9.1), for the LaTeX pre/post-compile double gates (§9.2), for the arXiv hard-rule self-check (§9.4), or for the self-review output discipline (§5.1).

## 1. Writing trust tags in (layered presentation, no mixing)

- The full tag set and its criteria follow Shared Discipline D2; this file only defines the writing rules:
  - The main text claims only the **strongest proven version**; conjectural variants of the same result are stated separately, never mixed into the same sentence as the proven version.
  - Conclusions below `machine_checked` must not be written as facts unless explicitly cited with their status (e.g. "proved (2 independent AI referees; human check pending)").
  - All `\unproven{}` items flow into the "Open obligations" appendix (§2), with the macro marking their position in the main text.
- Check the abstract and introduction one by one against the ledger's R-class anchors: statements with neither (a) a Lean proof nor (b) literature support must not enter the abstract.

## 2. Open obligations appendix format

```latex
\section*{Open obligations}
\begin{itemize}
  \item[OB-01] \unproven{<statement>}; current status conjectural; upstream registry ID (registry/); follow-up obligations.
\end{itemize}
```

Each obligation corresponds to an R-class ledger record with `unproven: true`; numbering and ledger IDs are cross-checkable in both directions.

## 3. Structured AI disclosure (the Mathlib AI content-policy pattern; D8)

Fixed fields for the disclosure section / DISCLOSURE.md:

| Field | Content |
|---|---|
| Tools | Listed tool by tool (models / plugins / scripts) |
| Purpose | What each tool did |
| Scope | Which parts were affected (sections / proofs / code) |
| Which parts | AI-drafted vs human-written **labeled separately** |
| Logs | Links to session logs (exportable, D3) |

- Self-check gate (the Mathlib policy "you must understand everything the AI wrote"): **can the submitter independently explain the output without the AI?** — if not, that part goes back for rewriting or gets a human-readable explanation added.
- Support the "public chat logs + the user independently verifies" style of disclosure (the Tao / Leiden pattern).
- **Authorship and public-timestamp contingency (the Polymath collaboration pattern; the landing point of the org mapping table)**: multi-person/multi-session collaborative output defaults to **collective authorship** — the authorship contingency (project name + participant list + each person's contribution split) is written into the DISCLOSURE.md authorship section and the paper's acknowledgments/author list; externally published progress carries **public timestamps** (the D3 provenance header + append-only dates in `events.jsonl` + exportable session logs as evidence); human and AI contributions are labeled separately per the table above (D8).

## 4. Completion contract vs readiness separation (PaperSpine)

- The contract sentence: **"Tool success, hashes and task status do not establish scientific readiness."**
- When independent review (math-red-team) is unavailable: deliver a **"review-pending" draft**, never label it a "reviewed final draft".
- Local delivery ≠ submission-ready; deliverables carry an explicit status label: `review pending / reviewed / submission-ready (only when review has passed)`.

## 5. The five-dimension 25-question self-review (pre-submission final check; answer each with in-text evidence, marked pass / needs revision / needs new proof)

**Contributions**
1. Can the paper's contribution be stated in one sentence (the one-vote veto gate)?
2. Does every contribution map to a specific section number/theorem number?
3. Do the abstract/introduction claim only the strongest proven version?
4. Is the axis of difference from the nearest precedents explicit ("similar title" is not duplication; only failing to find an axis of difference counts)?
5. Is the weight of each contribution consistent with its wording (no overloaded adjectives)?

**Proof rigor**
6. Does every theorem/lemma/assertion carry one of the three anchors (Lean path+level | Source ID | `\unproven{}`)?
7. Can details be filled in at every "obvious / easy to prove" spot?
8. Do all external results relied on carry citations, and do the cited works actually contain those results (OVERCLAIM checked)?
9. Are degenerate / empty / extreme edge cases handled or explicitly excluded?
10. Does the verification strength claimed in the text match the actual L1–L4 level (L1 alone never poses as machine_checked)?

**Symbol consistency**
11. Does the notation table cover the whole text? Zero occurrences of out-of-table symbols?
12. Does the same object keep the same name throughout (no mid-paper notation switch)?
13. Are amsthm numbers unified and `\ref` types matched?
14. Does the undefined-symbol audit return zero hits?
15. Announced steps = actual steps; appendix restatements verbatim-identical?

**Related work coverage**
16. Is every reference exported programmatically with a stable identifier (DOI / arXiv / zbMATH ID)?
17. Is prior work discussed around "the core difficulty actually solved" (no strawmen)?
18. Are recent works inside the recorded retrieval boundary that should have been cited but were not, now added?
19. Are "not found" statements bounded by the retrieval boundary (never say "no prior work exists")?
20. Are citations aligned with the claims they support (no OVERCLAIM residue)?

**Limitation honesty**
21. Are the limitations/assumptions listed truthfully (including strong assumptions left unused)?
22. Does numerical/computational evidence carry the three elements: precision / interval / counterexample search range?
23. Do all `\unproven{}` and conjectural items flow into Open obligations?
24. Do deliverables carry the "review pending / reviewed" status?
25. Are the AI disclosure fields complete, and does the independent-explanation self-check pass?

### 5.1 Self-review output discipline (v2.2 increment, reviewer-perspective injection — §10.2 #8)

> Source: academic-paper-reviewer (github.com/Imbad0202/academic-research-skills), the five-seat review panel's Iron Rules (#6 READ-ONLY) and anti-pattern table (#7 vague feedback — every criticism must contain "what is wrong + location + fix"; #6 direct manuscript edits); same lineage as math-red-team references/referee-instruments.md §10 (that side is the reviewer, this side is the self-review).

- **The READ-ONLY iron rule**: the 25-question self-review never edits the manuscript directly; all output is a standalone report — fixes are written into this checklist and REVISION_PLAN.md, executed by the writing side (mutually corroborating with the math-writing-rules.md §10 content-preservation invariant).
- **Every needs revision must be a three-piece set**: what is wrong + a location anchor (file:line / theorem number / citation entry) + a suggested fix — vague feedback of the "the wording could improve" kind is void.
- **Three-tier comment stratification**: mechanical (script-checkable: anonymity / numerical consistency / citation completeness — handed back to the math-writing-rules.md §16 three-layer verification loop for automatic verdicts) / minor / major (judgment calls — human re-check); same lineage as the math-writing-rules.md §15 red-line stratification principle.

## 6. LaTeX toolchain positioning (user-verified authoritative facts)

| Tool | Positioning | Key points |
|---|---|---|
| tectonic | Compilation | Self-contained engine; no TeXLive install needed |
| texlab | LSP | The LaTeX language server |
| LaTeX-Workshop | Editor integration | VS Code compile/preview |
| Typst | Handouts / notes / posters | Compiles in seconds; **math journal submissions remain LaTeX-first; Typst is not used for journal submissions** |
| pandoc | Format conversion | The universal converter |
| LTeX (community fork) | Grammar checking | The upstream repo has been stale since 2023; use the community-maintained fork |
| zotero-better-bibtex | BibTeX auto-export | Zero manual citation entry |
| arxiv-latex-cleaner | arXiv submission cleanup | **Use only before submission; not a daily tool** |
| docx (official document skill) | Word delivery / revision | Revisions default to tracked changes; validate.py --author verifies full tracking; deliver _updated.docx without overwriting the input (§9.1) |
| pdf (official / Z.AI document skill) | PDF pipeline double gates | Pre-compile check-tex static check + post-compile pdf_qa mandatory gate + the vector iron rule (§9.2) |
| ALC-NG / tex-submission-purify | arXiv cleanup alternatives | Fallbacks when arxiv-latex-cleaner is unavailable; **use only before submission** (§9.4) |

## 7. Pre-submission engineering workflow

1. **Minimal-scope builds** (the discipline comes from formal-conjectures' Lean repo `lake build --wfail`): build only the changed modules; the LaTeX-side equivalent flag is latexmk `-Werror` (escalate warnings to failure; `--wfail` is a Lake flag — never put it in LaTeX commands).
2. **arxiv-latex-cleaner**: clean up before submitting to arXiv (strip comments / redundant macros / unused files) → **recompile after cleaning and confirm the PDF matches the pre-clean PDF** before submitting.
3. **The deliverable contract** (fixed file names and fields, for machine consumption by adjacent skills):
   - `writing/paper_draft_annotated.tex` — the claim-evidence annotated version (with `[claim:Cxxx][evidence:Exxx]` and the `\unproven{}` macro)
   - `writing/paper_draft_clean.tex` — the clean version (submittable once the annotation macros are stripped)
   - `writing/evidence_ledger.json` — the six-class ledger (S/C/N/M/O/R)
   - `writing/references.bib` — all exported programmatically; not a single entry from memory
   - `writing/citation_status.md` — five-state verdicts + three-layer locators + the retrieval boundary
   - `writing/revision_log.md` — change log + Chinese back-translation
4. **Write open questions back to the registry**: `registry/` (D4; the skeleton's sole owner is math-research-desk); `events.jsonl` records `modified` / `literature` events.
5. Hand the final draft to math-red-team for the final review, with DISCLOSURE.md attached.

## 8. The pre-delivery master checklist (full text)

- [ ] No ledger entry at the final stage has `planned` written as verified (the lifecycle-gate lint passes)
- [ ] Every theorem/lemma/assertion carries one of the three anchors; trust tags layered with no mixing
- [ ] Claim strength never exceeds evidence strength; no "model memory"-sourced claims
- [ ] The four reverse questions answered before writing; the one-sentence contribution passes the one-vote veto gate
- [ ] Every arrow in the six-part skeleton holds; the reverse-outline two-level mapping passes
- [ ] BibTeX fully programmatic; the five-state verdicts run; no real reference deleted under INCONCLUSIVE
- [ ] The notation table built; the undefined-symbol audit at zero hits; the seven mechanical lint checks pass
- [ ] The de-AI negative checklist passed; the high-tolerance review run (or the fixed line "[Check passed, no substantive issues]" output)
- [ ] Suspected gaps reported to math-idea-forge rather than quietly patched; controversial edits are proposals only
- [ ] The Open obligations appendix and the ledger's `\unproven{}` items aligned in both directions
- [ ] AI disclosure fields complete; the independent-explanation self-check passes
- [ ] arxiv-latex-cleaner run before the arXiv submission and the recompile comparison passes
- [ ] All three layers of the three-layer verification loop pass (numeric back-check / abstract whitelist / anonymity scan, math-writing-rules §16)
- [ ] The Word revision (if any) delivered with tracked changes and --author verification confirming full tracking (§9.1)
- [ ] The pre-compile check-tex static check passes; post-compile pdf_qa gate FAILs fixed and regenerated (§9.2)
- [ ] The arXiv hard-rule self-check passes: filename charset / figure formats per compiler / exact case matching / extra files deleted / corrections via replace (§9.4)
- [ ] Deliverables marked "review pending / reviewed"; open questions written back to the registry

## 9. The official document skills tool layer and submission hard rules (v2.2 increment — §10.2 #8)

> Source: the official document skills — anthropics/skills docx (docx = ZIP of XML; create via docx-js, edit via unpack → edit document.xml → rezip, read via pandoc; after output, soffice converts to PDF + pdftoppm renders pages for visual inspection), Z.AI docx (Task/Scene dual routing + the Layer1 manual checklist + Layer2 postcheck.py with 14 business rules, "Chinese curly quotes must be Unicode-escaped is the #1 most common code-generation bug"), Z.AI pdf (academic route Tectonic; check-tex 10 static checks; the pdf_qa mandatory gate; the vector iron rule); the arXiv official submission help (info.arxiv.org/help/submit) and the arxiv-latex-cleaner README (comments are publicly visible on arXiv — cleaning prevents unintentional leakage); the LaTeX directory-structure general rules live in math-research-desk references/folder-taxonomy.md §5. All captured from v2.2 systematic-research live fetches.

### 9.1 Word revisions: tracked changes by default (referee-report responses / when collaborators require Word versions)

- When the user requests revisions, **default to tracked changes**: `<w:ins>`/`<w:del>` carry w:id/w:author/w:date; text elements inside `<w:del>` are `<w:delText>`, not `<w:t>`; a deleted paragraph mark (`<w:pPr><w:rPr><w:del/></w:rPr></w:pPr>`) means "merged into the next paragraph" and takes effect only when every run is wrapped in `<w:del>`; ask whether a clean or revised version is wanted only when ambiguous.
- Upstream steps: `merge_runs.py` first merges fragmented runs so text becomes addressable; **`validate.py --original <original manuscript> --author "<red signature>"` reports any change not wrapped in w:ins/w:del (invisible from the accepted view and easy to get wrong — must run until it reports zero)**; `accept_changes.py` produces the clean version (paragraph-deletion merging is more reliable than pandoc --track-changes=accept).
- Output discipline: by default pack to a new file `<stem>_updated.docx`, **never overwrite the input**; if in-place editing is truly required, back up to `<stem>_backup.docx` first.
- Relation to content preservation: tracked changes natively satisfy "controversial edits are proposals only, never executed" (math-writing-rules.md §10) — math changes are delivered as revision proposals and take effect only once the author accepts them.

### 9.2 LaTeX pipeline double gates and the vector iron rule (supplementary step to workflow step 7, chained with §7)

- **The pre-compile check-tex static check** (fix on any hit): 10 items including BARE_TABULAR_OVERFLOW, RESIZEBOX_TEXTWIDTH, CJK_ASCII_QUOTES (ASCII straight quotes next to CJK render wrong — mutually corroborated with the mathmodel-exemplar known pitfall "ASCII straight quotes under xeCJK"; entered in the common-pitfalls quick reference).
- **The post-compile pdf_qa mandatory gate**: MUST run; every FAIL must be fixed and regenerated; chained with the §7 minimal-scope build into the three stages "check-tex → tectonic → pdf_qa".
- **The vector iron rule**: the final PDF must come from native LaTeX output (page.pdf()/ReportLab/LaTeX), **screenshot-to-PDF is forbidden** — "text blurry at 400% zoom means a screenshot pipeline".

### 9.3 LaTeX four-layer engineering (the fixed pre-submission output structure)

- `main.tex` only assembles / `preamble.tex` (or macros.sty) holds packages and macros / `sections/` holds the chapters / `references.bib`'s only legitimate source is the math-seminar citation registry (D6); for long documents use `\include` + `\includeonly` for fast compiles (cross-references never dangle).
- Multi-target submissions (journal version / preprint version) share the same sections source and switch only the preamble at the main level; the directory-classification general rules are in math-research-desk references/folder-taxonomy.md §5 (same lineage as this section — any change must be made in both places, in sync, to prevent copy drift).

### 9.4 arXiv hard rules (merged into the §8 checklist as checkable items)

- Filenames allow only `a-z A-Z 0-9 _ + - . , =`, **case-sensitive** (references must match filenames exactly).
- Figure formats follow the compiler: PDFLaTeX uses pdf/jpg/png; (La)TeX uses ps/eps — **arXiv does not convert figure formats for you**.
- After upload, Check Files: verify the auto-detected compiler and top-level TeX, **delete extra files**.
- Correcting a published version must go through **replace**; do not issue a separate erratum.
- Cleaner alternatives: arxiv-latex-cleaner (first choice) / ALC-NG / tex-submission-purify — all **used only before submission, not daily tools**; the §7 "clean → recompile and compare" flow is unchanged.

## Sources

PaperSpine (completion contract vs readiness separation, the lifecycle gate), Supervisor-Skills paper-writer (verification ladder / five states; CC BY-NC-SA 4.0, methodology absorbed), Research-Paper-Writing-Skills (the output contract), K-Dense scientific-writing (claim-evidence binding), claude-scholar (four-tier claim strength), organizational research (the Mathlib AI content policy, the Tao / Leiden disclosure patterns, journal review chains), user-authoritative toolstack facts (typst / tectonic / pandoc / texlab / LTeX fork positioning).

v2.2 incremental sources (§5.1 / §6 added rows / §8 added items / §9): the official document skills — anthropics/skills docx and Z.AI docx / Z.AI pdf (the tracked-changes red-line workflow, validate.py --author, check-tex, pdf_qa, the vector iron rule), academic-paper-reviewer (github.com/Imbad0202/academic-research-skills, READ-ONLY / three-piece criticisms / the strongest counterargument — the reviewer side's canonical home is math-red-team references/referee-instruments.md §10), the arXiv official submission help, the arxiv-latex-cleaner README and ALC-NG / tex-submission-purify (alternatives), learnlatex lesson-13 + the Overleaf large-project guide (the directory general rules' canonical home is math-research-desk references/folder-taxonomy.md §5), the Better BibTeX official docs (citekey formulas; canonical home in desk folder-taxonomy.md §6 / seminar search-contracts.md §4).
