# topic-assessment — Topic assessment and attack plan (math-intake detailed rules)

Load when: scoring, making abandon decisions, or writing attack plans / Research Question Cards (math-intake workflow steps 6/7).

> This file is math-intake's detailed-rules home: the fatal-flaw gate details, the five-dimension scoring details, the composite formula, the 10 topic-selection lenses, workload reduction and task splitting, the full Research Question Card template, the opening trio, and the seven steps of Toolkit Reconstruction (optional).
> Follow `notes/shared-discipline.md` (D1–D10) throughout; this file depends particularly on D5 (claim strength never exceeds evidence strength), D9 (abandon decisions cite literature), and D10 (bounded budget).

## 1. Fatal-flaw upfront audit (before all scoring; methodology absorbed from Supervisor-Skills idea-evaluator, wording rewritten)

- Output format: each fatal flaw = {detection rule, evidence locator, defense strategy}; **register at most two** — this forces prioritization.
- **Short-circuit rule**: if any flaw is graded CRITICAL → **immediately output Reject and Pivot (abandon the topic + give a pivot direction), skipping all scoring** — "don't decorate a rejection".
- Fatal flaws common in mathematical topic selection, with detection rules:

| Flaw | Detection rule | Defense strategy |
|---|---|---|
| The problem is already solved/refuted and the source is not updated | Novelty quick scan hits a directly isomorphic result | None — CRITICAL; pivot to its follow-up open variants |
| The statement is trivially true (vacuous) | Minimum-value substitution + ∃ trap check hits | Restate to tighten hypotheses; if it cannot be fixed, CRITICAL |
| Required techniques far out of reach | Toolkit Reconstruction lists gaps with no reduction path | Reduce structurally to a reachable tier; if it cannot be reduced, CRITICAL |
| Contradicts known strong results with no explanation | Check item by item against the SOTA table | Locate the source of the contradiction; if it cannot be located, CRITICAL |

## 2. Five-dimension scoring details (each dimension 1-10, starting from 5)

**Scoring discipline**: every dimension **starts at 5**, and any move must cite evidence (D5); mechanistic judgments must be flagged "mechanism-based, not yet confirmed by data" and name one validation experiment; when the gain may come from peripheral factors, cap that dimension's score first.

| Dim | Name | Scoring basis | Evidence required |
|---|---|---|---|
| F | Feasibility | Tool accessibility, reduction paths, existing partial results | Precedents + workload-reduction output |
| I | Impact | Number of downstream problems affected once solved | Dependency edges / downstream list (registry) |
| N | Novelty | Whether the difference axes genuinely exist | Novelty quick scan records (complete search boundary) |
| R | Risk/crowding (reverse dimension) | How many are attacking the same problem and the collision risk; the more crowded, the lower the score | Public attack-in-progress records (seminar watch) |
| M | Mechanism support | Whether a testable mechanistic explanation exists (not just "it should hold") | Mechanism-based arguments may score 8-9, but must be flagged + name a validation experiment |

- Composite formula (optional, ranking aid only, **does not replace the fatal-flaw audit**): `P = 0.30F + 0.30I + 0.20(6−R) + 0.20M`.
- Abandon decision (D9): low P or ≥1 non-CRITICAL flaw → Decision takes read more / stop; the ABANDON rationale must cite published literature that already contains that result — no abandoning on impressions.

## 3. Ten topic-selection lenses (high-transfer checklist)

