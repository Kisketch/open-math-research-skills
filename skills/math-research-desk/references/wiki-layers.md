# wiki-layers.md — wiki layer rules, SOTA/frontier discipline, and the saturation escalation ladder

> Load when: writing wiki entries, updating the SOTA table or frontier, handling parallel overwrites or infrastructure incidents, or persisting breakthrough cases into the library (at session end or on proved/refuted/abandoned events).

## 1. Three-layer file division of labor (Polymath mode)

| Layer | Role | Content admitted |
|---|---|---|
| wiki | settled knowledge (read-only facts layer) | Graded conclusions (D2 label + provenance header + locator), long computations, long arguments |
| research thread | progress engine (process layer) | Process summaries + pointers to wiki / events.jsonl; **never the full text of long computations or long arguments** |
| summary | management layer | Periodic summary posts: dashboard, frontier numbers, next-step plans, known issues (infrastructure briefs also land here) |

- **Polymath rule**: "long computations and long arguments go to the wiki, process records stay as summaries only" — the process layer drowning in long computations is Polymath's observed dominant failure mode.
- The wiki admits only proven-layer facts; the conjectured layer stays in the research thread / registry (equational_theories two-layer trust mode).

## 2. EGA/blog two layers (notes and manuscript culture)

- **EGA layer (frozen layer)**: frozen as soon as written, directly citable by other modules (EGA/SGA "write, freeze, cite" mode); every entry carries a provenance header + locator (file:line / DOI / page number / event number, D3/D5).
- **blog layer (flowing layer)**: flowing observations, intuitions, working notes (Tao's blog flowing-notes mode); carries no obligation to be cited.
- Promotion is one-way: blog-layer entries rise into the frozen EGA layer after verification and restatement (math-seminar); frozen entries are never demoted, corrections go through new versions (snapshots immutable).

## 3. SOTA table update discipline

- Update the SOTA table at end; **previous history is preserved** (append new rows, never overwrite old rows) — a CP3 checkpoint acceptance item.
- Per-row fields: date / content / verification status label (D2) / locator (source anchor).
- Every update appends the corresponding event (literature / proved / verified), keeping "file state ↔ event log" reconcilable.

## 4. One owner per file (prevents parallel overwrites)

- At any moment, exactly one session holds write access to a given wiki file; other sessions are read-only, and change requests queue through events.jsonl (a `proposed` event).
- The write-holding session appends the corresponding event immediately after writing (modified / literature / proved, etc.).

## 5. Infrastructure incidents become briefs

- Toolchain failures / environment crashes / cache loss must not stay only in session memory: append an event + land a brief in the summary layer's "known issues" section — symptom / blast radius / workaround / reproduction command.
- Purpose: the next session reads it directly from START_HERE and the summary and does not step on the same rake (same-origin discipline as the suite's pitfall list: Lean cache, MCP startup timeout, and other environment pitfalls all register here).

## 6. Saturation escalation ladder (full text, labyrinth mode)

- **Trigger**: the map / frontier stops changing (multiple consecutive rounds without resolved-class events) → escalate via the ladder; continuing to grind reductions in place is forbidden (echoes D10's stop-loss against reduction-style going through the motions).
- Before attempting each rung, register a `proposed` event explicitly; on failure leave one lesson (D9).

| Rung | Action |
|---|---|
| 1 | Switch tools (different solver / different proof assistant / different computation library) |
| 2 | Switch parameters (scan parameter ranges / change heuristic configuration) |
| 3 | Hunt extremes (extreme parameters / degenerate objects / boundary cases) |
| 4 | Relax assumptions (study the structure of weakened versions) |
| 5 | Invert the problem (prove the converse / dualize / make the necessary conditions the object of study) |
| 6 | Cross-community transfer (bring in proven techniques from adjacent fields) |
| 7 | Re-read old proofs with new lemmas (use new tools to re-read old dead ends and find shortcuts) |
| 8 | Wide-area campaign (escalate into a Polymath-style multi-route parallel campaign — return to this skill to create new task board entries) |

## 7. Source mapping

| Source | Points absorbed |
|---|---|
| Polymath (org survey) | Three-layer file division of labor, the "long computations to the wiki, summaries to the thread" rule |
| EGA/SGA and Tao's blog (org survey) | Frozen layer / flowing layer two-layer notes culture |
| labyrinth-exploration | Saturation escalation ladder full text, numeric frontier (SOTA previous history) |
| equational_theories | Two-layer trust (proven/conjectured layering) |
| ARIS | Deterministic write discipline (idempotent wiki writes) |
| Orchestra AI-research-SKILLs | findings.md-style cross-session memory (carried by the summary layer) |
| notes/shared-discipline.md | D2 (labels), D3 (provenance/locator), D5 (locator), D9 (lesson), D10 (stop-loss) |

## 8. Breakthrough case library admission rules (suite-level knowledge asset)

> Source attribution: Equational Theories Project (Bolan et al. 2025) cases + breakthrough pattern 12, "every result carries a machine-readable status label; entries without a label are refused admission"; the full text of patterns and cases is in `notes/breakthrough-patterns.md` (pattern overview table / pattern 12).

- **Trigger**: at session end when updating the SOTA table (§3), and when the event log shows proved / refuted / abandoned (enum schema home: board-and-ledger.md §3), trigger this session's breakthrough-case capture — experience persists to disk as a suite-level knowledge asset and is not lost when the session ends.
- **Admission format (five elements + matched pattern name, optionally with the current library number)**: register each case by five elements — ①obstacle type ②cracking pattern ③when it applies (leading signals) ④operational essentials ⑤representative source (author + year + literature anchor) — and mark the **matched pattern name** (optionally with the current library number; pattern numbers cited in v2.1 injected subsections are old numbers from before the v2.1→v2.2 whole-library renumbering — the two numbering schemes must never be cross-read by number; locate by pattern name — README §3.3 numbering note); entries are **appended to the candidate case zone of `notes/breakthrough-patterns.md`** (zone name and heading match math-seminar `references/reproduction-template.md` §5 — the two feeding lines share one zone); **before appending, grep the candidate case zone for duplicates; for repeat cases, merge locators only and do not open a new entry**.
- **Synchronized edits (v2.4 revision note)**: this entry's "matched pattern" field definition is the suite's sole canonical text (matched pattern name, optionally with the current library number); autopilot `duty-loop.md` §8 step 3 and idea-forge `lakatos-loop.md` §15, the two duty feeding lines, are summary copies — changing the field definition requires synchronized edits in all three places.
- **Credibility qualifiers preserved verbatim**: admitted entries must carry the source's own credibility qualifiers and label them truthfully — journal acceptance pending (note preprint status), no academic acceptance **does not count as resolved**, a record improvement **is not a problem solution**; entries missing a status label or with inflated labels are refused admission (pattern 12: reading the status field is mandatory; for the four-tier status label ↔ D2 label mapping see pattern 12; the machine-readable primary key remains D2's six-level mutually exclusive labels).
- **Append-only, never rewrite**: pattern library updates always append new entries; the conclusions of the existing 12 patterns are never rewritten; corrections go through new versions (same-origin discipline as D4 snapshot immutability).
- **Registration uses deterministic writes**: same origin as the D3 event log — case entries are written by a deterministic script/function (idempotent, same input same output, hand-editing forbidden); after writing, append the corresponding event, keeping "case library state ↔ event log" reconcilable.

### 8.1 Evidence-strength labels and making "known pitfalls" a knowledge asset (v2.2 increment, injected from the exemplar-library organization)

> Source (v2.2 note, design-blueprint.md §10.2 #6): mathmodel-exemplar patterns, the exemplar pattern library's per-entry three-tier evidence-strength labeling (★ ≥5 award-winning papers / ☆ 2–4 papers / ◆ canonical source) and its append-only "known pitfalls (hit in practice; do not repeat)" write-back section. Stacks on top of §8's existing admission rules; replaces no existing field.

- **Evidence-strength labeling field**: beyond §8's five admission elements, each case entry gains an "evidence strength" label — ★ (≥5 case hits) / ☆ (2–4) / ◆ (canonical source: directly supported by official docs/papers), or an equivalent case count; **entries without the label are refused admission** (same-tier gate as §8's "no status label, no admission").
- **"Known pitfalls" listed separately as a suite-level knowledge asset**: environment/tool pitfalls and lessons hit in practice (e.g., writing LaTeX via heredoc is off-limits, cp a backup before scripts edit tex, claimed robustness must actually be computed before it is written) are registered **separately from breakthrough cases**, and **append-only, never rewritten** (same-origin discipline as §8's append-only rule; the suite pitfall list and each skill's common-pitfalls quick reference are its consumers).
- **Ready-made instance**: math-paper-craft `references/math-writing-rules.md`, end-of-file "Sources" section — each source notes its absorbed points and permission boundaries; its **v2.2 increment source paragraph**, labeled by three-tier strength (◆/☆), is a ready-made instance of this pattern; that section's v2.1-and-earlier source paragraphs are not yet labeled.
