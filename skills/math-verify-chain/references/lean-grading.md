# lean-grading — Lean check grading, four tiers (full operational text)

Load when: before any verification action (SKILL.md step 4); and when the proof-advancement command recipes and set_option combinations (step 3) are needed.

> This document shares a source with `notes/design-blueprint.md` §5 (authoritative conclusions verified by the user); the verdict semantics must not be abridged, abbreviated, or rewritten.
> **Cross-skill hard rule**: whenever any other skill cites Lean-verified results, it **must not stop at the first tier** — the minimum citation standard is the L2 axiom audit; results below `machine_checked` must not be cited as facts unless cited with explicit status (e.g. "proved (L2 audited; L3 pending)").

## L1 · Compilation passes (elaboration tier)

- **Command**: `lake build` succeeds / the editor's blue check.
- **Meaning**: elaboration only; **a hidden sorry in dependencies still shows the blue check**.
- **Result label**: cannot serve as a "proved" basis; it only says the file passed syntax/type checking.
- **Next**: must continue to L2.

## L2 · Axiom audit (#print axioms)

- **Command**: `#print axioms <theorem_name>` (batch assertions are possible via the repl JSON protocol: the command output appears as info messages in messages[].data, and the script asserts that it contains no banned axioms).
- **Whitelist**: only `propext`, `Classical.choice`, `Quot.sound`.
- **Red-flag verdicts**:
  - `sorryAx` appears = there is an unfinished proof;
  - `Lean.trustCompiler` or `*_native.decide.ax_*` appears = native compiler evaluation was used (the kernel did not verify);
  - other custom axioms = the result holds only relative to that axiom.
- **Next**: passing within the whitelist → continue to L3.

## L3 · Kernel replay (lean4checker / leanchecker)

- **Workflow**: first `lake build` the project, then run `leanchecker --fresh` on the module containing the target theorem (or `lake env leanchecker --fresh <module>`); **no error output = pass**. `--fresh` replays all imported + locally defined constants into a brand-new environment, preventing environment pollution; without --fresh you may check only some modules and trust trusted libraries for speed (fine for daily iteration, **acceptance-grade must use --fresh**).
- **Targets two classes of out-of-kernel cheating**:
  - (a) metaprograms/tactics using low-level features to add unchecked theorems (environment hacking) — rejected by the kernel on replay;
  - (b) declarations that bypass the kernel via `debug.skipKernelTC` etc. — rejected by the kernel on replay.
- **CI integration**: the lean-action GitHub Action enables it with one line, `lean4checker: true`; or a Mathlib-style parallel script — clone the repo → lake build → grep the main file's import lines → parallel per-module `lake env lean4checker` checks.
- **Known blind spot**: proofs relying on native evaluation (`decide +native` etc.) cannot be verified by external checkers (external checkers have no Lean compiler) — the acceptance workflow should avoid or **mark separately** such proofs.
- **Environment pitfall**: do not rely on cached .olean files — oleans compiled against different bignum libraries are rejected by the checker.
- **Note**: the --fresh full replay is single-threaded and markedly slower; the speed-vs-rigor trade-off is the user's call, but the acceptance verdict (machine_checked) must use --fresh.
- **Next**: high-risk/high-value results → L4.

## L4 · Independent checker

- **Meaning**: export the proof and re-check it with a checker **implemented outside Lean**, guarding against bugs in the Lean kernel itself; **the highest tier**.
- **Command recipe** (the openai/math Comparator recipe): `lake update && lake exe cache get && lake env comparator <Challenge>.json`.
- **Declare trust boundaries explicitly**: lean4checker does not validate the .olean format itself (maliciously crafted files can slip past); its trust premise is that dependency-library authors are not "very cunningly malicious"; in high-risk scenarios escalate to `lake comparator --paranoid` (multiple independent kernels + sandboxing) rather than relying on lean4checker alone.
- **Result label**: reaching L4 is marked `externally_verified`.

## Acceptance mapping (fixed, must not be relaxed)

| Tier combination | Final label |
|---|---|
| L1 only | `unverified` (must not claim proved) |
| L1 + L2 whitelist | Still below acceptance; continue to L3 |
| L1–L3 all pass + rg bypass scan zero hits (or documented exemptions) | `machine_checked` |
| L4 independent checker passes | `externally_verified` |
| verified_by_computation only (exact-checker numerical/certificate) | `verified_by_computation` (parallel to the Lean line, not interchangeable; see the certificate-channel acceptance details in the next section) |

