# latex-tool-quickref — LaTeX tool operation quick reference (compile workflow · error lookup · pandoc · arXiv cleanup)

Load when: actually driving LaTeX tools (continues SKILL.md step 7) — load this file when choosing a compiler, running latexmk/tectonic, configuring texlab/LTeX, troubleshooting compile errors, writing pandoc conversion commands, or running arxiv-latex-cleaner cleanup.

> **Division of labor (hard-coded)**: the submission-workflow hard rules (the check-tex→compile→pdf_qa three-stage gates, the arXiv hard rules, Word revisions, the four-layer engineering structure) have their single canonical source in `disclosure-submission.md` §7/§9 and math-research-desk `folder-taxonomy.md` §5; this file provides only the **command operation cards** — on any conflict, the canonical source wins.
> **Sources and tested scope (honestly tiered)**: ① user-verified toolstack facts (authoritative): typst compiles in seconds but math journal submissions remain LaTeX-first (Typst suits handouts/notes/posters), pandoc is the universal converter, tectonic is a self-contained TeX engine needing no TeXLive, texlab is the LSP for LaTeX, the LTeX upstream repo has been stale since 2023 so use the community-maintained fork, arxiv-latex-cleaner is for pre-arXiv-submission cleanup; ② existing suite files (read this session): disclosure-submission.md §6/§7/§9, folder-taxonomy.md §5, design blueprint pitfall 21; ③ tested this session (2026-11-29): `latexmk --version` → 4.88 (2026-03-09 build), `pandoc --version` → 3.13 (+server +lua), MiKTeX xelatex/pdflatex on the machine (AppData/Local/Programs/MiKTeX), **tectonic not installed** (`tectonic --version` command not found); ④ the behavioral details of the individual latexmk/tectonic/pandoc commands follow common-usage guidance and were not tested one by one beyond the version probes above — when using them, verify against `--help`.

## Contents

1. Compile workflow and compiler choice · 2. latexmk command card · 3. tectonic command card · 4. texlab / LTeX / editor integration · 5. Common error → fix quick reference · 6. pandoc recipes · 7. arxiv-latex-cleaner pre-submission cleanup steps · 8. Links

## 1. Compile workflow and compiler choice

- **Three-stage gates (canonical source in disclosure-submission.md §9.2; only the order is listed here)**: check-tex static check → compile → pdf_qa mandatory gate; FAILs must be fixed and regenerated.
- **Compiler choice**:
  - Math journal submissions: **LaTeX-first** (pdfLaTeX / XeLaTeX driven via latexmk or tectonic).
  - Handouts / notes / posters: Typst is fine (compiles in seconds), **not for journal submissions** (user-verified fact, consistent with the §6 toolchain positioning table).
  - Standalone environments without TeXLive (CI / containers / new machines): the tectonic self-contained engine (§3).
- Local tested status (2026-11-29): latexmk 4.88 + MiKTeX xelatex/pdflatex + pandoc 3.13 available; tectonic not installed — install it before taking the tectonic route (`cargo install tectonic` or a platform package manager; see the tectonic official docs for installation, not tested).

## 2. latexmk command card (4.88 installed locally; command behavior per common-usage guidance)

```bash
latexmk -pdf main.tex              # compile with pdfLaTeX; runs enough passes automatically to resolve cross-references
latexmk -xelatex main.tex          # XeLaTeX engine (for Chinese/xeCJK projects)
latexmk -lualatex main.tex         # LuaLaTeX engine
latexmk -c                         # clean auxiliary files (keep the pdf)
latexmk -C                         # clean everything including the pdf
latexmk -pvc -pdf main.tex         # keep recompiling on source changes (preview while writing)
```

