# reproduction-template — Restatement Template, Three-Level Historical Tagging, EGA/blog Layer Write Rules, Critical Question Templates

Load when: writing a restatement / consolidating wiki entries / attaching critical questions / when math-history material is involved / registering pattern numbers once a restatement is complete (math-seminar Steps 5, 6).

> Sources: organizational research (Séminaire Bourbaki — speakers report only others' results; criticism is work independent of creation; EGA/blog two-layer note culture), IntuitMath.skill (three-level historical tagging), Gowers practice (literature isolation), scientific-agent-skills (hypothesis-generation boundary discipline); excerpted from design blueprint §3.2.

## 1. Full Restatement Template (Bourbaki Track: restate others' results, do not write your own work)

```markdown
## Restatement: <result name> (<author, year>; <DOI/arXiv ID/zbMATH ID>)
- **Exact statement**: all quantifiers, assumptions, and conclusions included; no paraphrasing, no simplification, no "free translation" — mark every paraphrased spot item by item.
- **Proof idea**: the mainline route, listed step by step, one sentence per step.
- **Key lemma list**: each entry with a locator into the original text (theorem number/page).
- **Applicability boundary**: where the assumptions fail, known counterexamples, explicitly uncovered cases.
- **Relation to this research**: substitute / compress / support / orthogonal.
- **Open gaps**: gaps the authors acknowledge + gaps newly discovered during restatement.
- **Pattern number registration**: matched breakthrough pattern numbers (1–12) + one-sentence obstacle type; once the restatement is complete, append to the `notes/breakthrough-patterns.md` candidate case zone (process and append-only discipline in §5).
```

- A restatement is a paraphrase; label it `unverified` by default (D2); it must not be cited as a verified fact. Verification belongs to math-verify-chain; the restatement itself is not verification.
- **Similar precedents**: report similarity and the axes of difference (report format in `references/reading-loop.md` §4); do not declare "no precedent".
- **Boundary discipline** (hypothesis-generation): the restatement stage produces only "others' results + critical questions"; do not declare this research's conclusions' novelty or importance here — novelty judgment belongs to math-intake.

## 2. Three-Level Historical Tagging (IntuitMath.skill)

| Level | Criterion | Usage |
|---|---|---|
| verified history | Directly supported by primary literature | Citable as fact, with a locator |
| plausible reconstruction | Reasonable reconstruction but no primary source | Must be explicitly labeled "reconstruction"; must not be cited as historical fact |
| pedagogical analogy | Pedagogical analogy / simplified narrative | For explanation only; forbidden from entering the fact layer |

Hard rule (IntuitMath.skill): **Never invent precise dates, names, or original-paper claims.** Check every precise date, name, and original-paper claim against the source; if it cannot be found, downgrade to plausible reconstruction and label it explicitly.

## 3. EGA/blog Two-Layer Write Rules

- **EGA layer (settled knowledge → wiki)**: frozen once written, directly citable by other modules; every entry carries a **provenance header** (tools used / input summary / date / verification status label, D3) + a **locator** (citation anchor or theorem number). After freezing, corrections go into a new version; do not modify old entries (D4 snapshots are immutable).
- **blog layer (flowing observations)**: observations in progress, ungraded conjectures (`conjectural` / `unverified`), reading notes — not frozen; rewritable at any time.
- Triage criterion: can this entry be cited as fact by downstream? Yes → EGA layer (and it must pass verification first); no → blog layer.

## 4. Critical Question Templates (≥3 mandatory per restatement)

| # | Type | Template question |
|---|---|---|
| 1 | Definition question | Is the definition in the statement apt? With a weaker / more natural definition, does the conclusion still hold or become stronger? |
| 2 | Proof-step question | Which step is the most suspect? Is the key lemma actually used, or can it be bypassed? (point back to the original locator) |
| 3 | Applicability-boundary question | Where does the conclusion fail? Can it be extended to X / tightened to Y? Give one example each inside and outside the boundary |

- Every question must point back to an openable anchor in the original text; questions are the seminar's vehicle for criticism (Bourbaki: criticism is work independent of creation), not decoration.
- Critical questions are written to disk in the same file as the restatement; unanswered critical questions are written back to the problem registry (D4: the registry is the whole suite's write-back endpoint).

## 5. Pattern Number Registration (Restatement Output Field → Continuous Feed Line into the Pattern Library)

> Sources (v2.1 injection, design blueprint §9.3 #4): the Breakthrough Pattern Library `notes/breakthrough-patterns.md` (12 breakthrough patterns + a 26-case coverage table; supporting cases in its full curated table: cap set / sunflower / Wang–Zahl / FunSearch / Alpöge, etc.). Library case facts come from the case collection's records, with no independent verification.

The restatement template gains a new output field, **pattern number registration** (see the last line of the §1 template): once a restatement is complete, **append** the breakthrough pattern numbers (1–12) this case matched and the one-sentence obstacle type into `notes/breakthrough-patterns.md`'s **candidate case zone** — this makes the seminar a continuous feed line into the pattern library.

**Registration process**:

1. **Determine**: based on the outputs of close-reading steps ① and ② (reading-loop.md §5: obstacle type + breakthrough move), match the pattern numbers against the library's "pattern overview" table; multiple numbers may match — order by dominant obstacle (precedent: the Erdős discrepancy problem matched 3, 6, 9).
2. **Append**: one case per line into the candidate case zone, field format — `<case name (author, year)> | matched patterns <n, m> | one-sentence obstacle type | restatement file locator | registration date`; **before appending, grep the candidate case zone for duplicates; for a duplicate, merge only the locator and do not open a new entry** (this section and math-research-desk's `references/wiki-layers.md` §8 are two feed lines sharing the same zone). If the candidate case zone does not exist yet, add the `## Candidate case zone (seminar feed)` heading at the **end** of the pattern library file and append after it; apart from this new zone, do not touch the pattern library's existing sections or the coverage table.
3. **Append-only discipline**: the pattern library only appends candidate cases, **never rewrites existing pattern conclusions** (same-origin discipline as D4 snapshot immutability); whether a candidate case is promoted into a pattern's "representative case" / the coverage table is adjudicated by the pattern library's maintenance process — the seminar only feeds, it never adjudicates.
4. **Qualifiers travel with the entry**: credibility qualifiers are registered as-is with the entry and must not be upgraded — preprint with no journal acceptance record (Wang–Zahl 2025) / machine verification passed but not accepted, so not counted as solved (Alpöge RH/GRH claim 2026) / record improvement is not problem solving (FunSearch cap set n=8 record 496→512) / decisive breakthrough is not complete resolution (sunflower's c^w and union-closed sets' 1/2 remain open).

## 6. Card-ifying Restatement Outputs and Link Context (v2.2 increment — §10.2 #11, Zettelkasten tradeoffs)

> Sources: the official zettelkasten.de introduction (atomization "limiting each Zettel to one thought each", connection not a collection; Luhmann's output 50 books / 600+ articles — the Chinese-circle "70 books" claim does not match the official page's figures, which take precedence; output verified on 2026-11-29 by fetching the official zettelkasten.de introduction page: 50 books, 600+ articles, 150+ unfinished drafts) and the forum post "Using a zettelkasten in mathematics research" (thomasteepe: problem dossier, main axis, abandoned paths are never deleted); the canonical copy of the folder taxonomy is in math-research-desk references/folder-taxonomy.md §7 (same origin as this section; any change to either place requires dual-edit synchronization to prevent copy drift).

- **Split restatement outputs into three kinds of linkable cards that go into the desk wiki layer**: concept cards (definitions/notation) / theorem cards (exact statement + pointer to the proof idea) / literature cards (stable identifier + locator) — **one note, one idea**; do not cram a whole piece into a single file. Links between cards **must carry one sentence on "why they connect"** (link context — an unexplained link produces no knowledge and is unreliable for future navigation; same origin as the D6 locator culture).
- **Problem dossier main axis (problem dossier)**: registry/ entries = cards; the attack log = a linear main axis inside the dossier; wrong turns get their own branch and **abandoned paths are never deleted** (kept as housekeeping) — aligned with idea-forge's deadend+lesson discipline: lessons land inside the problem dossier, not scattered globally to pollute other problems; exposed subproblems open their own isomorphic dossiers.
- **Tradeoffs**: use cards for concept consolidation; **keep long-chain proofs and restatement bodies as single files** (splitting into cards breaks the chain instead); heuristics lists (Polya / Kalomitsines) become at-a-glance lists rather than being buried in a card pile — displayed side by side with the obstacle→pattern mapping table at math-idea-forge references/lakatos-loop.md §14.
