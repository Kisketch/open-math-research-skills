# reading-loop — Sectioned Reading Work Loop, PDF Formula Fallback Chain, Tao Proofreading Loop, Similar-Precedent Report

Load when: reading long documents / needing the continuation protocol / formula extraction damage / running the comprehension proofreading loop / reporting similar precedents / close-reading breakthrough-type papers (five-step close reading · preprint credibility check · dual-representation comparison) (math-seminar Steps 3, 4, 5).

> Sources: arxiv-mcp-server (sectioned reading work loop, bounded reads), zotero-mcp (page-image fallback), Tao practice (never outsource summarization when reading papers), Gowers practice (literature isolation), scientific-agent-skills (bounded reads); excerpted from design blueprint §3.2.

## 1. Sectioned Reading Work Loop (Math Fidelity + Anti-Drowning)

1. **Fetch the outline**: first fetch a full-text outline with stable section_ids; for math papers, **LaTeX source by section first** (lossless formulas and notation).
2. **Select sections**: read only the sections relevant to the current question; read the whole text only when the user explicitly requests it or when the Learning Seminar catch-up track advances section by section.
3. **Bounded reads**: a single read defaults to a **12k character** cap; beyond that, chunk it.
4. **Continuation protocol**: record the read position (section_id + character offset); the next request explicitly says "continue from <section_id> offset <N>"; at a section's end, switch sections and re-anchor; before each continuation, recap the previous chunk's conclusion in one line to prevent context drift.
5. **Leave traces**: record the list of sections read plus a one-sentence takeaway per section into SURVEY.md; process facts go into events.jsonl per D3 (type `literature`).

## 2. Math PDF Formula Fallback Chain