- General notes: on errors read the `.log`, not the truncated terminal output; `-interaction=nonstopmode` keeps CI from hanging on prompts; in `\include` projects (folder-taxonomy §5), use `\includeonly{<chapter>}` to compile fast after a single-chapter change with cross-references intact (existing suite conclusion; canonical source folder-taxonomy.md §5).
- Minimal-scope build discipline (canonical source disclosure-submission.md §7): build only the changed modules; on the latexmk side use `-Werror` to escalate warnings to failure (verified present in the local 4.88 `-help` output; **`--wfail` is a flag of the Lean line's `lake build`**, see math-idea-forge `lean-tool-quickref.md` §5 — never put it in LaTeX commands).

## 3. tectonic command card (not installed locally; self-contained engine, no TeXLive)

```bash
tectonic main.tex                  # one-command compile; dependencies fetched on demand automatically
tectonic -X compile main.tex       # explicit compile via the V2 CLI
tectonic -X watch main.tex         # recompile on every change (while writing)
```

- Positioning (user-verified): a self-contained TeX engine needing no TeXLive — good for standing up environments fast on CI/containers/new machines.
- Relation to the three-stage gates: tectonic replaces only the "compile" stage; the check-tex pre-check and the pdf_qa back gate are unchanged (canonical source disclosure-submission.md §9.2).

## 4. texlab / LTeX / editor integration (user-verified toolstack facts)

| Tool | Role | Key points |
|---|---|---|
| texlab | The **LSP** for LaTeX (language server) | completion/navigation/citation diagnostics; wired into VS Code via LaTeX-Workshop |
| LaTeX-Workshop | VS Code editor integration | compile recipes / forward and inverse search / preview |
| LTeX | Grammar checking | **the upstream repo has been stale since 2023; use the community-maintained fork** (never install the upstream) |
| Typst | Handouts/notes/posters | compiles in seconds; journal submissions remain LaTeX-first |
| zotero-better-bibtex | BibTeX auto-export | zero manual citation entry (citekey formulas' canonical source in math-seminar search-contracts.md §4) |

## 5. Common error → fix quick reference (existing suite pitfalls; source in parentheses)

| Symptom | Fix | Source |
|---|---|---|
| ASCII straight quotes next to Chinese render wrong (CJK_ASCII_QUOTES) | switch to curly quotes or toggle the corresponding check-tex item | disclosure-submission.md §9.2 (mutually corroborated with the mathmodel-exemplar known pitfall "ASCII straight quotes under xeCJK") |
| Third-party templates fail to compile under standard MiKTeX (enumitem v3.11) (a non-ASCII optional argument to `\item` triggers `\enit@postlabel@i`) | do not copy third-party LaTeX templates; rewrite template conflicts into standard syntax | design blueprint pitfall 21 |
| BARE_TABULAR_OVERFLOW / RESIZEBOX_TEXTWIDTH | fix on any check-tex pre-check hit (table overflow / \resizebox abuse) | disclosure-submission.md §9.2 |
| Undefined symbols / out-of-table symbols appearing | run the seven mechanical lint checks (canonical source math-writing-rules.md) | SKILL.md step 4 |
| Citation numbers dangling / missing entries | export BibTeX entirely programmatically (zbMATH / arXiv export_citations / BBT), never from memory | SKILL.md step 5; D6 |
| Compiles but figures do not show | figure formats follow the compiler (pdfLaTeX uses pdf/jpg/png; (La)TeX uses ps/eps); arXiv does not convert them | disclosure-submission.md §9.4 |

## 6. pandoc recipes (3.13 locally; universal converter; command behavior per common-usage guidance)

```bash
pandoc paper.tex -o paper.docx                # LaTeX → Word (for collaborators / review systems)
pandoc paper.tex -o paper.md                  # LaTeX → Markdown (settling into the notes/wiki layer)
pandoc notes.md -o slides.tex                 # Markdown → LaTeX/Beamer
pandoc --track-changes=accept in.docx -o out.docx   # docx revision handling
```

- **Boundary (canonical source first)**: the authoritative workflow for delivering Word revisions is the official docx skill procedure (merge_runs → edit the XML → validate.py --author for full tracking → deliver _updated.docx without overwriting the input; canonical source disclosure-submission.md §9.1); **pandoc --track-changes does not replace that procedure** — it is only a lightweight conversion fallback. Math formula re-layout is lossy — after converting anything formula-heavy, spot-check the rendering (the same class of risk as math-seminar's "formula-damaged pages fall back to images", applied in reverse).

## 7. arxiv-latex-cleaner pre-submission cleanup steps (use only before submission, not a daily tool)

1. **Precondition**: confirm you are running on the four-layer engineering structure (main/preamble/sections/references; canonical sources folder-taxonomy.md §5 / disclosure-submission.md §9.3); citations already fully exported programmatically.
2. **Clean**: `arxiv_latex_cleaner <project dir>` (the executable command uses an **underscore**; `arxiv-latex-cleaner` is the PyPI package name with a hyphen — copying it verbatim gives command not found; fallback `python -m arxiv_latex_cleaner`) — strips comments (**comments are publicly visible on arXiv**; cleaning prevents unintentional leakage), redundant macros, and unused files (canonical source disclosure-submission.md §9).
3. **Recompile after cleaning and confirm the PDF matches the pre-clean PDF** before submitting (canonical source disclosure-submission.md §7 item 2; hard-coded, never skipped).
4. **arXiv hard-rule self-check**: filename charset `a-z A-Z 0-9 _ + - . , =`, exact case matching, Check Files to delete extra files, corrections via replace (canonical source disclosure-submission.md §9.4).
5. Alternatives: when arxiv-latex-cleaner is unavailable, use ALC-NG / tex-submission-purify (canonical source disclosure-submission.md §9.4).

## 8. Links

- Submission workflow and hard rules canonical source → `references/disclosure-submission.md` §7/§9; writing red lines and mechanical lint → `references/math-writing-rules.md`.
- Directory structure canonical source → math-research-desk `references/folder-taxonomy.md` §5; programmatic citation export source → math-seminar `references/search-contracts.md` §3/§4.
- Writing conclusion tags into the draft (L1–L4 / D2) → math-verify-chain `references/lean-grading.md`.

## Sources

- User-verified toolstack facts (authoritative input for this task): typst/tectonic/pandoc/texlab/LTeX fork positioning, the arxiv-latex-cleaner purpose.
- Existing suite canonical sources (read this session): math-paper-craft references/disclosure-submission.md §6/§7/§9; math-research-desk references/folder-taxonomy.md §5; notes/design-blueprint.md pitfall 21.
- Tested this session (2026-11-29): latexmk 4.88, pandoc 3.13, MiKTeX xelatex/pdflatex on the machine, tectonic not installed (`--version` probes).
- latexmk/tectonic/pandoc command behavior details: common-usage guidance, not tested one by one (see the tested-scope statement at the top of the file).