### Certificate-channel acceptance details (extension of the verified_by_computation row — Pattern 10, channel a)

> ⚠️ Pattern-number note (added in the v2.3 revision): this section's "Pattern 10 channel a" is the **v2.1-era numbering** (old 10 "machine-verifiable exits" channel a "certificate-based exhaustive search", corresponding in the current library to Pattern 6 "certificate-based adjudication"); locate it **by pattern name** in the current library (notes/breakthrough-patterns.md, 564-line version) — do not search by number; for old→new mapping examples see README §3.3 numbering notes.

> Source: `notes/breakthrough-patterns.md` Pattern 10 channel a (certificate-based exhaustive search). Cases: the Keller conjecture (Brakensiek–Heule–Mackey–Narváez 2020, an about-30GB DRAT certificate); the Boolean Pythagorean triples problem (Heule–Kullmann–Marek 2016, an about-200TB DRAT certificate); Cruz-Filipe et al.'s Coq verification of the 200TB DRAT (the case collection records 2017 and 2019 in two places; both years are kept as recorded). The `verified_by_computation` label semantics of this table are unchanged (parallel to the Lean line, not interchangeable).

- **Hard third-party re-checkability gate**: certificates must be re-checkable by third-party tools **independent of the authors' programs** — DRAT certificates go to an independent checker; the authors' own verification scripts do not constitute third-party re-checking and cannot ground a grading.
- **Assess certificate size and third-party re-checking cost at kickoff**: the lessons of Keller (~30GB) and Boolean Pythagorean triples (~200TB) — **the key is not compute but driving the verification cost down to what an independent third party can bear**. At kickoff, write down the expected certificate size, the independent checker to be used, and an estimated re-checking time; when the estimate exceeds what a third party can bear, first escalate symmetry breaking / subproblem splitting to compress the certificate (the Keller play: split a 2^489-scale search space into about 400 subproblems), or enable the formalization fallback in the next bullet.
- **Formalization fallback for core lemmas**: when the certificate is too large for anyone to re-check, send the core lemmas through formalization separately (precedent: Cruz-Filipe et al.'s Coq verification of the 200TB DRAT) — the certificate channel and the Lean line produce evidence in parallel, neither replacing the other (consistent with this table's label semantics).
- **Mark native-evaluation proofs separately**: for proofs relying on native evaluation (`decide +native` etc.), keep the L3 "known blind spot" restriction (text preserved verbatim) — external checkers have no Lean compiler and cannot verify such proofs; the acceptance flow avoids or **marks them separately**, and they must not be mixed into the certificate channel or into Lean tier-label declarations.

## Audit.lean persistent axiom audit · L1.5 downstream replay · lean-action CI integration (v2.2 increment — §10.2 #9)