The first 4 are suite-fixed names; the last 6 are suite-built (linked with math-idea-forge's conjecture lattice / saturation escalation ladder):

1. **Tension Hunting**: find tension points where "intuition says A but known results suggest B".
2. **What Changed**: new tools / new theorems / new compute make an old problem attackable — ask "what differs between now and ten years ago".
3. **Boundary Probing**: at the boundary of a known theorem, look for the first exceptional parameter / first counterexample.
4. **Explain-It Test**: can you explain "why this problem is hard" to someone outside the area — if you cannot, you have not grasped the mechanism.
5. **Specialize-then-Generalize**: attack a solvable special case first, then push back to the general form (conjecture lattice toy/weak tiers).
6. **Invert the Problem**: invert the problem's direction (saturation escalation ladder "invert the problem" tier).
7. **Data First**: compute before conjecturing — LMFDB/OEIS/numerical experiments first rule out known cases; AI supplies interpretable clues and symbolic tools turn clues into propositions (the Davies et al., Nature 2021 pattern: the model never directly claims to have discovered a theorem).
8. **Cross-Transfer**: keep cross-domain connections only when they reveal a simpler proof / invariant / computational method; otherwise treat them as noise (Bernstein Principle discipline).
9. **Weaken-to-Solvable**: cut an unattackable strong conjecture into verifiable tiers (linked with math-idea-forge's conjecture lattice five variants).
10. **Revisit Dead Ends**: re-read the registry's dead-end ledger — in failed idea + lesson entries, look for the "one step away" shortcut.

## 3A. Attackability signals (neighborhood maturity judgment) (v2.1 injection; linked with notes/breakthrough-patterns.md)

> ⚠️ Pattern-number note (added in the v2.3 revision): the pattern numbers cited in this section and in §4 are **v2.1-era numbers** (old numbers from before the Breakthrough Pattern Library's v2.1→v2.2 full-library renumbering); in the current library (the 564-line version of notes/breakthrough-patterns.md), **locate by pattern name**, do not search by number; see README §3.3 numbering notes for old→new mapping examples.

> **Source**: the breakthrough case library `notes/breakthrough-patterns.md` (distilled from a 2015–2026 case collection of open-problem breakthroughs: 40 entries deduplicated into 26 cases / 12 breakthrough patterns) and the design blueprint's §9.2 selected-cases table. Case facts (authors, years, arXiv numbers, publication status) are taken from that case collection and have not been independently verified in this file; the case collection's own credibility qualifiers are **preserved as-is** (decisive breakthrough ≠ complete solution; preprint acceptance status reported truthfully). **Use**: as case-based criteria for the F dimension (Feasibility) and lens 2 (What Changed) when scoring in step 6, and as a neighborhood maturity judgment before writing the attack plan in step 7; on any signal hit → register "signal number + case source + pattern number" in the F dimension's evidence column; signals ②③④ are the "just happened" type (What Changed), and their basis goes directly into the RQC's Why now field.

**Six upfront signal types** (pattern number = pattern number in `notes/breakthrough-patterns.md`):

1. **① An equivalence reduction chain already exists but no one has walked it to the end** (pattern 1) — the literature already has ready-made equivalence reductions and no one in the field has walked the last leg. Cases: the Gotsman–Linial reduction → the Sensitivity Conjecture finished by Hao Huang in a few pages in 2019 (arXiv:1907.00847); Weaver's KS_r restatement → Kadison–Singer solved by MSS in 2015 (arXiv:1306.3969); Gallagher's 1971 equivalent statement → Duffin–Schaeffer proved by Koukoulopoulos–Maynard in 2020 (arXiv:1907.04593).
2. **② A strong tool just appeared in a neighboring discipline and has not yet been brought to this problem** (pattern 1/8) — force a method-portability scan over recent papers. Cases: the CLP polynomial method (2016) was ported to attack cap set within weeks of publication: CLP → Ellenberg–Gijswijt → Tao slice rank (Annals 185 (2017) 339–343); the 43-year union-closed sets impasse was unlocked by Shannon inequalities from neighboring information theory (Gilmer 2022, arXiv:2211.09055), which doubles as a signal ③ example.
3. **③ The first nontrivial improvement just appeared** (pattern 8) — after a first breakthrough the community often simplifies and amplifies at "internet speed"; entering at that moment has the best payoff. Cases: the sunflower threshold's first change in 60 years (ALWZ 2019, arXiv:1908.08483; **decisive breakthrough, the c^w conjecture remains open**); union-closed sets' first change in 43 years (Gilmer 2022's first constant lower bound 0.01, relayed onward to ≈0.449; **the 1/2 conjecture remains open**); the Falconer distance threshold 4/3→5/4 (Guth–Iosevich–Ou–Wang 2020, arXiv:1808.09346; **full resolution at threshold 1/2 remains open**).
4. **④ Computational experiments reveal an anomaly** (pattern 9) — the general theory has had no entry point for years, but small cases are computable and precise critical data already exist. Cases: EDP — SAT experiments gave a critical length of about 1160/1161 for discrepancy ≤2 (Konev–Lisitsa 2014; the case collection's two entries with different notations are both kept as recorded) + Polymath5 data revealed a spectral anomaly, which Tao in 2015 distilled into a principle that fed back into the general proof (arXiv:1509.05363).
5. **⑤ Only one explicit auxiliary object is missing** (pattern 7) — between the known bound and the target bound stands only one explicit object (magic function / majorant / symbolized matrix). Case: the Cohn–Elkies LP bound at E8 was already within a factor of 1+10^-14 of optimal, missing only the "magic function" → Viazovska in 2016 built it specially inside modular forms (arXiv:1603.04246; Annals 185 (2017) 991–1015), and sphere packing in dimensions 8/24 was then solved.
6. **⑥ Special-case / constrained-version results can be linked up** (pattern 2) — after a change of representation or a framework upgrade, existing scattered special-case results serve as link points. Case: Wang–Zahl 2022 sticky special case (arXiv:2210.09581) paved the way for Wang–Zahl 2025 full dimension of the 3D Kakeya set (arXiv:2502.17655; **as of the case collection's retrieval date (2026-11), no journal acceptance record was seen** — preprint credibility checked via the community vetting chain recorded in pattern 2 of the Breakthrough Pattern Library: Tao endorsement / Guth survey / Bourbaki seminar talk / streamlined reproof).

## 4. Attack plan details (step 7)

> ⚠️ Pattern-number note (added in the v2.3 revision): the pattern numbers cited in this section's "verification outlet first" item are **v2.1-era numbers** ("pattern 10 dual channel" = old 10 "machine-verifiable outlet"; the current library splits it into pattern 6 "certificate-based adjudication" and pattern 11 "blueprint + synchronized formalization"); in the current library, **locate by pattern name**, do not search by number; see README §3.3 numbering notes for old→new mapping examples.

- **Reduce workload before starting work** (equational_theories workload-reduction experience):
  - Structure reduction: decompose the object class by generators, compute the **small generating set** first, then dispatch; do not brute-force the whole object class;
  - Symmetry duality: use symmetries / invariants to reduce dimension;
  - Transitive-closure-type problems: compute the closure's generating set first and reduce the problem to generating relations.
- **Split into small-granularity verifiable tasks**: each task = {goal (verifiable criterion), input, expected output, acceptance criteria (acceptance_criteria), forbidden claims (forbidden_claims), budget (D10)}; granularity small enough that "one session can verifiably finish it"; task entries are isomorphic to the math-research-desk task board schema.
- **Verification outlet first** (v2.1 injection; pattern 10 dual channel; source: `notes/breakthrough-patterns.md` pattern 10 and the design blueprint's §9.2 selected-cases table #6/#8): fix the verification format at the very start of the project, then design the proof route — channel a: SAT/LP certificate-based exhaustive search (reduce to a standard decision problem + symmetry breaking to compress the search, producing a certificate a third party can re-verify, e.g., DRAT); channel b: Lean blueprint dependency graph (fine-grained lemma dependency graph; verification and proof grow in sync). Lessons from three cases: the Keller conjecture (Brakensiek–Heule–Mackey–Narváez 2020) — "decide the verification format while designing the proof route" (SAT reduction + symmetry breaking + an about-30GB DRAT certificate handed to a third party for re-verification); the Kepler conjecture (Hales + Flyspeck 2017) — "design the proof structure to be formalization-friendly" (250 pages + 3GB of data left the 12-member referee panel able to declare only "99% certain"); PFR (GGMT 2023) — "verification and proof grow in sync" (the Lean formalization finished in about three weeks, no sorry, and caught a missing 2-torsion group assumption that was fed back into the paper). **Check**: the RQC's Approach sketch must state the chosen verification format (channel a/b + certificate type or blueprint target); if not stated, do not enter math-idea-forge (linking to its outlet discipline).
- **Close with a Research Question Card** (claude-scholar template, fields suite-fixed):

  ```
  Question: <the precise problem (identical to the registry's precise_statement)>
  Why now: <the What Changed basis>
  Prior art & difference axes: <precedents + similarity and difference axes>
  Approach sketch: <attack route and first milestone>
  What would falsify it: <counterexample construction conditions — specific down to parameters and construction method>
  Minimal next action: <the next minimal verifiable action>
  Decision: explore | read more | run experiment | stop   # required, one of four
  ```

- **The opening trio** (handoff; the special-year opening-materials tradition — organizational research: IAS/SLMath special years open with Learning Seminar catch-up + a starting-point survey):
  1. Learning list = the Learning Seminar topic list (hand to math-seminar for catch-up);
  2. Starting-point SOTA table (best known bounds / known results and sources, written into survey/);
  3. First breakthrough gate (expansion of the RQC's Minimal next action; hand to math-research-desk for scheduling or go straight into math-idea-forge).

## 5. The seven steps of Toolkit Reconstruction (optional; suite-built method — the tool rebuilding checklist)

> **Not math-idea-forge's same-named method**: the Historical Toolkit Narrative in math-idea-forge `references/lakatos-loop.md` §13 (the seven historical-narrative steps: Era → … → Invention) is a historical-narrative method for writing topic-selection motivation; this section is a rebuilding checklist for "filling in missing tools". The two have similar names but unrelated content — do not mix them.

1. List the concepts and tools the problem depends on;
2. For each concept, find standard textbook / lecture-notes sources (programmatic search, D6);
3. Identify which tools mathlib already has (verify signatures with leansearch/loogle);
4. Mark the gaps (no library, no textbook, folklore only);
5. For each gap, write a minimal rebuilding plan (lemma list + dependency order);
6. Verify each rebuilt tool one by one with a minimal example (compile-first);
7. Write the list and the plan into the prerequisites section of PROBLEM.md.

## Source mapping

| Source | Points absorbed | Where they land |
|---|---|---|
| Supervisor-Skills idea-evaluator | Fatal-flaw gate + five-dimension scoring (CC BY-NC-SA: methodology absorbed, wording rewritten, not copied verbatim) | §1, §2 |
| VeryMath AI4Math-Auto-Research | Composite formula weights (methodology absorbed; its LaTeX template not copied) | §2 |
| claude-scholar | Research Question Card template (including the falsify/Decision fields) | §4 |
| equational_theories | Workload reduction (small generating set) | §4 |
| Davies et al., Nature 2021 | Data First: AI clues + symbolizing them into propositions; the model never claims to have discovered a theorem | §3 |
| Organizational research (special-year opening materials) | The opening-trio tradition | §4 |
| breakthrough-patterns Breakthrough Pattern Library (2015–2026 breakthrough case collection, 26 cases) | The six upfront attackability signal types (neighborhood maturity judgment) + verification outlet first (pattern 10 dual channel); case facts not independently verified, credibility qualifiers preserved as-is | §3A attackability signals, §4 verification outlet first |
