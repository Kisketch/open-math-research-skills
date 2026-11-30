# Lakatos loop and entry-triage detailed rules

> Load when: entry triage, goal freeze, or any step of entering the loop (including numerical/constructive probes and stop-loss). Carries all detailed rules for SKILL.md steps 1/2/8; for stuck triage and rerouting by obstruction type, also see §14.
> Sources: IntuitMath.skill (Lakatos six-step loop, Skeptic Pass, Bernstein Principle, transcribed via design blueprint §3.3), uber-polya (the Find/Prove split), Gowers' practice (the seven counterexample methods, perfunctory reduction), Davies et al., Nature 2021, VeryMath AI4Math (conjecture-lattice five variants / failure budget / status ladder).

## 1. Entry triage: the Find/Prove split + lane routing

- **The Find/Prove split** (uber-polya): what to find (unknown / data / conditions) goes to the Find problem set; what to prove (hypothesis / conclusion) goes to the Prove problem set; fill the problem's elements into the modeling mapping table (objects / relations / known / goal).
- **Lane routing (fixed, judged item by item)**:
  - Find-type with a programmatic exact checker (finite-certificate search / extremal construction / programmatically decidable counterexample search / constant optimization) → **search lane** (checker eligibility in `references/search-lane-checker.md` §1).
  - Prove-type / open-ended structural problems (unscoreable) → **prove lane**.
  - Criterion: can you write an exact checker that assigns validity + a score to candidate outputs? If not → stay in the prove lane's conceptual loop; **never force evolutionary/regression search**.
- **Narrow-problem sprint tier (BIRS-style)**: before starting work in the time-boxed window, restate the current state (known results / existing attempts / current best bounds), then begin.

## 2. Goal-freeze protocol (proposition immutability)

1. Freeze three elements: **the exact theorem statement + all quantifiers and scopes + allowed sources** (which results may be cited directly and which must be proven internally). Silent loosening is forbidden — any loosening must explicitly open a new version and record the reason; the proposition/signature is "the file's contract" and is immutable during the breakthrough campaign.
2. **If the proposition is suspected false → run the certified falsification pre-check before investing proof effort**:
   - Construct the negated proposition (an explicit statement that "a counterexample exists") and submit it to type checking;
   - **REFUTED**: report only if the negated proposition genuinely passes type checking;
   - **WITNESS_UNCERTIFIED**: the suspected counterexample witness is unverified;
   - **INCONCLUSIVE**: cannot be decided.
   This certified-refutation semantics counters "counterexample hallucination" (treating an unverified suspected counterexample as a falsification).

## 3. The Bernstein Principle cross-domain 12-item checklist

> Source: IntuitMath.skill, transcribed via the design blueprint; this file's 12-domain division is an execution checklist organized to the blueprint's "12 domains" requirement; if it conflicts with the upstream original, the upstream prevails; before formal citation, run a programmatic search to supply the source.

Check candidate cross-domain connections item by item; for each connection write one sentence on "what it reveals"; **keep it only when it reveals a simpler proof / invariant / computational method; otherwise discard it as noise**:

1. Probability and random methods; 2. Geometric intuition; 3. Algebraic structure; 4. Physical analogies (conserved quantities / variational principles); 5. Combinatorial counting; 6. Engineering approximation and numerical methods; 7. Number-theoretic structure; 8. Analysis and inequalities; 9. Topology and continuity; 10. Information theory and entropy; 11. Computer science (complexity / algorithmic paradigms); 12. Statistics and data patterns.

## 4. The Lakatos six-step main loop (run it in full each round)