LaTeX source (arXiv e-print / arxiv-mcp-server sectioned reading, lossless formulas/notation) → when there is no source, PDF text extraction → when an extracted page has garbled formulas, scrambled sub/superscripts, or lost notation → **render that page as a page image** and read page by page (same method as zotero-mcp's page-image fallback).

Signals for enabling image fallback (any one hit enables it for that page): theorem-number references that do not match, inline formulas turned into plain text, flattened sub/superscripts, vanished Greek letters/notation. Record damaged page numbers into SURVEY.md.

## 3. Comprehension Proofreading Loop (Tao-Mode Script)

- **Forbidden**: the AI proactively outputting a full-text summary or "reading on the user's behalf" — understanding of a paper is not outsourced (Tao).
- **Flow**: the user first writes their own understanding of some part → the AI proofreads point by point (correct / wrong, naming the cause or giving a counterexample / not covered) → **every proofreading comment carries an openable anchor into the original** (page / section number / URL); nothing dangles.
- **The AI also serves as an "accelerated search engine"**: dig up more related literature along the doubts exposed during proofreading, but every citation must be follow-up verifiable — anything without a stable identifier counts only as a lead (D6).
- Prompt template: "Here is my understanding of <section/theorem>: <point-by-point list>. Please proofread point by point, relying only on the original text <anchors>, attaching the original location to every conclusion; where I am wrong, point out which step and why."

## 4. Similar-Precedent Report Format (Gowers Literature Isolation Awareness)

When you find a precedent whose ideas are highly similar, **do not declare "no precedent"**; report the following four fields instead:

| Field | Content |
|---|---|
| Precedent location | Stable identifier (DOI / arXiv ID / zbMATH ID) + locator (theorem number/page) + search date |
| Similarity | Item by item, list the objects, conclusions, and method elements that agree with this research |
| Axes of difference | Object class / conclusion strength / assumption set / method — compare axis by axis: "where they agree, where they differ" |
| Impact | Whether this precedent substitutes, compresses, or supports this research's route; what open gaps remain |

- "Similar titles" do not constitute duplication; **duplication holds only when no axis of difference can be found** — that judgment belongs to math-intake's novelty quick scan; this skill only supplies material.
- Where the search surface did not cover, you may only write "not seen within the recorded boundary" (D6 search boundary).

## 5. Breakthrough-Paper Close Reading (Five-Step Close Reading + Preprint Credibility Check + Dual-Representation Comparison)

> Sources (v2.1 injection, design blueprint §9.3 #3): the breakthrough case collection and Breakthrough Pattern Library `notes/breakthrough-patterns.md` — cap set (CLP→EG→Tao 2016, patterns 1/8, curated table #2), 3D Kakeya (Wang–Zahl 2025, patterns 2/5, curated table #9), Alpöge RH/GRH claim (2026, pattern 12, curated table #14). All library case facts come from the case collection's records, with no independent verification; credibility qualifiers are carried over as-is.

Applies when close-reading papers that "solve / decisively break through an open problem"; stack it onto §1's sectioned work loop (it does not replace bounded reads or the continuation protocol). Case collection entries carry the isomorphic skeleton **stuck → breakthrough → route → verification → implication**; run the five steps in that isomorphic order, recording each step's output into SURVEY.md:

| Step | What to ask | Output |
|---|---|---|
| ① Nature of the stuck point (stuck) | Where was the community stuck before? Match the dominant obstacle type (item by item against the library's "pattern overview" table's obstacle-type column) | One-sentence obstacle type + candidate pattern numbers |
| ② Breakthrough move (breakthrough) | What is the core new move? Match against the "breakthrough pattern (one sentence)" column | Matched breakthrough pattern numbers (1–12) + one-sentence breakthrough move |
| ③ Assembly route (route) | How is the main theorem assembled from intermediate propositions? Which intermediate propositions can be published independently, and on which other open problems can they be reused? | List of intermediate propositions + locators of assembly lemmas |
| ④ Verification format (verification) | In what format is/will the proof be checked (journal peer review / certified exhaustion / Lean formalization / community verification chain)? At which tier of the four-tier status labels (claim / machine-verified / peer-accepted / human understanding, pattern 12)? | Record the verification status faithfully; qualifiers must not be upgraded |
| ⑤ Method portability scan (implication) | Abstract the main lemma out of its original problem context — which other open problems does it mesh with? **cap set lesson (CLP 2016 polynomial method→EG→Tao's slice-rank generalization within weeks): a freshly published paper that seems to handle only a "special case" may hide a general-purpose engine** — run this scan mandatorily on recent breakthrough papers | List of portable directions (for math-intake topic reuse) |

### 5.1 Community Verification Chain Credibility Check for Preprint Breakthroughs

When no journal acceptance record is seen, neither discount the work for "not in a journal" nor swallow it wholesale because "it is on arXiv" — check the four links of the **community verification chain** instead (Wang–Zahl 2025 3D Kakeya case: at case-collection search time, arXiv:2502.17655 had no journal acceptance record; credibility is constituted by the following links):

1. **Expert survey/introduction**: has a field authority written a systematic survey or introduction (e.g., Guth's survey arXiv:2505.07695);
2. **Bourbaki seminar**: has the Séminaire Bourbaki scheduled a dedicated talk (Exp. 1251, 2026-03);
3. **Follow-up simplification / independent reproofs**: has a streamlined version or a second independent route appeared (Guth–Wang–Zahl streamlined reproofs arXiv:2601.14411, 2026-01) — being quickly simplifiable usually means the community has fully digested the proof;
4. **Public authority endorsement**: public positive assessments from Tao and other field authorities (an endorsement is evidence, not acceptance; record each item with a locator).

Record the check's conclusion under the four-tier status labels (pattern 12; the machine-readable primary key remains D2's six-level mutually exclusive labels — mapping in pattern 12), faithfully preserving the case collection's qualifiers: **not accepted ≠ invalid; machine-verified ≠ peer-accepted; unaccepted does not count as solved**. Counter-calibration sample: the Alpöge RH/GRH claim (2026) — roughly 17 million lines of Lean passed verification, but the human-readable proof full text is unpublished and scholarly acceptance is in progress; the library explicitly does not count it as solved.

### 5.2 Dual-Representation Reading (Prose Proof ↔ Lean Comparison)

Enable when a proof exists both as prose and as a Lean formalization (GGMT/PFR blueprint, liquid tensor, alphaproof-nexus-results material — the last is read-only material: read the proof techniques of the machine-solved Erdős problems; do not claim to reproduce its system):

- **Prose → Lean**: after each prose-proof section you read, locate the corresponding lemma in the formalization files/blueprint dependency graph and check whether the statements match word for word — formalized statements may be more precise than prose (GGMT lesson: Lean caught the nonemptiness assumption on the 2-torsion group that prose omitted and fed it back into the paper);
- **Lean → prose**: where the machine proof is unreadable (explosive case splits, `omega` chains), go back to the prose for motivation; where the prose gives no motivation (common in machine proofs), reconstruct motivation by inferring the elimination order backward along the Lean dependency chain — this is the reading-side countermeasure to "machine verification ≠ human understanding" (pattern 12; same origin as math-paper-craft's readability reconstruction; here, read only, do not rewrite);
- **Gap registration**: where the two sides mismatch (prose has it, Lean does not / Lean has it, prose does not), convert each into a critical question (reproduction-template.md §4); these are often the paper's real weak points or extra assumptions introduced by formalization.
