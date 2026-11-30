# Breakthrough Pattern Library (breakthrough-patterns)

> **Meta-information**
> - Generation date: 2026-11-29; maintained at: `notes/breakthrough-patterns.md`
> - Source: the case collection "open problems of the last 10 years (2015–2026) that were solved / achieved decisive breakthroughs" provided with this task, totaling **40 entries**. All facts, numbers, and links in this document are taken from that material; no new facts beyond the material were introduced. Conflicts within the material are noted centrally in §3, of which **3 literature conflicts were corrected through this session's arXiv page fetches and searches** (C1–C3; verification evidence in §3).
> - Case statistics: after deduplication, the 40 entries yield **26 distinct cases** (sphere packing E8/Leech counted as 1 combined; Kelley–Meka 3-AP and PFR counted as 1 per the material's merged narrative). The 26-case → pattern mapping is in the §4 coverage reconciliation table.
> - Purpose: for use by the "frontier mathematics open problems research" skill — first diagnose the obstacle type with the §1 quick-reference table, then enter the corresponding pattern to run the pre-flight signal check and the executable checklist.

---

## 0. Cross-Pattern Common Standards

### 0.1 Four-Tier Verification Status Labels S1–S4 (mandatory on every result)

Source: the explicit lessons of the two AI-era entries in the case collection — the LeBrun–Salamon entry (case collection entry 39): "unchecked AI claims must never be conflated with verified results"; the Alpöge RH entry (entry 40): "machine verification passing and human understanding are two gates that must be assessed separately."

> **Naming note (v2.5 revision round)**: these case-library status tiers are numbered **S1–S4** (Status) and were numbered L1–L4 before this round. The rename removes a same-name-different-meaning collision with the suite's Lean four-tier verification ladder L1–L4 (design-blueprint §5 / `math-verify-chain/references/lean-grading.md`: L1 compile / L2 axiom audit / L3 kernel replay / L4 independent checker), which blueprint §8.3 requires to be the suite-wide meaning of the L1–L4 numbering. The two numberings are unrelated: S1–S4 grades a *result's verification/social standing* (who has checked it: claim → machine verification → peer acceptance → human understanding); the Lean L1–L4 ladder grades *how a Lean proof was mechanically checked*. The old→new mapping is 1:1 (L1→S1, L2→S2, L3→S3, L4→S4), so pre-revision citations (e.g., the `archive/v2.4/` snapshots and older case notes) remain readable. Line-count note: the library is 566 lines after this note (564 before it); the pattern-number notes elsewhere in the suite that cite "the 564-line version" refer to this same library at its pre-rename edition, and their locate-by-pattern-name rule is unaffected.

| Label | Meaning | Evidence for reaching it (instances within this case collection) |
|---|---|---|
| **S1 Claim** | Someone (human or AI) asserts the result holds | Only arXiv/blog/press claims (e.g., most of the unchecked manuscripts in the OpenAI 2026-10 batch) |
| **S2 Machine verification** | The proof has been machine-verified line by line | A Lean whole-library proof with no sorry (PFR, LTE); SAT DRAT certificates checked by a third-party checker (Keller, Pythagorean triples); coverage and sorry counts explicitly recorded |
| **S3 Peer acceptance** | The community has completed its examination | Journal peer review (Annals/Inventiones, etc.); or an authoritative expert public verification chain (Bourbaki seminar, core-expert surveys, later independent streamlined proofs — Wang–Zahl Kakeya and MIP*=RE are recognized this way) |
| **S4 Human understanding** | The readable proof has been absorbed by the community | The human-readable full text is published, has entered textbooks/surveys, and is widely reused (e.g., the Guth–Katz method systematized into a textbook) |

**Hard rules**
1. unchecked AI claims are S1 across the board and must not be counted as "solved".
2. **S2 ≠ S3**: machine verification passing does not equal community acceptance (Alpöge RH: about 17 million lines of Lean pass 〔verified 2026-11-29: independently corroborated by the official verification record, see §3 C10〕, but the human-readable full proof has not been published and Granville, Radziwill, et al. criticize that no one yet understands the proof; acceptance is stalled).
3. Once S2 is reached, the **readability reconstruction** step is mandatory.
4. Formalization coverage and the sorry count must be recorded explicitly — "partial formalization" must not be stated as "complete formalization" (lesson of the LeBrun–Salamon entry: only "attached online partial Lean verification").
5. Declare AI involvement truthfully: label the paper's self-description (first-hand) separately from second-hand reports (the link between LeBrun–Salamon and the OpenAI result family is second-hand reporting).

### 0.2 Global strategy: cheap-clever routes first (no tool worship)

The original implication of case collection entry 8 (Park–Pham): a heavily fortified conjecture does not necessarily need heavy machinery; a few pages of "elementary but structurally clever" coupling argument may be lethal in one strike. Corroboration: Huang 2019's full proof is about 5 pages; Piccirillo reportedly finished in under a week (per media reports); GGMT's entropy argument is "almost a minimal modification". **Before deploying heavy machinery, first spend a fixed budget attempting cheap-clever routes** (operationalized in Pattern 10); short proofs are extremely cheap to absorb and verify, and should always enjoy high priority.

---

## 1. Stuck-Signal Quick-Reference Table

| The sticking point you see (pre-flight diagnostic signal) | Go to pattern |
|---|---|
| "X and X′ are indistinguishable under all known criteria" — the criteria fail collectively | Pattern 1 |
| Iterative arguments lose an exponential factor / their constants diverge at each step; averaging arguments collapse to zero | Pattern 2 |
| A "polynomial vs exponential" gulf separates the known bound from the target bound; the invariant is a nonlinear function | Pattern 3 |
| The upper bound is near-optimal (gap at the 1+10⁻¹⁴ level) and one function/matrix/measure is missing to seal it; or a conditional proof already exists | Pattern 4 |
| Estimates repeatedly fail against the same class of counterexample configurations; overlap terms are uncontrollable; twenty years of only ε-level progress | Pattern 5 |
| A finite but astronomically large decision problem (a 2⁴⁸⁹ clique, a 2⁷⁸²⁵ coloring); proof size exceeds what peer review can carry | Pattern 6 |
| A neighboring discipline has ready-made strong tools or a ready-made "relaxed version" concept that this domain cannot reach | Pattern 7 |
| The main problem = "uniformity input + combinatorial output", and the input itself is an independent open problem | Pattern 8 |
| Construction-type goals with no systematic method; records unbroken for years; experimental output showing regular anomalies | Pattern 9 |
| A heavily fortified conjecture that the community assumes needs heavy machinery, while the real sticking point is "the two frameworks lack a coupling" | Pattern 10 |
| A modularizable proof but human review/collaboration overloaded; a major result needing rapid community vetting | Pattern 11 |
| Before an AI-involved result enters the achievements list; batches of AI claims with truth and falsity mixed | Pattern 12 |

---

## 2. The Twelve Breakthrough Patterns

### Pattern 1: Change representation / change battlefield (equivalence-class transport)

**Obstacle type**: the invariant blind spot — the problem object and some equivalence class of it (a knot's mutant, the same knot trace/companion, the same ultrapower) share all known criteria, so any direct attack falls flat. What fails is "the object being tested", not the tools themselves.

**Breakthrough move**: don't change tools; change the object being tested. Move the battlefield to another representative or companion object inside the equivalence class, so that strong tools sensitive to that equivalence relation become usable again, then transport the conclusion back to the original object through the equivalence relation.

**When it applies (pre-flight signals)**
- The literature explicitly records "X and X′ are indistinguishable under all known invariants" (case collection entry 3: the Conway knot and its mutant companion knot share Khovanov homology and every other known non-slice criterion — "the direct discrimination tools fail collectively").
- The failure stems from one specific equivalence relation, and there exist companion objects not yet exhaustively tested (trace, companion, mutant, dual, extension).
- The tools themselves are strong enough; they are just hitting an "immune" object.

**Operational steps (AI can execute these directly)**
1. Inventory all known criteria/invariants on the problem object, annotating which equivalence relations each criterion is invariant under;
2. Identify the equivalence relation that makes the criteria fail collectively (in the case: the mutation equivalence of knots);
3. Enumerate the other representatives in the equivalence class and the object's companion constructions (mutant, trace, companion, etc.);
4. Probe one by one: on which companion object do which strong tools regain discriminative power (case: the Rasmussen s-invariant is mutation-sensitive and was applied to the companion of the trace);
5. **Prove the transport lemma first**: the conclusion on the companion object can be carried back to the original object through the equivalence relation (case: the trace's companion is not slice ⇒ the Conway knot is not slice);
6. Complete the proof on the distinguishable representative and transport it back.

**Failure modes and countermeasures**
- The substituted representative is distinguishable but the conclusion fails to transport back (the equivalence relation does not preserve the target property) → the transport lemma must be proven first; if it cannot be proven, look for a finer equivalence invariant to serve as an intermediate.
- The equivalence class is too large to enumerate → enumerate only the typical representatives "sharing all known criteria with the original object".
- The strong tools give trivial answers on the companion object → switch to higher-order invariants more sensitive to that equivalence relation.

**Representative cases**
- Lisa Piccirillo (2018/2020), "The Conway knot is not slice", Annals of Mathematics 191(2):581–591 (2020), https://arxiv.org/abs/1808.02923 — constructed a companion knot sharing the Conway knot's knot trace and discriminated with the mutation-sensitive Rasmussen s-invariant; per media reports she completed it in under a week during her PhD (case collection entry 3).
- (Partial fit) Ji–Natarajan–Vidick–Wright–Yuen (2020), "MIP*=RE", https://arxiv.org/abs/2001.04383 — the Connes embedding problem was refuted after the battlefield was switched via the Hadwin et al. translation "equivalent to a characterization by approximate quantum correlations" (the main battlefield translation is in Pattern 7; case collection entry 21).

**Executable checklist**
- [ ] All known criteria and their invariant equivalence relations inventoried?
- [ ] ≥3 companion/equivalent objects enumerated and tools tried on each?
- [ ] Transport lemma proven first (or disproven, recorded, and archived)?
- [ ] Return path closed (companion-object conclusion ⇒ original-object conclusion)?

---

### Pattern 2: Change the measure (cardinality → entropy, pointwise → logarithmic average)

**Obstacle type**: the increment trap — iterative arguments lose an exponential factor per step or their constants diverge (PFR: the cardinality-increment recursion ran for 30 years "with the constants exploding, never converging to polynomial", case collection entry 19); or nonlinear operations such as union/multiplication collapse every "averaging/weighting" argument to a zero proportion (union-closed: 43 years of only a logarithmically decaying proportion, entry 7).

**Breakthrough move**: replace the "measure" the argument runs on. Substitute Shannon entropy for cardinality, random-variable distributions for sets, logarithmic averages for ordinary averages — so the constants converge automatically under the entropy inequalities. Entry 19's characterization: "almost a minimal modification that fixes the 30-year divergent recursion".

**When it applies (pre-flight signals)**
- In the recursion, the constant is multiplied by K or loses an exponential factor at each step, and numerical simulation shows divergence.
- Averaging/weighting arguments are collapsed to zero by nonlinear operations.
- The statement can be naturally rewritten in distribution/random-variable language (multiple set coverage ↔ distributions and copies).

**Operational steps (AI can execute these directly)**
1. Write out the statement's "set version ↔ distribution version" bilingual correspondence (|A+A| ≤ K|A| ↔ the entropy inequality; multiple coverage ↔ distributional copies);
2. Rewrite each iterative step's loss as information (entropy increase / entropy decrease / conditional entropy);
3. Control each step's loss with a Shannon inequality chain and check whether the constants converge to the target statement;
4. If only a weak version comes out (e.g., Green–Tao 2010's exponentially weaker ePFR), refine it by introducing second-order random structure — GGMT quantified weak PFR into a polynomial bound using "the entropy increase of the union of two independent samples" plus random-subspace language (entries 9/19);
5. After proving in entropy language, translate back to the set statement and check item by item that the algebraic hypotheses (torsion subgroup, nonempty, etc.) were not lost in the rewriting.

**Failure modes and countermeasures**
- The entropy version is weaker than the original statement (only exponential-level) → check step by step where the entropy inequality chain is loose; introduce conditional entropy / random subspaces (the GGMT route).
- The distribution rewriting loses algebraic hypotheses → keep them explicit; the Lean formalization of PFR once caught a "missing 2-torsion hypothesis", prompting the main paper to add the nonemptiness hypothesis (entry 9 citing Tao's blog of 2023-11-18, a first-hand account).
- The average → pointwise upgrade fails → switch to the entropy-decrease / transference arguments of Pattern 8.

**Representative cases**
- Gowers–Green–Manners–Tao (2023), "On a conjecture of Marton" (PFR over F₂, proposed by Marton in the 1990s), Annals of Mathematics 201(2) (2025), https://arxiv.org/abs/2311.05762 — cardinality → entropy; the 30-year divergent recursion converges to Marton's original statement of 4K² (entries 9/19/35).
- Justin Gilmer (2022), the first constant lower bound for the union-closed conjecture (0.01; posed 1979), https://arxiv.org/abs/2211.09055 — a constant "fell out for free" from the Shannon inequalities; within weeks the community relayed it up to (3−√5)/2 ≈ 0.382, with the current best about 3.59/8 ≈ 0.449 (Chase 2023 et al.); the full 1/2 conjecture remains open (entry 7).
- Kelley–Meka (2023), the quasi-polynomial Roth upper bound for 3-APs, FOCS 2023, https://arxiv.org/abs/2302.05537 — the entropy method's debut in additive combinatorics (entry 9).
- Tao (2015), the entropy-decrease argument for EDP (crosses with Pattern 8), https://arxiv.org/abs/1509.05363.

**Executable checklist**
- [ ] The set ↔ distribution bilingual statement written out?
- [ ] Each iterative step's loss expressed as information?
- [ ] Constant convergence verified on small cases / numerical simulation?
- [ ] The algebraic hypotheses (torsion, nonempty) kept explicit in the distribution version?

---

### Pattern 3: Algebraize and lift dimensions (turn counting into computable invariants)

**Obstacle type**: the exponential wall — the classical additive-combinatorics tools (Fourier, density increment) can only save polynomial factors, and exponential improvement lacks an engine (cap set: Meshulam and Bateman–Katz are both subexponential, entries 2/17); or the target invariant is a nonlinear function and incidence geometry fails (Erdős distinct distances: no improvement whatsoever in the 25 years after Spencer–Szemerédi–Trotter 1984, entry 15).

**Breakthrough move**: rewrite combinatorial existence/counting as **computable invariants** — polynomial degree–rank, tensor slice rank, algebraic curves, etc. — and use linear-algebraic inequalities (combinatorial nullstellensatz, rank counting, incidence geometry) to obtain exponential or near-optimal bounds. Entry 17's characterization: "turning combinatorial existence into low-rank polynomial/tensor statements often yields exponential improvement immediately".

**When it applies (pre-flight signals)**
- The objects live on algebraic structures such as finite-field vector spaces / lattice points / matrices.
- A "polynomial vs exponential" gulf separates the known bound from the target.
- The nonlinear invariants (distances, volumes) can be coordinatized / lifted into algebraic objects.

**Operational steps (AI can execute these directly)**
1. Find the polynomial/tensor representation: rewrite "set size/coverage" as "constraints on polynomial degree and rank";
2. Establish the key inequality "low rank ⇒ small support" (CLP's degree–rank counting + a combinatorial nullstellensatz argument);
3. Use representation-theoretic symmetrization to make the method general (Tao's slice rank reformulation, entries 2/17);
4. For nonlinear invariants: algebraize + lift dimensions first, then plug into incidence geometry / polynomial partitioning (Guth–Katz: distance pairs lifted to algebraic curves in R⁴ + polynomial partitioning + "space-time" counting);
5. For explicit rank bounds, reproduce the constants precisely with a small computation (EG's 2.756ⁿ can be optimized by a small computation, entry 17).

**Failure modes and countermeasures**
- The degree is too high and the rank bound not strong enough → change basis / symmetrize / restate via slice rank; and scan the recent "special case" papers for an off-the-shelf low-rank engine — CLP only handled Z₄ⁿ, and EG grafted it onto F₃ⁿ within weeks (entry 2's implication: "a just-published paper that seems to handle only 'special cases' may hide a general engine" — the skill should mandate a method-portability scan of recent papers).
- After algebraization the counting only gets harder → check the invariant's algebraic degree first, then decide whether to deploy polynomial partitioning.
- The bound holds only in small characteristic → follow EG and generalize the F₃ⁿ version to general F_qⁿ (the EG paper itself treats general q).

**Representative cases**
- Croot–Lev–Pach (2016, arXiv:1605.01506) → Ellenberg–Gijswijt (2016), "On large subsets of F_q^n with no three-term arithmetic progression", Annals of Mathematics 185(1):339–343 (2017), https://arxiv.org/abs/1605.09223 — cap set 2.756ⁿ (c<3), a cross-field grafting relay completed within weeks; fully formalized in Lean by Dahmen–Hölzl–Lewis in 2019 (the material cites arXiv:1907.01449; entries 2/17). 〔Numbering conflict verified, see §3 C1〕
- Guth–Katz (posted 2010 / published 2015), the Erdős distinct distances problem (1946), Annals of Mathematics 181 (2015) 155–190, https://arxiv.org/abs/1011.4105 — n/log n, one logarithmic factor from the lattice-point construction; the method was systematized into a textbook (Guth, "Polynomial Methods in Combinatorics") and reused by hundreds of subsequent papers (entry 15).

**Executable checklist**
- [ ] Polynomial/tensor representation and degree/rank constraints written out?
- [ ] Key inequality "low rank ⇒ small support" proven independently?
- [ ] Rank bound an explicit computable quantity (constants reproducible by machine)?
- [ ] Portable engines in papers from the last 3 months scanned?

---

### Pattern 4: Targeted construction in nearby symmetric structures (magic functions / sign matrices / interlacing families)

**Obstacle type**: one step short — the upper bound is near-optimal but one explicit auxiliary object is missing (Cohn–Elkies 2003's LP bound misses at E8 by 1+10⁻¹⁴, "one 'magic function' short of sealing it", entry 11; Cohn–Kumar 2004 could only prove conditionally); or after the equivalent reduction only a purely combinatorial/spectral lemma remains, and the key construction is missing (the sensitivity conjecture: arbitrary induced subgraphs have no natural sign structure and the spectral radius runs out of control, entries 12/28).

**Breakthrough move**: precise construction beats general theory. Inside the hidden symmetric structures adjacent to the problem (modular/quasimodular forms, sign matrices, interlacing families of polynomials), explicitly build the missing interpolating function/matrix/family so that the existing method seals exactly. Entry 11's characterization: "when the upper bound is 'one function short', constructing that special function targetedly works better than a general-purpose machine".

**When it applies (pre-flight signals)**
- An existing bound is near-optimal and the gap is stated as "missing one function/matrix/measure".
- A conditional proof exists: "if a certain object exists, the conclusion follows" (the Cohn–Kumar 2004 conditional version).
- The object has rich symmetry (lattices, root systems, the hypercube adjacency matrix, expected characteristic polynomials of random partitions).

**Operational steps (AI can execute these directly)**
1. Write the target inequality in the dual "each end missing one object" form (both ends of the LP);
2. List the candidate families: modular/quasimodular forms (theta series, Eisenstein series families), symmetry-preserving ±1 sign matrices, characteristic polynomial families (interlacing families);
3. Pin down the candidates by interpolation/boundary conditions and verify both ends explicitly (Viazovska: the modular-form Fourier interpolation formula keeps the function's decay within that of a Gaussian while still forming a majorant, entries 11/27);
4. If one end is violated, enlarge the family and interpolate again; finish with an off-the-shelf theorem such as Cauchy's eigenvalue interlacing (Huang: about 5 pages);
5. Once pinned down on the smallest object, graft immediately (8 dimensions → 24-dimensional Leech in only about 7 days, entries 11/27).

**Failure modes and countermeasures**
- The explicit object satisfies one end and violates the other → enlarge the family (a larger space of modular/quasimodular forms) and interpolate, rather than grinding away inside a single linear space.
- The construction depends on an unproven conjecture → fall back to a conditional statement and label it explicitly (the Cohn–Kumar 2004 lesson).
- The construction is too special to generalize → pin down one dimension/lattice first, then port it along the symmetric structure.

**Representative cases**
- Maryna Viazovska (2016); Cohn–Kumar–Miller–Radchenko–Viazovska (2016), optimality of the E8/Leech sphere packings, Annals of Mathematics 185 (2017) 991–1015 and 1017–1033, https://arxiv.org/abs/1603.04246 , https://arxiv.org/abs/1603.06518 — 2022 Fields Medal; AMS Notices called it a conceptual breakthrough (entries 11/27).
- Hao Huang (2019), the sensitivity conjecture (posed by Nisan–Szegedy 1992), Annals of Mathematics 190 (2019) 949–955, https://arxiv.org/abs/1907.00847 (entries 12/28 specifically note the correct number; do not use the misreported 1907.02295) — a ±√n sign matrix + Cauchy's interlacing inequality, about 5 pages; the community verified it within days and reinterpreted it from the Clifford algebra (arXiv 1907.12357) and exterior algebra (arXiv 1907.11175) viewpoints.
- Marcus–Spielman–Srivastava (posted 2013 / published 2015), the Kadison–Singer conjecture (1959), Annals of Mathematics 182 (2015) 327–350, DOI 10.4007/annals.2015.182.1.8, https://arxiv.org/abs/1306.3969 — interlacing families + mixed characteristic polynomials reduce existence to controllable root locations; the same technique went on to solve bipartite Ramanujan graphs and the polynomial van der Waerden constant (entry 22).

**Executable checklist**
- [ ] Target written in the dual "each end missing an object" form?
- [ ] ≥2 candidate families, boundary conditions verified one by one?
- [ ] Grafted only after pinning down on the smallest symmetric object?
- [ ] Conditional dependencies labeled explicitly?

---

### Pattern 5: Structural reorganization (counterexample structure theorem + framework upgrade + layered mass budget)

**Obstacle type**: the structure wall (two faces).
(a) The **configuration wall**: volume/counting arguments fail systematically on specific degenerate configurations (Kakeya: the "sticky" cohesion of tube families and slab-like clustering, entries 10/13/30; Falconer: multi-circle concurrence / concentric degenerate configurations, entry 16); the counterexample space has never been classified, and twenty years brought only ε-level progress;
(b) The **overlap wall**: neighborhood overlaps produced by different denominators/sets cannot be controlled by classical lemmas (Borel–Cantelli type), while the overlap estimates in turn depend on deep inputs (prime distribution / sieve theory) — 78 years without a general result (Duffin–Schaeffer 1941–2019, entries 5/29).

**Breakthrough move**: reorganize the problem's structure first, then strike.
(a) Prove a "counterexample structure theorem" (configurations must cluster in layers: tubes → slabs → slab families), upgrade the conjecture to a more general but more natural statement (volume estimates for unions of convex sets), nonlinearly embed the original problem into the new framework, and eliminate class by class via scale induction;
(b) Organize the problem into a tree / mass-decreasing structure, stratify by structural parameters (gcd, dyadic blocks), and at each layer build paths that "still retain mass after carving out the overlaps", use overlap lower bounds to guarantee the mass does not collapse, and run out full measure layer by layer.

Entry 10's characterization: "for a framework-bound problem stuck for half a century, the way out is often to upgrade the conjecture to a more general but more natural statement"; entry 5's characterization: "rewriting the problem as a tree/mass decomposition and then punching holes layer by layer is a directly reusable attack template".

**When it applies (pre-flight signals)**
- Direct estimates repeatedly fail against the same named class of counterexample configurations; stalled 20+ years with only ε-level progress.
- Failures concentrate on "overlap/intersection control"; the mass is scattered over many small pieces, each uninformative on its own but with a total budget.
- A more general but more natural wrapping statement exists to serve as the new battlefield.

**Operational steps (AI can execute these directly)**
1. Collect every counterexample configuration seen in the literature; name and classify them (sticky; slab-like clustering; multi-circle concurrence / concentric);
2. (a) Prove the structure theorem: unions of convex sets of too-small volume must cluster in layers; add mild constraints to the upgraded statement ("no convex set contains too many δ-tubes") to keep it from becoming too strong;
3. (a) Design the upgraded statement and prove the reduction: original conjecture = special case of the general statement;
4. (b) Stratify by structural parameters (gcd, dyadic blocks) and write a mass budget for each layer; construct hole-carving paths, backstopped by sieve/prime estimates for the overlap lower bounds;
5. Eliminate class by class along the scale induction; for layers that fail, switch the stratification parameter or prove a general multivariate limit theorem to handle them in one stroke (KM's "Gauss–Kruskal-style limit theorem", entry 29);
6. Publish in stages: special case first (Wang–Zahl's sticky Kakeya 2022, arXiv:2210.09581 → general framework 2025; entries 10/30).

**Failure modes and countermeasures**
- The upgraded statement is too strong and false → add mild constraints so it exactly covers the original problem (entry 10: volume estimates for tube families under the constraint "no convex set contains too many δ-tubes").
- The structure theorem only holds at small scales → stratified scale induction, upgrading the structural description scale by scale.
- Some layer's mass collapses to zero → the overlap lower bound is not strong enough; switch to a stronger number-theoretic input (sieve layers) or insert a Catlin-type hypothesis as an intermediate (KM proved the Catlin conjecture along the way, entries 5/29).
- The reduction loses nonlinear information → check that the reduction preserves dimension / measure.

**Representative cases**
- Hong Wang, Joshua Zahl (2025), "Volume estimates for unions of convex sets, and the Kakeya set conjecture in three dimensions", https://arxiv.org/abs/2502.17655 — Kakeya sets in three dimensions have full dimension (both Minkowski and Hausdorff are 3); as of the material's retrieval (2026-11) journal peer review was not seen as complete, but the community verification chain is intact: Tao's public endorsement (Mathstodon), Guth's systematic survey (arXiv:2505.07695), the Guth–Wang–Zahl streamlined reproving (arXiv:2601.14411, 2026-01), and Guth's Bourbaki lecture (Exp. 1251, 2026-03) — S3 recognized via the "authoritative expert verification chain" and honestly noted as such (entries 10/13/30).
- Guth–Iosevich–Ou–Wang (posted 2018 / published 2020), the Falconer distance problem (Wolff's 1999 threshold 4/3 pushed down to 5/4 for the first time), Inventiones 219 (2020) 779–830, https://arxiv.org/abs/1808.09346 — foundational for fractal incidence geometry; full resolution (threshold d/2 = 1) remains open; the material's own note "Wang–Zahl 2024 pushed 5/4 further down" is second-hand and unverified (entry 16).
- Koukoulopoulos–Maynard (posted 2019 / published 2020), the Duffin–Schaeffer conjecture (1941), Annals of Mathematics 192 (2020) 251–307, https://arxiv.org/abs/1907.04593 — tree/mass budget + sieve overlap lower bounds; proved the Catlin conjecture along the way and refined Khinchin's theorem (entries 5/29).

**Executable checklist**
- [ ] Counterexample configurations classified into a finite list and named?
- [ ] Structure theorem proven (or a special-case paper as groundwork)?
- [ ] Upgraded statement + reduction written out (original conjecture as its special case) and not too strong?
- [ ] Each configuration class / each mass layer has corresponding elimination/backstop tools?
- [ ] Staged publication plan scheduled (special case first)?

---

### Pattern 6: Certificate-based adjudication (when combinatorial explosion / proof size overflows, reduce to machine-checkable decisions)

**Obstacle type**: the scale wall — finite but astronomically large combinatorial decisions are infeasible for both humans and naive programs (Keller d=7: a clique decision with a search space of order 2⁴⁸⁹, entry 33; Pythagorean triples: colorings of order 2⁷⁸²⁵, entry 24); or proof size exceeds the limits of what peer review can carry (Kepler: a 250-page paper + 3GB of computational data; the 12-person review panel could only declare "99% certain", entry 23).

**Breakthrough move**: reduce to standard decision problems (SAT/clique/LP) → minimal encoding + symmetry breaking via automorphisms → divide and conquer (cube-and-conquer) → produce **certificates re-checkable by an independent third party** (DRAT/LP verification) or a complete formalization (HOL Light/Isabelle). Entry 24's characterization: "the key is not compute power but driving the verification cost down to what an independent third party can afford"; entry 23's characterization: "when proof size exceeds the limits of human review, formalization is not icing on the cake but the only credible verification channel — the proof structure should be designed 'formalization-friendly' from the moment the project is launched".

**When it applies (pre-flight signals)**
- The problem can be finitized and graph-theoretic/Boolean reductions exist (Keller graph, coloring encoding).
- Early brute-force attempts explode in memory/time (entry 20: the early 2²⁸-vertex attempt reported by Quanta).
- Proof/data size exceeds what review can carry (Kepler's "99% certain").

**Operational steps (AI can execute these directly)**
1. Write out the precise iff reduction statement ("d=7 has a counterexample iff G₇,₃/G₇,₄/G₇,₆ contains a 2⁷=128 clique", entry 6);
2. Minimal encoding: switch to an equivalent smaller object (Keller: a graph with difference labels, from 2²⁸ down to the 2¹⁵-vertex scale, entry 20);
3. Symmetry breaking: enumerate the automorphism group and decompose (Keller: about 400 subproblems, entries 20/33);
4. Divide-and-conquer solving: look-ahead heuristic splitting (cube) + massively parallel conquer (Pythagorean triples: about 1 trillion subcubes, about 2 days of wall-clock time on the Stampede supercomputer, entry 24);
5. Fix the certificate format **before solving** (DRAT) and hand it to an independent checker (drat-trim, etc.) for verification; then formalize the core lemmas (Cruz-Filipe et al. 2017 in Coq; Clune 2023's formalization of the reduction; the ITP 2026 end-to-end verification relay, entry 33);
6. When size overflows, design modularly for "formalization-friendliness" (Flyspeck: the non-numerical part restructured and formalized in HOL Light/Isabelle, the numerical inequalities verified by linear programming + branch and bound, entry 23).

**Failure modes and countermeasures**
- The encoding size still explodes → find an equivalent smaller object / reduce over symmetry equivalence classes (automorphism switching).
- The solver's output is untrustworthy → certification is the hard standard; trust comes from the independent checker, not the solver.
- The reduction itself is wrong → formalize the reduction step separately (the Clune 2023 lesson).

**Representative cases**
- Brakensiek–Heule–Mackey–Narváez (2020), the last gap of the Keller conjecture (d=7), https://arxiv.org/abs/1910.03740 — SAT + symmetry breaking + independently re-checkable certificates (about 30GB of DRAT). 〔Publication venue verified: IJCAR 2020 conference version (LNCS) + Journal of Automated Reasoning 66(3) (2022) 277–300 journal version, DOI 10.1007/s10817-022-09623-5; the material's entry 6 records "PNAS 2020", for which no source can be found; see §3 C3〕
- Heule–Kullmann–Marek (2016), the Boolean Pythagorean triples problem ({1,…,7824} is 2-colorable, {1,…,7825} is not; answers Graham's 1980s bounty problem), SAT 2016 / Nature 534, https://arxiv.org/abs/1605.00723 — cube-and-conquer, about 200TB of DRAT certificates, at the time the largest mathematical proof in history (entries 24/32).
- Hales and the 21 collaborators of the Flyspeck team (completed 2014 / published 2017), formalization of the Kepler conjecture (posed 1611), Forum of Mathematics, Pi 5 (2017) e2, DOI 10.1017/fmp.2017.1, https://arxiv.org/abs/1501.02155 — about 12 years in the making; see also Hales 2024's critical retrospective (the material cites arXiv:2402.08032) (entry 23).

**Executable checklist**
- [ ] Precise iff reduction statement written out?
- [ ] ≥2 encodings compared for size?
- [ ] Automorphisms/symmetries enumerated and used for breaking?
- [ ] Certificate format fixed before solving, with a third-party checker available?
- [ ] Reduction step formalized (or planned)?

---

### Pattern 7: Two-way translation (borrow strong tools from the neighboring discipline, with the "relax–recover" sub-pattern)

**Obstacle type**: the discipline wall — this domain's toolkit fails wholesale, but the problem's (precise) equivalent form is a standard object in a neighboring field; what is missing is only the two-way translation (Connes embedding ↔ approximate quantum correlations characterization; sunflower ↔ DNF sparsification; number-theoretic lattice-point counting ↔ ℓ² decoupling inequalities).

**Breakthrough move**: first translate the problem to where the neighboring discipline's strong tools can reach, prove the strong version, then translate back — entry 21's characterization: "the equivalence itself is a weapon". The paired sub-pattern **"relax–recover"**: take the neighboring field's ready-made relaxed concept (robust sunflower, originating from DNF sparsification), prove the robust threshold first, then perturb to recover the strict version (entries 4/18: prove the approximate structure theorem first, then perturb back to the original).

**When it applies (pre-flight signals)**
- The problem's keywords have counterparts in neighboring fields: entropy/probability (information theory), DNF/coverage (computational complexity), wave packets/surfaces (harmonic analysis), entanglement/interactive proofs (quantum computing).
- The neighboring literature already has a ready-made "relaxed version/approximate version" concept.
- Someone has already proven part of the translation (Hadwin et al.: the Connes problem is equivalent to the approximate quantum correlations characterization, entry 21).

**Operational steps (AI can execute these directly)**
1. Build a keyword correspondence table (≥3 neighboring disciplines) and search each field for existing strong theorems/relaxed concepts for this object;
2. Establish (or cite an established) precise two-way translation lemma — it must be an equivalence, not a one-way implication;
3. Prove the strong version in the neighboring field, allowing objects more general than the original statement (MIP*=RE: constant-round MIP* protocols decide every language in RE);
4. Translate back to the original domain and check constant/hypothesis fidelity;
5. The "relax–recover" branch: introduce the robust/approximate structure definition → prove the robust version (ALWZ: the robust threshold is about (log w)^w and nearly tight in the robust sense) → recover the strict version via a perturbation argument.

**Failure modes and countermeasures**
- The translation is lossy (one-way / constants explode) → insist on the precise equivalence lemma; otherwise quantify the loss explicitly.
- The neighboring tools' assumptions fail in this domain → relax the object class and restate (JNVWY handled arbitrary entanglement with recursive amplitude amplification / self-consistent constructions).
- The back-translation yields a trivial conclusion → switch to a higher-order equivalent form.
- Recovering from the relaxed version fails (the robust ⇒ strict perturbation argument does not go through) → the robust version is itself nearly tight and can be published as a partial result, honestly labeled (ALWZ's c^w conjecture remains open, entry 4: "honestly distinguish breakthrough from complete resolution").

**Representative cases**
- Ji–Natarajan–Vidick–Wright–Yuen (2020), "MIP*=RE" (refutes Connes' 1976 embedding problem, resolving the Tsirelson problem in passing), the relevant components at FOCS 2020 (best paper) + the abstract version in Communications of the ACM 64(11):131–138 (2021), https://arxiv.org/abs/2001.04383 — the full 160-page paper remains an arXiv preprint as of 2026-11, but it was systematically examined by Pisier et al., incorporated into surveys, and its main theorem was not shaken (the authors issued a small correction) — S3 recognized via the "authoritative expert verification chain" (entry 21).
- Alweiss–Lovett–Wu–Zhang (2019), decisive breakthrough on the sunflower conjecture (Erdős–Rado 1960): threshold w^w → (log w)^w (c^w still open), STOC 2020 best paper + Annals of Mathematics 194 (2021), Issue 3, 795–815 〔year verified, see §3 C2〕, https://arxiv.org/abs/1908.08483 — robust sunflowers originate from the DNF sparsification literature; Rao 2020's "Coding for sunflowers" gives a shorter proof (Discrete Analysis). Entry 4's implication: "once the first nontrivial improvement appears, the community rapidly simplifies and amplifies it — 'reproducing and simplifying the latest breakthrough' should be listed as a standard follow-up action".
- Bourgain–Demeter–Guth (2016), the main conjecture of the Vinogradov mean theorem (posed in 1935), Annals of Mathematics 184 (2016) 633–682, https://arxiv.org/abs/1512.01565 — ℓ² decoupling inequalities (the foundational tool is Bourgain–Demeter 2015, Annals 182) → number-theoretic counting; converges with Wooley's independent efficient congruencing route, the two cross-validating each other; summarized in a dedicated Bourbaki seminar session (Pierce 2017, no.1134) (entry 14).

**Executable checklist**
- [ ] Keyword correspondence table for ≥3 neighboring disciplines built?
- [ ] Translation lemma a precise equivalence (two-way)?
- [ ] Neighboring "relaxed version" concepts searched?
- [ ] Back-translation constant/hypothesis fidelity checked?

---

### Pattern 8: Intermediate statement first (open up the weak version, then upgrade and reuse)

**Obstacle type**: missing input — the main problem = "uniformity input + combinatorial output", but the input itself is an independent open problem (the logarithmically averaged Chowla/Elliott conjectures), with the equivalent form making no progress for years, leaving the main problem without a door (EDP: open for 83 years, entries 1/26/31).

**Breakthrough move**: an institutionalized intermediate-statement strategy — first prove a weak version of the input (logarithmic average / on average / conditional form), then use an upgrade mechanism (entropy decrease) to lift it to the pointwise/general version; the intermediate statement itself becomes a reusable asset. Entry 1's characterization: "the final push on old problems often comes from first opening up an independent intermediate problem and then composing and reusing it — 'proving and reusing intermediate statements along the way' should be institutionalized as strategy".

**When it applies (pre-flight signals)**
- The main problem's argument structure decomposes into "some correlation uniformity" + "a combinatorial/dynamical output".
- The input problem has a weak-version route (logarithmic average, on average, conditional form).
- Average → pointwise upgrade mechanism candidates exist (entropy decrease, energy increment).

**Operational steps (AI can execute these directly)**
1. Decompose the main problem into "input + output" segments and write out the precise requirements on the input;
2. Prove a weak version of the input problem (Tao: first proved the logarithmically averaged Chowla/Elliott conjectures as an independent intermediate problem, entry 1);
3. Design the upgrade mechanism: an entropy-decrease argument — use entropy increase to control the "borrowing" of on-average uniformity, upgrading the logarithmically averaged correlations to pointwise unbounded discrepancy (entries 1/26/31; per Wikipedia's account, a suggestion from blog visitor Uwe Stroinski triggered the key step — see Pattern 11 for the collaboration interface);
4. Archive/publish the intermediate statement separately as a reusable asset (the entropy-decrease argument was later reused by Kelley–Meka/GGMT as the entropy method, entry 9);
5. Check the upgrade mechanism's generality and feed it back into other problems.

**Failure modes and countermeasures**
- The average → pointwise upgrade fails → switch upgrade mechanisms (entropy decrease / energy increment / transference); or accept the averaged version and publish it as a partial result.
- The weak version is itself still too hard → step down again (logarithmic average → an even weaker moment condition).
- The intermediate statement is decoupled from the main problem → re-examine whether the decomposition is correct (write the input requirements precisely).

**Representative cases**
- Tao (2015), "The Erdős discrepancy problem" (posed by Erdős 1932; open for 83 years), the first paper of Discrete Analysis's inaugural 2016 issue, https://arxiv.org/abs/1509.05363 — first proved the logarithmically averaged Elliott, then upgraded via entropy decrease; the groundwork was the Polymath5 (around 2010) large-scale crowd experiment + the Konev–Lisitsa 2014 SAT proof (discrepancy ≤2: critical length 1160, i.e., no sequence of length ≥1161 exists; the output is about 13GB and requires machine verification) 〔entry 26 records "116", suspected to be a typo for 1160; see §3 C4〕.
- Kelley–Meka (2023) → GGMT (2023): the entropy method's debut (3-AP, arXiv:2302.05537) → quantified into PFR (arXiv:2311.05762) — a sample of intermediate technique reuse across problems (entry 9).

**Executable checklist**
- [ ] Main problem decomposed into "input + output" with precise input requirements?
- [ ] Weak version of the input proven (or established as an independent goal)?
- [ ] Average → pointwise upgrade mechanism selected (entropy decrease / energy increment)?
- [ ] Intermediate statement archived as a reusable asset?

---

### Pattern 9: Generate–evaluate–evolve + data feedback (when constructions are a blind spot, machine-executable fitness comes first)

**Obstacle type**: the construction blind spot — constructions lack systematic methods and exact search has hit its limits (the first improvement in decades to cap set's small-dimension records had to wait for FunSearch, entry 36); theoretical attack has no door but computational experiments have already revealed structure (EDP's SAT spectral anomaly, entries 26/31); records unbroken for a long time (Strassen's 1969 4×4 in 49 multiplications, 56 years; the 11-dimensional kissing number lower bound stuck at 592, entry 37).

**Breakthrough move**: two complementary routes.
(a) **Generate–evaluate–evolve**: write the "construction" as an executable program; LLM/heuristics propose mutations + an automatic evaluator filters by the objective function + winners flow back into the population — using programs as the carrier makes the objects of search machine-verifiable, mechanically filtering out LLM hallucinations (entry 36);
(b) **Data feedback**: distill the anomalies of large-scale computational experiments into general principles and fold them back into theoretical proofs (entry 26: "treat large-scale computational data as a first-class source of evidence and actively feed it back into theory").

**When it applies (pre-flight signals)**
- The goal is a construction/new bound/record, and there is machine-computable fitness (set size, scalar multiplication count, sphere arrangement count, bin-packing cost).
- SAT/experimental output shows regularities (critical length, spectral concentration).
- Small-size exact extremal problems (4×4 matrix multiplication, the 11-dimensional kissing number).

**Operational steps (AI can execute these directly)**
1. Write the fitness function and independent validator first (first-class citizens, before any search);
2. Seed the population with all known best constructions;
3. Evolve and search with winners flowing back; archive record improvements as recomputable programs;
4. (Theory side) distill experimental anomalies into provable lemmas (Tao: the spectral anomaly revealed by SAT → "the Fourier transform of a high-discrepancy sequence must concentrate" → folded into the general proof, entry 31);
5. Two-way division of labor for construction-type goals: computation finds candidates + humans supply the structural explanation (the hat polykite: computer enumeration locked the candidate → metatile substitution rules + geometric incommensurability proved aperiodicity, entry 34).

**Failure modes and countermeasures**
- Fitness unreliable/buggy → independently re-check the fitness + third-party recomputation (AlphaEvolve's matrix multiplication results were independently followed up by Dumas et al. with purely rational coefficients; the material cites arXiv:2506.13242, entry 37).
- The search is stuck in a local optimum → islands/restarts/temperature; introduce problem-specific symmetry.
- The anomaly is a small-size artifact → re-verify at multiple scales across multiple instances before distilling a lemma.
- LLM hallucinations sneak in → program carrier + automatic evaluator as a mechanical filter (FunSearch's design key).

**Representative cases**
- Romera-Paredes et al. (Google DeepMind, 2023), FunSearch: cap set dimension-8 record 496→512 (asymptotic capacity 2.2180→2.2202) + an online bin-packing program beating existing heuristics, Nature 625, https://www.nature.com/articles/s41586-023-06924-6 — code and data public (github.com/google-deepmind/funsearch) (entry 36).
- Novikov et al. (Google DeepMind, 2025), AlphaEvolve: an evolutionary coding agent improving 50+ open problems (about 20% beyond SOTA): 4×4 complex matrix multiplication 49→48 scalar multiplications (first break of Strassen in 56 years), the 11-dimensional kissing number 592→593, etc., https://arxiv.org/abs/2506.13131 (entry 37).
- Smith–Myers–Kaplan–Goodman-Strauss (2023), the aperiodic monotile (the "hat"; an about-60-year open question since the 1960s Wang tile theory), Combinatorial Theory, DOI 10.5070/C64163843, https://arxiv.org/abs/2303.10798 — the two-stage division of labor: computer-assisted enumeration + human structural proof (entry 34).
- Tao (2015), the data-feedback side of EDP (Polymath5/Konev–Lisitsa SAT data → the spectral concentration principle), https://arxiv.org/abs/1509.05363 (entries 26/31).

**Executable checklist**
- [ ] Fitness function and validator written and independently re-checked?
- [ ] Seed population contains all known best constructions?
- [ ] New records archived as recomputable programs?
- [ ] Experimental anomalies written into a candidate-lemma list and tested one by one?

---

### Pattern 10: Cheap-clever routes first (randomized iterative coupling; a few pages, lethal)

**Obstacle type**: difficulty misjudgment / tool worship — a heavily fortified conjecture leads the community to assume heavy machinery is needed, when in fact only an "elementary but structurally clever" coupling argument is missing (the Kahn–Kalai 2006 expectation-threshold conjecture: the expected threshold is defined by fractional covers, the true threshold by the p-biased measure, and the two frameworks lack a general coupling tool; Janson's inequality and Talagrand's threshold theory only cover special cases, entry 8).

**Breakthrough move**: randomized iterative coupling that dynamizes the static covering argument — coupling random sampling under the p-biased measure with the step-by-step decay of the covering weights (a "random sampling + weight decay" iteration), directly comparing p_c with the expected threshold, completed in a few pages (entry 8).

**When it applies (pre-flight signals)**
- The sticking point is stated as "missing a general comparison tool between two definitions/frameworks".
- The existing strong tools all cover only special cases (hinting that what is missing is not a stronger machine but a small bridge).
- The problem is small enough in scale to allow hand-tracing one complete coupling process.

**Operational steps (AI can execute these directly)**
1. Write out the two frameworks' defining objects side by side (fractional cover weights ↔ p-biased measure);
2. Add randomization to the static object (sample by weight) and write out the weight-decay equation for each step;
3. Construct the iteration so that "sampling hits" and "weight decay" check each other, iterating until the two become comparable;
4. Finish with elementary inequalities throughout, pressing the constant down to the target (p_c = O(q·log ℓ));
5. Before deploying heavy machinery, this route enjoys a fixed high-priority budget (§0.2).

**Failure modes and countermeasures**
- Error accumulates and diverges across the coupling steps → change the decay schedule (geometric decay) or add a re-randomization step.
- Elementary inequalities are not strong enough → only then upgrade to entropy-level inequalities (switch to Pattern 2).
- The iteration does not converge → check whether the direction should be reversed to "sampling drives coverage" instead of "coverage drives sampling".

**Representative cases**
- Jinyoung Park, Huy Tuan Pham (2022), "A Proof of the Kahn–Kalai Conjecture" (the 2006 expectation-threshold conjecture), preprint March 2022 / FOCS 2022 / Journal of the AMS (the material's entry 8 specifically corrects this: the task prompt wrote 2023, but it is in fact a 2022 preprint), https://arxiv.org/abs/2203.17207 — a few pages of elementary randomized argument; now called the Park–Pham theorem, it has become a general-purpose lemma in threshold theory (later work such as arXiv:2302.03327 uses it directly as a tool).
- (Corroborating the cheap-clever route) Hao Huang 2019 (about 5 pages, Pattern 4); Piccirillo (under a week per media reports, Pattern 1).

**Executable checklist**
- [ ] Side-by-side table of the two frameworks' defining objects written?
- [ ] Static object randomized and the per-step weight-decay equation written?
- [ ] This route consumed its fixed budget before heavy machinery was deployed?
- [ ] Finishing with elementary inequalities alone reaches the constant target?

---

### Pattern 11: Blueprint + synchronized formalization (verification grows in lockstep with the proof)

**Obstacle type**: the trust wall — proof size / frontier depth exceeds what human review and collaboration can carry (LTE: the definition chain of the analytic condensation objects and the liquid module tensor product is extremely deep, and mathlib had never carried a proof of this kind, entry 25; PFR: the substantive issues the journal referees found were exactly the parts the formalization had already handled — entry 35's original words: "the formalization in turn protected the proof").

**Breakthrough move**: the way the paper is written is itself the collaboration interface — the proof ships with a blueprint and a machine-checkable dependency graph; fine-grained lemmas (five-line granularity) are crowdsourced for claiming; the Lean formalization grows in lockstep with the proof as the "proofreading layer"; missing infrastructure is deposited back into the public library; for large problem spaces, "machines sweep the broad area + humans attack the remainder + Lean converges" (entry 38: "scale itself is something that can be engineered away").

**When it applies (pre-flight signals)**
- The proof is highly modular and can be cut into line-level lemmas.
- The result is major and needs rapid community vetting (PFR: paper released 2023-11-13 → Lean main goal complete 2023-12-05, about 3 weeks).
- Deep definition chains, many dependencies; or a problem space too large for one person to cover (ETP: about 4700×4700 law pairs, 22,028,942 implication edges).

**Operational steps (AI can execute these directly)**
1. Write the blueprint: main theorem → dependency graph → five-line-granularity lemma list (entry 35: "cut the proof into five-line lemma granularity for crowdsourced claiming");
2. Crowdsourced claiming: each lemma independently verifiable (PFR: initiated by Tao, 20+ contributors, no sorry; some steps leaned on Lean Copilot and other automation);
3. First-line authors answer questions in real time (LTE: Scholze answered throughout, plugging definitional ambiguities);
4. Assess mathlib/foundation-library coverage; list missing structures as prerequisite tasks and deposit them back into mathlib (LTE's "Beyond LTE", recorded on the Xena blog);
5. After everything is verified, make the repository and completion time public (teorth.github.io/pfr);
6. Large problem space: an implication-database website + SAT/automated theorem provers batch-scanning implications and counterexamples + humans filling in the hard spots + all conclusions converging in Lean (the ETP workflow, entry 38);
7. Two-way sync between formalization and main text: fix the main text immediately upon finding errors (PFR: the formalization caught the missing 2-torsion hypothesis → the main text added the nonemptiness hypothesis).

**Failure modes and countermeasures**
- Missing infrastructure derails the timeline → assess coverage first and front-load the missing items (LTE: 60+ contributors still took about 14 months: the "hard part" verified 2021-05, completed 2022-07-14).
- Errors found by the formalization not synced to the main text → a two-way sync mechanism (the PFR case; entry 9 citing Tao's blog of 2023-11-18).
- The lemma splitting is too coarse to crowdsource → refine to five-line granularity.
- "Partial formalization" misreported as complete → label the coverage and sorry counts explicitly (the LeBrun–Salamon entry lesson).

**Representative cases**
- Gowers–Green–Manners–Tao (2023), PFR + the Lean community formalization (wrapped up 2023-12), Annals of Mathematics 201(2) (2025), https://arxiv.org/abs/2311.05762 , https://github.com/teorth/pfr — the first top-journal-level case of "proof and formalization released almost simultaneously" (entries 9/19/35).
- Clausen–Scholze (2020), the liquid tensor theorem + the Lean community led by Johan Commelin with Adam Topaz et al. participating (2021–2022), the Liquid Tensor Experiment, https://github.com/leanprover-community/lean-liquid — machine-verified Theorem 9.4 of Scholze's "Analytic.pdf" challenge; the completion process was independently recorded by the Lean community blog, the Xena Project blog, and Quanta (entry 25).
- Bolan et al., 34 authors (including Terence Tao, 2025), the Equational Theories Project (launched 2024-09, about 14 months), https://arxiv.org/abs/2512.07087 — fully determined all 22,028,942 edges of the implication graph of the 4694 simplest magma equational laws; the paper states that all proofs were verified in Lean (teorth.github.io/equational_theories) (entry 38).
- (Precursor) Hales–Flyspeck (2017), https://arxiv.org/abs/1501.02155 (crosses with Pattern 6: designed formalization-friendly from project launch).

**Executable checklist**
- [ ] Proof cut into independently verifiable fine-grained lemmas (dependency graph visualized)?
- [ ] mathlib/foundation-library coverage assessed and missing items listed as prerequisites?
- [ ] Every lemma has an owner and a machine-verification status?
- [ ] A two-way formalization ↔ main-text sync mechanism established?

---

### Pattern 12: Human–AI division of labor + four-tier status labels (every result in the AI era passes four gates)

**Obstacle type**: ecosystem pollution — in the era of AI mass-produced mathematics, unchecked claims and verified results are mixed together (material entry 39: the OpenAI 2026-10 batch of 722 manuscripts / 372 result families, most labeled unchecked, formalization rate <3%, 3 papers retracted the next day for sign errors); "machine verification passing" and "human understanding / community acceptance" are conflated (entry 40: Alpöge RH — Lean passes, but Granville, Radziwill, et al. criticize that no one yet understands the proof).

**Breakthrough move**: humans steer + AI generalizes + formalization backstops (entry 40: "the realistic path for AI attacking the hardest spots"); maintain the four-tier status labels (§0.1's S1–S4) for every result; unchecked must not be counted as solved; once S2 is reached, the readability reconstruction step is mandatory.

**When it applies (pre-flight signals)**
- Before any AI-involved result enters the achievements list.
- The hardest spots are attacked via human–AI collaboration (entry 40: Alpöge steers, Claude iterates on simplified models and generalizes the insights into a complete argument; WSJ reported that Claude did not work autonomously but was guided by Alpöge, and Tao publicly called it "an internal AI model").
- A single batch produces large volume with truth and falsity mixed; or AI involvement is only second-hand reported (entry 39: the LeBrun–Salamon result's link to the OpenAI result family and the authors' side publicly mentioning AI assistance, but the paper's abstract itself does not declare it — must be distinguished).

**Operational steps (AI can execute these directly)**
1. Division of labor: humans set the direction and the acceptance criteria; AI iterates on simplified models and generalizes into a complete argument (entry 40: the 2026-08 same-model experiments only improved the lower bound on the proportion of zeros on the critical line, and the complete proof only took shape in November — a gradual path, not an overnight breakthrough);
2. Formalization backstop: core theorems handed to Lean/SAT machine verification + third-party expert spot checks (entry 40: Andrew Sutherland et al. verified the five core theorems; Lean FRO and the Mathlib Initiative expressed confidence on 2026-11-21; the 11-26 streamlined 300,000-line version passed verification — **this sentence is a solo record of the case collection, with no independent corroboration found in the 2026-11-29 verification**; the official verification record's account is all 175,187 modules of the full library compiling with zero errors + kernel replay passing for every module, see §3 C10);
3. Attach the S1–S4 status labels and record the formalization coverage and sorry counts explicitly;
4. unchecked claims are S1 across the board — usable only as "leads", never as "grounds", and never counted as "solved";
5. After S2, launch the readability reconstruction (write out the human-readable full proof); otherwise S3 cannot start;
6. Declare AI involvement truthfully: label first-hand self-descriptions separately from second-hand reports.

**Failure modes and countermeasures**
- Treating S2 as S3 (machine verification passing ≠ community acceptance) → hard label separation (entry 40 is explicitly marked in the material as "should not be counted as fully resolved" and "the only entry on this list that has not completed peer acceptance").
- Formalization coverage exaggerated → state the coverage scope explicitly (entry 39: only "attached online partial Lean verification").
- Batches of unchecked claims polluting the citation chain → check the status labels before citing; unchecked serves only as leads.
- Sign errors causing retractions (the lesson of the 3 papers in that batch) → AI output passes machine type-checking/formalization before going out.
- A decisive breakthrough passing itself off as complete resolution → distinguish honestly (entry 39: LBS is a decisive breakthrough; the full conjecture has not been confirmed solved via peer review).

**Representative cases**
- Levent Alpöge (Anthropic) in collaboration with Claude (announced 2026-11-20): claimed a proof of the Riemann hypothesis and GRH + about 17 million lines of Lean formalization, https://en.wikipedia.org/wiki/Alp%C3%B6ge%27s_proof_of_the_Riemann_hypothesis — status: S2 passed (per the official repository / verification record's compilation status; 2026-11-29 verification note: independently corroborated by first-hand sources — the leanprover-community official blog of 2026-11-21 "compiles correctly / checked by Lean's official kernel", and the math.mit.edu/~drew/grh verification record as of 2026-11-27 with all 175,187 modules compiling with zero errors + kernel replay per module + the five main theorems using only the three standard axioms propext/Classical.choice/Quot.sound, details in §3 C10; the verification only guarantees that the formal statements hold relative to the three axioms and the kernel/Mathlib definitions, and does not constitute mathematical meaning or peer acceptance), S3 in progress (the human-readable full proof is unpublished; the mathematical community's final acceptance is still underway) (entry 40).
- Daura Serrano–Gohr–Lawn–Schedler (2026), quaternionic dimension ≤14 (real dimension ≤56) for the LeBrun–Salamon rigidity conjecture: a double-pincer strategy (the isometry group of a minimal counterexample has rank at most 1 + constructing a family of characteristic numbers whose sum over n≤14 is positive, contradicting the rank-1 case) + attached online partial Lean verification, https://arxiv.org/abs/2610.06336 — a decisive breakthrough; the full conjecture has not been confirmed solved via peer review (entry 39).
- (Positive contrast) PFR/LTE (Pattern 11): formalization + peer review both achieved.

**Executable checklist**
- [ ] Every AI-related result labeled S1–S4?
- [ ] unchecked claims not counted as "solved"?
- [ ] Readability reconstruction launched for S2 results?
- [ ] AI involvement (first-hand self-description vs second-hand reporting) labeled separately?
- [ ] Formalization coverage and sorry counts recorded explicitly?

---

## 3. Material Conflicts and Status Notes (the honest list)

| # | Conflict/status point | The material's record | This document's handling | This verification |
|---|---|---|---|---|
| C1 | cap set (EG) arXiv number | Entry 2 records arXiv:1605.09223; entry 17 records arXiv:1605.01417 | **Adopt 1605.09223** | ✅ Verified: fetching https://arxiv.org/abs/1605.09223 returns the title "On large subsets of F_q^n with no three-term arithmetic progression" (Jordan S. Ellenberg, Dion Gijswijt); fetching arXiv:1605.01417 returns the unrelated paper "Spin-SILC: CMB polarisation component separation…" (Rogers et al., MNRAS 2016) — entry 17's number is wrong |
| C2 | sunflower (ALWZ) Annals year | Entry 4 records Annals 194(3):795–815 (2023); entry 18 records Annals 194 (2021) 795–815 | **Adopt 194 (2021), Issue 3, 795–815** | ✅ Verified: the Annals website's contents page annals.math.princeton.edu/2021/194-3/p05 carries the paper (confirmed by search); the arXiv:1908.08483 page carries no journal-reference entry, only the note "Took into account comments from the Annals of Mathematics" |
| C3 | Keller paper's publication venue | Entry 6 records "published in PNAS 2020, with an IJCAI-21 best-paper version"; entries 20/33 record IJCAR 2020 and the journal version JAR 66 (2022) | **Adopt IJCAR 2020 (conference) + J. Automated Reasoning 66(3) (2022) 277–300** | ✅ Verified: the arXiv:1910.03740 page's comments note "IJCAR 2020"; search confirmed the journal version JAR 66(3) (2022) 277–300, DOI 10.1007/s10817-022-09623-5; no PNAS source found — entry 6's PNAS record does not stand |
| C4 | EDP's SAT critical length | Entries 1/31 record 1160/1161; entry 26 records "critical length 116" | Standardize on 1160 (i.e., no sequence of length ≥1161 exists) | Unverified; "116" contradicts the two majority records, treated as a suspected typo for 1160 |
| C5 | EDP's Polymath5 year | Entry 1 records 2010; entry 26 records 2010–2012; entry 31 records 2009–2010 | Write "around 2010" | Unverified; the year is not critical, kept vague |
| C6 | Wang–Zahl Kakeya journal status | No journal acceptance seen as of 2026-11; the community verification chain is complete (Tao's endorsement, Guth's survey arXiv:2505.07695, the streamlined reproof arXiv:2601.14411, Bourbaki Exp.1251) | S3 recognized via the "authoritative expert verification chain", with peer review honestly noted as in transit | Status carried by the material; not separately verified |
| C7 | MIP*=RE journal status | FOCS components + the CACM 2021 abstract version; the full 160 pages remain an arXiv preprint | S3 recognized via the "authoritative expert verification chain" and honestly noted | Status carried by the material; not separately verified |
| C8 | Gilmer journal status | The original arXiv paper carries no journal marker and underwent days of high-intensity community vetting; the later refinement papers are peer-reviewed (e.g., Alweiss–Huang–Sellke in EJC 2024) | Labeled honestly as a mixed S2/S3 status | Status carried by the material; not separately verified |
| C9 | Falconer follow-up | Entry 16's own note "Wang–Zahl 2024 pushed 5/4 further down" is second-hand information with the original number unverified | Not cited as a conclusion; noted only | Status carried by the material |
| C10 | Alpöge RH / LeBrun–Salamon | Machine verification passed but community acceptance in progress / decisive breakthrough, not fully resolved | Managed under the §0.1 status labels (Pattern 12); neither counted as fully resolved | Alpöge part ✅ verified on the live web by this suite on 2026-11-29: S2 (machine verification) independently corroborated by first-hand sources — ① the leanprover-community official blog (2026-11-21): "Alpöge's library compiles correctly"; the exported proofs were checked by Lean's official kernel and multiple independent checkers; the library is about 17 million lines; ② the MIT verification page math.mit.edu/~drew/grh (Sutherland, verification through 2026-11-27): all 175,187 modules compile with zero errors, the five main theorems' `#print axioms` show only propext / Classical.choice / Quot.sound, and every module passed kernel replay and was accepted by independent checkers such as nanoda / con-leche / con-ron / lean4lean / paranoid; the qualifications kept verbatim: the verification only shows that the formal statements hold relative to the three axioms and the kernel/Mathlib definitions used (the page's own words), GRH's scope excludes Dedekind / Hecke / general automorphic L-functions, and S3 peer acceptance and S4 human understanding remain incomplete — not counted as solved; the case collection's sentence "the 11-26 streamlined 300,000-line version passed verification" is a solo record, with no independent corroboration found this time. LeBrun–Salamon part: status carried by the material; not separately verified |

---

## 4. 26 Cases → Pattern Coverage Reconciliation

| # | Case (after dedup) | Primary pattern | Secondary patterns | Verification status (§0.1) |
|---|---|---|---|---|
| 1 | Tao 2015, the Erdős discrepancy problem | 8 | 2, 9 | S3 (Discrete Analysis 2016) |
| 2 | CLP→EG→Tao 2016, cap set | 3 | 7 | S3 (Annals 2017; Lean formalization 2019) |
| 3 | Piccirillo 2018/2020, the Conway knot is not slice | 1 | — | S3 (Annals 2020) |
| 4 | ALWZ 2019, sunflower | 7 | — | S3 (STOC 2020 + Annals 194(2021)) |
| 5 | Koukoulopoulos–Maynard 2019, Duffin–Schaeffer | 5 | — | S3 (Annals 2020) |
| 6 | Brakensiek et al. 2020, Keller d=7 | 6 | 11 | S3 (certificates + IJCAR/JAR review, see C3) |
| 7 | Gilmer 2022, the union-closed constant lower bound | 2 | 7 | S2/S3 (arXiv carries no journal marker, high-intensity community vetting; later refinements published, see C8) |
| 8 | Park–Pham 2022, Kahn–Kalai | 10 | — | S3 (FOCS 2022 + JAMS) |
| 9 | Kelley–Meka 2023 → GGMT 2023, PFR | 2 | 8, 11 | S3 (Annals 2025 + complete Lean formalization) |
| 10 | Wang–Zahl 2025, three-dimensional Kakeya | 5 | — | S3-verification chain (peer review in transit, see C6) |
| 11 | Viazovska/CKMRV 2016, E8/Leech sphere packing | 4 | — | S3 (Annals 2017; Fields 2022) |
| 12 | Huang 2019, the sensitivity conjecture | 4 | 10 | S3 (Annals 2019) |
| 13 | BDG 2016, the Vinogradov mean theorem | 7 | — | S3 (Annals 2016; Bourbaki no.1134) |
| 14 | Guth–Katz 2015, Erdős distinct distances | 3 | — | S3 (Annals 2015) |
| 15 | GIOU 2020, the Falconer distance problem | 5 | — | S3 (Inventiones 2020) |
| 16 | JNVWY 2020, MIP*=RE | 7 | 1 | S3-verification chain (full paper as preprint, see C7) |
| 17 | MSS 2015, Kadison–Singer | 4 | — | S3 (Annals 2015) |
| 18 | Hales–Flyspeck 2017, Kepler formalization | 6 | 11 | S3 (Forum of Math, Pi 2017; machine-verified) |
| 19 | Heule et al. 2016, the Boolean Pythagorean triples | 6 | — | S3 (SAT 2016/Nature; later Coq verification) |
| 20 | Clausen–Scholze + LTE 2022, liquid tensor | 11 | — | S2+S3 (line-by-line Lean kernel verification + community records) |
| 21 | Smith et al. 2023, the aperiodic monotile | 9 | 6 | S3 (Combinatorial Theory) |
| 22 | FunSearch 2023 (DeepMind) | 9 | 12 | S3 (Nature; programs recomputable) |
| 23 | AlphaEvolve 2025 (DeepMind) | 9 | 12 | S2+S3 (constructions verified by direct computation + independent third-party follow-up) |
| 24 | Equational Theories Project 2025 | 11 | 6 | S2+S3 (the paper states all proofs are Lean-verified) |
| 25 | Daura Serrano et al. 2026, LeBrun–Salamon ≤56 | 12 | 5 | S1/S2 in progress (decisive breakthrough, not counted as solved) |
| 26 | Alpöge + Claude 2026, the RH/GRH claim | 12 | 11 | S2 (corroborated by the official verification record of 2026-11-29, see §3 C10; S3 acceptance in progress, not counted as solved) |

---

## 5. One-Paragraph Summary

This pattern library distills 12 breakthrough patterns from the 2015–2026 breakthrough case collection provided with the task (40 entries; 26 distinct cases after deduplication), organized as "obstacle type → breakthrough move → pre-flight signals → AI-executable steps → failure modes and countermeasures → representative cases → executable checklist". Central conclusion: the engine behind the last decade's conquests of century-scale problems is not a single heavier machine but **seven types of problem reorganization** (criteria failing collectively → change representation / change battlefield; iterative divergence → change the measure and entropize; the exponential wall → algebraize and lift dimensions; one step short → targeted construction in nearby symmetric structures; the configuration/overlap wall → counterexample structure theorem + framework upgrade + layered mass budget; the scale wall → certificate-based adjudication; the discipline wall → two-way translation to borrow tools) and **five types of engineered organization** (missing input → intermediate statements first, then reused; the construction blind spot → generate-evaluate-evolve search + data feedback; difficulty misjudgment → cheap-clever routes first; the trust wall → blueprint-based synchronized formalization; ecosystem pollution → human–AI division of labor + four-tier status labels). Supplied with the stuck-signal quick-reference table (diagnose the obstacle, pick the pattern), the four-tier verification status labels (S1 claim / S2 machine verification / S3 peer acceptance / S4 human understanding; unchecked AI claims must not be counted as solved), the honest list of material conflicts (10 items, of which 3 literature conflicts were corrected through this session's arXiv fetches and searches: cap set is arXiv:1605.09223, sunflower is Annals 194 (2021), and Keller's venue is IJCAR 2020 + JAR 2022 rather than PNAS), and the 26-case coverage reconciliation table (every case maps to at least one primary pattern).