1. **naive conjecture**: state the naive conjecture, tagged `conjectural`.
2. **attempted proof**: attempt the proof, writing clearly what each step uses.
3. **obstruction / counterexample**: record the blocker or counterexample — counterexamples must be concrete and verifiable (passing §2's certified-refutation semantics).
4. **refined theorem**: repair the theorem with §6 refinement moves, noting which intuition broke.
5. **rigorous proof**: prove the refined theorem again.
6. **post-rigorous intuition**: after the Skeptic Pass passes, distill an intuition summary of "why the refined version is true".

## 5. Skeptic Pass six questions (run every round; answer each in writing)

1. Are all quantifiers explicitly declared?
2. Checked degenerate / extreme / equality cases? (n=0/1, empty sets, extremes, equality-attained cases)
3. Checked the converse?
4. Hidden lemmas named? (lemmas silently consumed in the proof but never listed)
5. If the conjecture is false, what is the simplest counterexample? Which intuition broke?
6. Is the counterexample-search range recorded (even if finite)?

**Output contract sentence (verbatim)**: "**Do not claim a theorem is true until counterexample search has been addressed.**" (Do not claim a theorem is true without counterexample search — even a limited search range must have its range recorded.)

## 6. refinement moves (when stuck, mechanically generate new variants from the checklist)

Weaken the conclusion / strengthen the hypotheses / restrict the object class / turn equalities into inequalities.

## 7. Conjecture-lattice five variants and the failure budget

- Generate the five variants one by one for the base conjecture: `toy / weak / base / strong / analogous`, each annotated with "what changed and why it might help".
- Assign each **a failure budget 0–5** (0 = probably false … 5 = verification-ready); **entries with budget ≤1 get no proof effort** — archive only.
- Each claim carries one of the four-class evidence contracts: `source states` / `inference` / `candidate direction` / `verified result`; bare assertions are forbidden.

## 8. Gowers' seven counterexample methods: division of labor (numerical/constructive probes, shared by both lanes)

| # | Method | Division of labor |
|---|---|---|
| 1 | Test ready-made examples one by one (dictator/majority/parity/tribes-style tests for Boolean-function-type conjectures) | LLM can do directly |
| 2 | just-do-it staged construction (split the construction into finitely many stages completed segment by segment) | LLM can do directly |
| 3 | Probabilistic method (compute expectations/probabilities on random objects to estimate existence or nonexistence) | LLM can do directly |
| 4 | Generic examples (argue typical behavior on general objects) | LLM can do directly |
| 5 | Metavariable method (introduce undetermined parameters and solve the constraints backward) | AI casts a wide net + humans prune |
| 6 | Prove the opposite proposition first to find the key lemma | AI casts a wide net + humans prune |
| 7 | Successive approximation (iteratively refine approximate objects) | AI casts a wide net + humans prune |

- Methods 5–7 do **no open-ended autonomous exploration**: they are designed as the "AI casts a wide net + humans prune" interaction loop — the AI lists candidates in bulk, humans use their "nose" to pick directions, then the AI executes.
- **Perfunctory-reduction stop-loss** (the LLM failure mode Gowers recorded: reducing the problem to a narrower one with no substantive progress): count cumulatively within the session; **≥2 times triggers stop-loss** — pick one of three: restate from a new perspective / change lane / escalate to human pruning; continuing to reduce in place is forbidden (consistent with D10).

## 9. Data → conjecture (the Davies et al., Nature 2021 pattern)

- The AI "points out relations worth examining" within a large set of features/invariants — outputting **interpretable clues** (feature-importance rankings, candidate-relation tables).
- Symbolic tools (the search lane's PySR/PSLQ channels) and humans then turn the clues into propositions and prove them; **the model never directly claims a discovered theorem**.

## 10. Antipattern clauses (execute as a whole)

- Do not hide failed attempts and counterexamples (preserve productive failure; archive failed attempts as-is); do not mock historically wrong methods — explain their local logic; when uncertain, give the strongest proven version rather than overclaiming.
- "A beautiful explanation may mask a false claim" — the skeptic's re-check is trusted before formal cleanup (Skeptic before Formalizer).
- Exhausted budgets, fruitless searches, and failed proofs never constitute proof or falsification — see D2 for the four-state outcome rule; a failure records only the status + a one-line lesson, leaving the proposition's status unchanged.

## 11. Three-tier labeling of historical material (guarding against historical hallucination in the motivation stage)

- Label historical background item by item: `verified history / plausible reconstruction / pedagogical analogy`.
- Hard rule: "**Never invent precise dates, names, or original-paper claims**" — with no exact source retrieved, write plausible reconstruction or tag [CITATION NEEDED]; never fabricate.

## 12. Status ladder (strict progression; skipping tiers is void)

`background_map → candidate_conjecture → stress_tested → proof_obligations_ready → verification_ready`.
**verification_ready means only "may enter verification", not "verified"**; the verified label can only be granted by math-verify-chain (D2).

## 13. Historical Toolkit Narrative (seven-step historical narrative, optional routing)

Enable only when the user asks for topic-motivation / historical-narrative writing: the seven-step method Era → Toolkit-Had → Toolkit-Needed → Gap → Bold Attempt → Breakdown → Invention.
**Do not confuse with math-intake**: math-intake's `references/topic-assessment.md` §5 Toolkit Reconstruction (the seven-step toolkit-reconstruction checklist) is a different method — list the toolkit, find sources, mark gaps, write a reconstruction plan; this section is the seven-step historical narrative; the two are similar in name but unrelated in content.
**Source unverified**: a blueprint-transcribed entry; no upstream implementation or literature source was verified at writing time; before formal citation, first supply the source via math-seminar programmatic search.

## 14. Obstruction-type→breakthrough-pattern mapping table (blocker triage and rerouting)

> ⚠️ Pattern-number note (added in the v2.3 revision): the pattern numbers in the table below are **v2.1-era numbers** (old numbers from before the library-wide renumbering v2.1→v2.2; the table also carries pattern names — go by the names). The current library (the 564-line notes/breakthrough-patterns.md) locates patterns **by pattern name**, not by number; for old→new mapping examples see README §3.3 numbering notes.

> Source: `notes/breakthrough-patterns.md` (12 breakthrough patterns distilled from the 2015–2026 open-problem case collection; case facts are taken from the case collection's records and were not independently verified by this suite) + design blueprint §9.3 injection #5. Representative cases (author + year + case): Tao 2015 (Erdős discrepancy problem) / Piccirillo 2020 (Conway knot non-sliceness) / Koukoulopoulos–Maynard 2019 (Duffin–Schaeffer) / Wang–Zahl 2025 (three-dimensional Kakeya) / Park–Pham 2022 (the Kahn–Kalai conjecture).

**Triage order (fixed)**: after Lakatos loop step 3 records the obstruction, match it against the table below to locate the obstruction type → **first look up the matched pattern's "operation steps" and execute them item by item, and accept against that pattern's "executable checklist"** (diagnostic step 1 of the pattern library's usage instructions: multiple obstructions may co-occur; take 2–3 candidate patterns and probe in parallel); if the table misses or the chosen pattern fails, **then fall to the math-research-desk saturation escalation ladder tier** (`math-research-desk/references/wiki-layers.md` §6).

| Blocker (obstruction type) | → Breakthrough pattern (pattern-library section) | Representative case |
|---|---|---|
| Constant divergence / averaging collapse | Pattern 3: change the measure to repair a divergent recursion (entropy-ize) | Tao 2015 (EDP entropy reduction); GGMT 2023 (PFR) |
| Rigid hypotheses lock up induction | Pattern 4: relax-and-recycle | ALWZ 2019 (the decisive sunflower breakthrough; the c^w conjecture remains open); Koukoulopoulos–Maynard 2019 (Duffin–Schaeffer) |
| Degenerate/sticky configurations defeat the estimates | Pattern 5: counterexample structure theorem → layered exclusion | Wang–Zahl 2025 (three-dimensional Kakeya; no journal acceptance on record); Guth–Iosevich–Ou–Wang 2020 (Falconer 5/4) |
| The general case unreachable in one step | Pattern 6: intermediate proposition first, then reuse | Tao 2015 (logarithmically averaged Elliott first, then assembly) |
| Only an auxiliary object is missing | Pattern 7: dedicated construction of the missing auxiliary object | Viazovska 2016 (magic functions for sphere packing in 8/24 dimensions); Huang 2019 (matrix symbolization for sensitivity) |
| The tools fail collectively | Pattern 1: equivalent translation · cross-disciplinary grafting | Hao Huang 2019 (sensitivity via the Gotsman–Linial reduction); BDG 2016 (decoupling for Vinogradov's VMT) |
| Invariant equivalence fails | Pattern 2: change representation / change battlefield | Piccirillo 2020 (Conway knot non-sliceness, companion knot + s-invariant) |
| No structural entry point | Pattern 9: computational experiments feed back into theory | Tao 2015 (Polymath5 + SAT spectral anomalies feeding back); Smith et al. 2023 (aperiodic monotile enumeration locking the candidate) |
| Combinatorial explosion / proof size overrun | Pattern 10: machine-verifiable exit | Brakensiek et al. 2020 (Keller, DRAT certificate); GGMT 2023 (PFR in Lean, three weeks) |

**Lightweight budget tier (Pattern 8, fixed)**: keep a fixed-budget tier of "a few pages of elementary argument" attempts for every stuck conjecture (coupling-lemma-style small arguments between two frameworks; precedent: Park–Pham 2022 resolved the Kahn–Kalai conjecture with a few pages of elementary argument); **after three failures of the lightweight route on the same blocker, fall back to the heavy route or reroute to other patterns in the table above** (the stop-loss links to D10 and §8's perfunctory-reduction stop-loss). After rerouting, check off the matched pattern's checklist item by item; the phase must not be declared complete until all boxes are checked.

## 15. Unattended variant for automatic extension rounds (v2.4 increment: interfaces with math-autopilot)

> Sources: design blueprint §12.2 workflow steps 3–4 and §12.3 injection #2 (the v2.4 autonomy layer); Karpathy autoresearch (fixed-budget atomic attempts / a single editable artifact / uniformly formatted attempt logs); Anthropic's autonomous-operation research (duty-session driven).
> Variant boundary (fixed): this section governs only automatic extension rounds driven by **math-autopilot duty sessions** (the duty side enters this loop via its `references/duty-loop.md` four-step blocker-extension); human sessions execute §1–§14 exactly as written. This section is a newly added section: it replaces and rewrites no existing section's conclusions, and it **loosens no admission gate** for duty sessions — lane routing (§1), checker eligibility (`references/search-lane-checker.md` §1), and the Gowers seven-method division of labor (§8) apply to duty sessions unchanged.

- **Blocker triage (mechanical execution)**: duty sessions execute triage **mechanically** against the §14 mapping table (first look up the matched pattern's "operation steps" and "executable checklist"); **a failed pattern is never retried in place — three failures from the same cause mean switch patterns or fall back to the heavy route** (D10); pattern location follows the §14 v2.3 revision note: **locate by pattern name, not by number**. If the table misses or candidate patterns are exhausted, escalate per the saturation escalation ladder (the sole full-text home = `math-research-desk/references/wiki-layers.md` §6; the duty side only changes tiers and never rewrites that text).
- **Atomic-attempt discipline (Karpathy autoresearch)**: each extension round makes only atomic attempts within a **fixed budget** (enforced by the duty guard layer's four-dimension cap split; the agent reads only the remaining allowance); each attempt **changes a single editable artifact** (the conjecture file or the proof-draft file; all other artifacts frozen); all attempts are written to a **uniform-format log** (attempt ID / changed artifact / matched pattern name / input / output / success-failure with a one-line reason) so failures and successes are **comparable and replayable**. The evaluator is the truth — discoveries may only come from attempts that executed successfully; the evaluator and the producer are isolated (the search lane's solve() vs verify() separation applies unchanged).
- **Output trust tier (fixed)**: conjectures and pattern-library candidates produced unattended are always `conjectural` + pending human confirmation. The status ladder's (§12) strict-progression semantics are unchanged; unattended operation introduces no new ladder and skips no tier; the "verified" label still only comes from math-verify-chain (D2: the agent side defaults to `conjectural/unverified` throughout; A-grade labels are writable only by the verifier process, with the review state recorded as human-check-pending — see math-verify-chain's v2.4 batch-acceptance note).
- **Pattern-library candidate feed line (append-only)**: results tried out unattended are appended to the `notes/breakthrough-patterns.md` candidate case zone by the five elements (① obstruction type ② breakthrough pattern ③ when applicable ④ operation essentials ⑤ representative source) + **the matched pattern name**; the candidate case zone is **append-only, never rewritten** (existing pattern conclusions and existing case entries get zero rewrites), and each entry carries **pending human confirmation**; before appending, grep the candidate case zone for duplicates (the same zone and the same rules as `math-research-desk/references/wiki-layers.md` §8). The matched-pattern field's canonical wording lives solely in wiki-layers §8 (matched pattern name; the current-library number may be attached), kept in synchronized double-edit across three places with autopilot `duty-loop.md` §8 step 3 (v2.4 revision note).
- **The verification exit does not shrink**: unattended operation changes nothing about the verification exit — every candidate conclusion (proof / certificate / counterexample) still goes to math-verify-chain's four-tier check (L1→L4; never stop at the first tier); whatever fails verification stays `conjectural/unverified` and must not enter the fact layer; exhausted budgets, fruitless searches, and failed proofs, per §10, still never constitute proof or falsification (the duty side has no power to self-apply acceptance labels; acceptance grading belongs to math-verify-chain).

## 16. The bold lane round protocol (the v2.5 increment)

> Sources: `notes/full-auto-spec.md` §5 (the bold lane protocol; the spec is the sole normative home of the v2.5 full-auto layer) and §3 INV-9 (the bold-lane ring-fence), transcribed via design blueprint §13.4 and §13.6 injection #3; ShinkaEvolve (novelty rejection sampling).
> Boundary (fixed): this section is a newly added final section — it replaces and rewrites no existing section's conclusions and **loosens no admission gate**: lane routing (§1), checker eligibility (`references/search-lane-checker.md` §1), the status ladder (§12), and the verification exit (§15) apply to bold rounds unchanged. The bold lane is a dedicated speculative-exploration track inside duty rounds where **precedent is not required and radical hypotheses are allowed**; its purpose is to create the precedents the mainline lacks (pattern-library misses, tension-bearing hypotheses, plateau-breaking probes); **everything it produces is `conjectural` until the four-tier verification ladder says otherwise**.

- **Entry conditions (any one opens a bold round; otherwise stay in the §4 mainline loop)**: ① the §14 pattern-mapping table missed; ② both adjudicators agree no precedent applies (the v2.5 adversarial dual-verdict instrument; a single verdict alone never opens the lane — fail closed to the mainline); ③ the mainline is at a plateau (the stop signals are approaching); ④ the charter enables it. Mode default (spec §2): on by default in `full-auto`; off in `supervised` unless the charter enables it.
- **Radical-hypothesis rules**: an unproved lemma MAY be assumed inside an attempt only with the assumption **declared in the attempt header**, and such an attempt's output is **conditional only** (`conjectural`); new definitions MAY be drafted **in quarantine only** — they never modify or override registered statements (append-only, INV-3/INV-6).
- **Atomic-attempt discipline unchanged (§15 carries over verbatim)**: fixed-budget atomic attempts, a **single mutable artifact** per attempt, uniform-format attempt logs, the evaluator is the truth, proposer tiering still puts exhaustive/specialized solvers first — the bold lane changes **what may be tried**, never how attempts are run or graded.
- **Novelty gate (rejection sampling before execution)**: before a bold attempt executes, check similarity against the quarantine + the evidence ledger (embedding or text overlap; an LLM novelty judge is advisory only); near-duplicates of already-tried attempts are **rejected before any budget is spent** (ShinkaEvolve mechanism); the rejection rate reports in the round summary.
- **Budget ring-fence (INV-9)**: `bold_lane_cap` defaults to **20% of the round-level budget** (charter-configurable, 10–30%); guard-enforced and separate from the mainline cap — **mainline budget never flows into the bold lane and vice versa**; exhausted → the bold lane stops for the session while the mainline is unaffected; the cap is never reallocatable (spec §4.3 domain 3).
- **Quarantine**: bold artifacts live in `conjectures/bold/` (a quarantine subdirectory of the existing `conjectures/` layer), each with a provenance header **`bold-lane: conjectural`** + attempt ID; they are **never cited as facts** (D2: anything below `machine_checked` must not be cited as facts).
- **Upgrade path — the kernel check is the only exit (INV-4 only)**: quarantine candidate → math-verify-chain's four-tier verification ladder (L1→L4, **no threshold relaxation in any mode**) → pass → exits quarantine into the **normal ledger** (`machine_checked` + `human-check-pending`; the flag is non-blocking in full-auto) and the case is appended to the Breakthrough Pattern Library **candidate case zone** (append-only, pending human confirmation — bold successes become tomorrow's precedents, the precedent-generation loop); fail → stays quarantined with the D9 one-line lesson.
- **Write-back**: bold attempts write back to the task board per the four result states with D2 labels; bold progress (attempts run, novelty rejection rate, best quarantine candidate) reports in the handoff summary.