> Sources: the Lean official reference Axioms page (lean-lang.org/doc/reference/latest/Axioms: #print axioms semantics, the sorryAx / native_decide dedicated axioms); the MathlibTest standalone lean_lib layout (mathlib4 lakefile.lean: testDriver/lintDriver + standalone leanOptions "simulating the downstream default environment"); the lean-loeb Audit.lean sample (github.com/namin/lean-loeb, pinning down the axiom footprint of each headline theorem one by one); the Lake reference (Lake automatically analyzes module imports to build the recursive dependency graph); the import-graph README (#min_imports/#norm_imports, lake exe graph --from/--to); the MathlibPR benchmark paper arXiv:2605.07147 (one-hop import sets as the evaluation context); the lean-action README (leanprover/lean-action; the old leanprover-community path 404s). **File-level writing details are in math-idea-forge references/lean-file-conventions.md §8/§10/§11 (that file governs how to write files; this section only fixes acceptance semantics); the L2 whitelist and red-flag verdicts and the L1–L4 acceptance mapping table are unchanged and must not be relaxed.**

### Audit.lean: upgrading L2 from a one-shot REPL check to a persistent build gate

- Output-producing `#` commands like `#print axioms` **do not go into library files** — put them in a standalone audit file `Audit.lean` (the MathlibTest pattern: a standalone lean_lib + a standalone leanOptions build).
- One `#guard_msgs` line per main theorem pins the axiom footprint into the build:

  ```lean
  /-- info: 'foo' depends on axioms: [propext, Classical.choice, Quot.sound] -/
  #guard_msgs in #print axioms foo
  ```

  Any new axiom slipping in (`sorryAx` / `Lean.trustCompiler` / `*_native.decide.ax_*` / custom axioms) → #guard_msgs errors → the build goes red — **axiom drift turns the build red directly**, with no reliance on someone remembering to run the repl (the repl batch-assertion recipe is in the L2 section below and in the repl JSON protocol section, text preserved; use both together).
- Audit.lean is the **persistent form** of L2; the acceptance-mapping labels are unchanged; the machine_checked verdict still requires the whitelist semantics of this file's L2 section.

### L1.5 downstream replay (an engineering check item; adds no D2 label and does not change the acceptance mapping)

- **Trigger**: run after modifying a shared-lemma file that is imported downstream, before the machine_checked verdict.
- **Steps**: `grep -rl "^import <modified module>" <project>/` lists the direct downstream → replay candidate files one by one with `lake env lean <file>`; full replay `git ls-files -z '*.lean' | xargs -0 -n1 lake env lean` (or a root file listing all imports as `public import` + `-- shake: keep-all`, making `lake build` equivalent to a whole-repo replay); for the exact transitive closure use import-graph's `lake exe graph --from/--to` or Lean's `#import_diff`.
- **Trace**: write the number of files replayed and the failure count driven to zero into VERIFICATION_REPORT.md (D9); L1.5 is only an engineering check item between L1–L3, **adding and replacing no acceptance label**.

### lean-action CI integration (gating L2/L3)

- `.github/workflows/ci.yml`: after checkout, `- uses: leanprover/lean-action@v1` (**the repo has migrated to leanprover/lean-action; the old leanprover-community path 404s**); `auto-config` is auto-detected from the Lake workspace; `lean4checker: true` enables L3 (see the L3 CI integration line above, text unchanged).
- Caching: actions/cache caches `.lake` by default; Mathlib downstream automatically runs `lake exe cache get` (the `use-mathlib-cache` switch; endpoint `MATHLIB_CACHE_GET_URL` → cache.mathlib.org/mathlib4) — **this is a different thing from the GitHub cache**; set `LEAN_NUM_THREADS` on the leanchecker step.
- After lean-action, append two steps: ① the Audit.lean build (the L2 gate) ② the rg bypass scan (the cheat-hygiene.md pattern) — putting all three requirements of machine_checked (L2/L3/rg) into CI.

## Proof-advancement command recipes (SKILL.md step 3)

### Read-before-write loop (lean-lsp-mcp, started with `uvx lean-lsp-mcp`)

- Start each step with `lean_goal` (omit column to get a before/after comparison) — **three-state status semantics**: `goals` (returns the current goals; keep advancing) / `complete` (the proof is done) / `no_goal_at_position` (no goal at this position = check for redundant tactics or a wrong position).
- `lean_diagnostic_messages` reading: category=`'linter'` is style noise that does not block compilation; a category containing `'sorry'` marks an unproved declaration; "no goals to be solved" = delete the redundant tactic. For large files pass `timeout_s`, and poll on `partial:true` instead of erroring.

### repl JSON protocol (leanprover-community/repl)

- Hooking into a Mathlib project: `lake env ../repl/.lake/build/bin/repl < commands.in`.
- **sorry-driven advancement**: first send `{"cmd": "theorem t : P := by sorry"}` → take the state number from the response's `sorries[].proofState` → advance one step at a time with `{"tactic": "...", "proofState": N}`; empty goals = proved.
- **env-number backtracking**: reopen branches from any historical env state — explore in parallel from the same premise and retry non-linearly (links with ToT/GoT backtracking; see math-idea-forge references/tot-got-search.md).
- **L2 batch axiom assertions**: the `#print axioms <name>` output appears as info messages in `messages[].data` — the repl has no official gating sample, so the script asserts on its own that no banned axioms appear.
- Known pitfall: tactic mode self-labels as experimental; in term mode, sorry produces no proof state — the "proof backfill" stage of a fully automated proof pipeline may break; keep a human fallback.

### set_option combinations for large proofs (alphaproof-nexus-results)

```lean
set_option maxHeartbeats 200000 in     -- or 0 to disable the cap (use with care, only locally in large proofs)
set_option maxRecDepth 4000 in
set_option synthInstance.maxSize 128 in
set_option relaxedAutoImplicit false in
set_option autoImplicit false in       -- turn off autoImplicit so stray variables cannot change the statement
```

### Environment hygiene

> Command-level authority note (added in the v2.3 revision): the two bullets in this section are an abridged copy of math-idea-forge `references/lean-tool-quickref.md` §2 — the sole canonical file is lean-tool-quickref.md §2 (with the full prerequisites such as a local Loogle of about 13 GiB, Unix only, etc.); changes in both places must be made in sync.

- **Run a manual `lake build` before** starting lean-lsp-mcp, to prevent client timeouts.
- External search (leansearch/loogle/leanfinder/hammer) is rate-limited to 3 requests/30 seconds; prefer local (LEAN_LOOGLE_LOCAL can localize it).

## Batch scripted checks quick reference (checker-quickref, v2.3 increment)

> Sources: the v2.3 tool-operations survey (2026-11-29) — the leanprover-community/repl README + a locally tested Lean 4.36.0 transcript (allTactics/usedConstants/proofStatus), the lean4checker README (leanchecker merged into the toolchain since v4.28.0; `lake env leanchecker Repltest` tested exit 0), and tested `lake help check` (--paranoid/--inadvisably-no-sandbox). The integration details of the REPL protocol and lake commands are in math-idea-forge references/lean-tool-quickref.md §3–§5 (channel operations belong there; gating semantics belong to this file); **this section does not change the L1–L4 verdict semantics or the acceptance mapping table; it only gives scriptable command recipes per tier**.

### Final-verification pipeline, three tiers (batch scripted, order fixed)

| Tier | Command recipe | Verdict |
|---|---|---|
| Tier 1: allTactics whole-file scan | `echo '{"path": "<file>.lean", "allTactics": true}' \| lake env .lake/packages/repl/.lake/build/bin/repl` | In the output `tactics[]`, check `usedConstants` item by item — **any `"sorryAx"` means rejection** (a machine-readable incomplete-proof signal; tested: the usedConstants of `sorry` directly shows sorryAx); also check the accompanying `sorries` and `messages` |
| Tier 2: kernel replay (L3) | Per module: `lake env leanchecker --fresh <Module>` (**no error output = pass**); full: `find .lake/build/lib/lean -name '*.olean' \| xargs -n1 lake env leanchecker` | For --fresh semantics and the acceptance-grade requirement see the L3 section above (text unchanged); prevents environment pollution |
| Escalation channel: sandboxed replay | `lake check` (bwrap-sandboxed kernel replay); `lake check --paranoid` (additionally runs the bundled external checkers leanchecker-paranoid/lean4lean/nanoda/con-leche/con-ron) | High-risk scenarios; requires the project to carry `lake-manifest.json`; on Windows the bubblewrap dependency is untested, works on Linux |

### L2 repl-driven #print axioms hard gate (script assertion mode)

- Batch assertion script mode: for each main theorem send `{"cmd": "#print axioms <name>"}` to the REPL → assert that the output in `messages[].data` contains no `sorryAx` / `Lean.trustCompiler` / `*_native.decide.ax_*` / `*_native.native_decide.ax_*` / custom axioms; the whitelist allows only `propext`, `Classical.choice`, `Quot.sound` (the L2 section semantics are unchanged; the two native naming patterns have different globs and both are red flags — see the "L2 axiom-naming pattern confirmed by testing" section below; the repl has no official gating sample, so the script asserts on its own).
- **Use together with Audit.lean**: persistent gating goes through Audit.lean + `#guard_msgs` (this file's v2.2 section, text preserved); the repl batch assertion is for a one-shot full run at acceptance time (do not write `#` commands into library files).

### lean-action CI quick reference (pointer, not repeated)

For the CI integration recipe (leanprover/lean-action@v1, use-mathlib-cache, LEAN_NUM_THREADS, appended Audit.lean build and rg scan steps), see the "lean-action CI integration" section above in this file (v2.2 increment, text preserved); file-level writing is in math-idea-forge references/lean-file-conventions.md §10.

### L1 guard error samples (to prevent misreading as statement errors; tested locally on 4.36.0)

- **Large-number power guard**: `theorem huge : (2^5000 : Nat) % 97 = 62 := by decide` is blocked twice — `exponent 5000 exceeds the threshold 256 … use set_option exponentiation.threshold` + `maximum recursion depth … set_option maxRecDepth`. Handling: after adding file-level `set_option exponentiation.threshold 10000` and `set_option maxRecDepth 100000`, it **passes with zero axioms (about 1.9s)**. Hitting these two guards ≠ a statement error; do not reject the statement.
- **Quantified propositions have no Decidable instance**: `example : ∀ n : Nat, n + 0 = n := by decide` reports `failed to synthesize Decidable (∀ …)` — decide applies only to kernel-evaluable degenerate instances (mind this when choosing instances for statement unit tests).

### L2 axiom-naming pattern confirmed by testing (for the script whitelist verdict table)

- `native_decide`: `theorem natmod : (10^10 : Nat) % 7 = 4 := by native_decide` → `#print axioms` gives `natmod._native.native_decide.ax_1_1`; the `decide +native` variant gives `t._native.decide.ax_1_1`. **Verdict patterns: both `*_native.native_decide.ax_*` and `*_native.decide.ax_*` are native-evaluation axioms** (for the L2 red-flag verdict semantics see above, text unchanged).

### Numerical-evidence admission standard (interval discipline for the verified_by_computation channel)

- The **endpoints of numerical interval evidence must be exact rationals** (mpmath.iv `_mpi_` exports binary fractions; python-flint arb has no exact-endpoint export and serves only as scouting) — the recipe is in math-idea-forge references/search-lane-checker.md §8.1.
- **Directly deciding large Rat numbers is forbidden** (tested: `reduction got stuck at match 0 - (lo.num + 1)`; Rat normalization contains well-founded recursion the kernel cannot unfold) — substitute a **Nat cross-multiplication** literal comparison, tested to pass with zero axioms; for the recipe and boundary see fidelity-audit.md (the v2.3 increment section).

### Autopilot batch-acceptance threshold note (v2.4 increment)

> Source: `notes/design-blueprint.md` §12.3 #3 (the v2.4 autonomous-layer injection, 2026-11-29); the survey basis is in that blueprint's §12.1 groups E/F — AutoResearchEval's forced "output vs evidence" comparison (the 82.5% self-assessment distortion lesson), BERI's audit of Sakana MLR (self-review is only a first pass, never a gate), and the audit reconciliation standard "given the logs, the conclusions can be replayed". The duty side = math-autopilot (blueprint §12.2). **This section only notes the batch-acceptance thresholds and label write authority; it does not change the L1–L4 verdict semantics or the acceptance mapping table (the table above is unchanged and must not be relaxed).**

- **Autonomous-mode batch CI acceptance does not lower the thresholds**: when the duty agent runs batch checks, this section's "final-verification pipeline, three tiers" is executed tier by tier as usual — the allTactics usedConstants check for sorryAx → L2 repl axiom assertions (whitelist semantics unchanged) → L3 `leanchecker --fresh` kernel replay (**acceptance-grade must use --fresh; batch/unattended runs do not switch to non-fresh**) → the rg bypass scan (the cheat-hygiene.md pattern) with zero hits or documented exemptions; result labels are still applied item by item per the "Acceptance mapping (fixed, must not be relaxed)" table — duty efficiency must not merge, skip tiers, or downgrade verdicts.
- **Tier-A labels may be written only by verifier processes**: the three Tier-A labels `machine_checked` / `externally_verified` / `verified_by_computation` can be written only by verifier processes (deterministic tool processes such as leanchecker / repl assertion scripts / comparator); the duty agent has no self-stick authority — on the agent side, outputs not confirmed by a verifier default to `conjectural` / `unverified`, and items that pass verification get a review status such as `human-check-pending` awaiting human confirmation (reusing the D2 review-status axis without changing semantics; compatible with "AI adjudication only raises review status, never raises the result tier" — a verifier process writing ≠ the agent self-sticking; before human confirmation, do not assert externally or claim completion).
- **Batch acceptance outputs carry the verbatim commands and exit codes when written back to events.jsonl**: every batch acceptance record carries the **full verbatim command and exit code** (only exit 0 counts as a pass; protocol text unchanged), written back to `events.jsonl` (the nine-value event-type enum; the sole schema home = math-research-desk references/board-and-ledger.md §3) for reconciliation replay — the reconciliation standard = "given the logs, the conclusions can be replayed", not "logs exist".

### Self-adjudication acceptance note (the v2.5 increment)

> Source: `notes/full-auto-spec.md` — the v2.5 full-auto layer's sole normative home (spec §3 INV-4; §4.2 T1–T2; §7; the mode table in §2); injection mapping: `notes/design-blueprint.md` §13.6 #4 (2026-11-29; the spec is not duplicated in full text here). **This section fixes only the mode-invariance of the acceptance machinery under self-adjudication; it does not change the L1–L4 verdict semantics or the acceptance mapping table (the table above is unchanged and must not be relaxed).**

- **The acceptance mapping and the four-tier verification ladder are unrelaxable by mode (spec §3 INV-4: "no mode relaxes this ladder"; §4.5 #4: "the ladder is slow today" is never an argument)**: in full-auto, grading any `machine_checked` conclusion (i.e., L2+ on the ladder) still requires the full ladder — L1 compile → L2 axiom audit (whitelist `propext` / `Classical.choice` / `Quot.sound`; `sorryAx` / `*_native.*` patterns are red flags) → L3 kernel replay `leanchecker --fresh` (acceptance grade; batch/unattended runs never switch to non-fresh) → the rg bypass scan with zero hits or documented exemptions. No desk mode merges, skips, or downgrades a tier.
- **Verifier processes remain the sole writers of the Tier-A labels (spec §3 INV-4; §4.6)**: `machine_checked` / `externally_verified` / `verified_by_computation` are still written only by verifier processes (deterministic tool processes such as leanchecker / repl assertion scripts / comparator); the v2.5 transfer of judgment ownership to the self-adjudication protocol covers the duty loop's decision domains, never the label-write authority — an adjudicated artifact without a verifier-process ladder pass stays `conjectural` / `unverified`.
- **Adversarial dual-verdict records are evidence-ledger/audit entries, never acceptance verdicts (spec §4.1a; §4.2 T1–T2; §7)**: the AD-1/AD-2 verdicts (with structured locators and hashes, logged in the round log's `adjudications` array, replayable) raise review status only and never substitute for any ladder tier or any row of the acceptance mapping — AGREE+AGREE without a verifier-process ladder pass does not produce `machine_checked`; the label comes solely from the verifier process having run the ladder (D2's labels and review-status axis unchanged).
- **`human-check-pending` is a non-blocking flag in full-auto (spec §2 mode table; §4.2 T1–T2; §7 — the sole v2.4 semantic adjusted, supersession registered in blueprint §13.8)**: AGREE+AGREE + ladder pass → the claim enters the evidence ledger as `machine_checked` with review state `human-check-pending` and a queue entry noting the pending confirmation; the duty loop continues without a human wait (correctness anchored by the ladder + dual verdicts; external claims remain impossible via INV-2). The flag semantics of the D2 review-status axis are unchanged; in supervised mode the v2.4 blocking reading applies verbatim.

## Sources

- Tier verdict semantics: `notes/design-blueprint.md` §5 (authoritative conclusions verified by the user), included in full without abridgment.
- lean4checker (leanprover): the --fresh workflow, cheat-detection principles, CI integration, trust boundaries, the native blind spot, bignum/olean pitfalls. Since v4.28.0 it merged into the Lean main repo as `leanchecker`; the original repo docs were archived read-only on 2026-03-25 — do not copy the old `lake exe lean4checker` usage.
- lean-lsp-mcp (oOo0oOo): lean_goal / diagnostics / the lean_verify axiom audit; leanprover-community/repl: the JSON protocol, env backtracking.
- alphaproof-nexus-results: set_option combinations for large proofs.
- Certificate-channel acceptance details (Pattern 10, channel a): `notes/breakthrough-patterns.md` Pattern 10 channel a; Keller (Brakensiek–Heule–Mackey–Narváez 2020, ~30GB DRAT); Boolean Pythagorean triples (Heule–Kullmann–Marek 2016, ~200TB DRAT); Cruz-Filipe et al.'s Coq verification of the 200TB DRAT (2017/2019 both kept as recorded).
- v2.2 increment (Audit.lean / L1.5 / lean-action): the Lean official reference Axioms page; the MathlibTest layout (mathlib4 lakefile.lean); lean-loeb Audit.lean; the Lake reference (recursive import build); the import-graph README; the MathlibPR benchmark paper arXiv:2605.07147; the lean-action README (leanprover/lean-action) — the file-level writing authority is in math-idea-forge references/lean-file-conventions.md.
