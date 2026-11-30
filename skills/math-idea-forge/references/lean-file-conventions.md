# lean-file-conventions — Lean File Writing Conventions (lakefile · file header · imports · naming · layout · checker placement · CI)

Load when: creating or modifying `.lean` files (file header/docstring, imports, naming, namespace layout, deprecation aliases), initializing or adjusting the lakefile and CI, or cleaning up the import surface (throughout the prove lane; acceptance-adjudication semantics remain solely with math-verify-chain L1–L4).

> Sources: the Mathlib style guide mathlib.org/contribute/style.html and the naming page mathlib.org/contribute/naming.html (Module headers / Imports / Naming / Deprecation / Variables sections, fetched in full and checked during research); the official Lean reference lean-lang.org/doc/reference/latest (Lake / Modifiers / Axioms sections); lean4 issue #4106 (the lakefile.toml default stance) and Lake source src/lake/Lake/CLI/Init.lean (the built-in math template); import-graph README (leanprover-community/import-graph); lean-action README (leanprover/lean-action; the old leanprover-community path 404s); lean-loeb Audit.lean (github.com/namin/lean-loeb); mathlib4 API hands-on check (34 top-level branch directories); the LeanProject template (leanprover-community/LeanProject); the MathlibPR benchmark paper arXiv:2605.07147. The above are fetch conclusions from the v2.2 systematic research (design-blueprint.md §10.1 group C); behavioral details defer to the toolchain's current version.

## Contents
1. lakefile and official project templates · 2. File header and module docstring · 3. Import grouping and hygiene · 4. Naming conventions and the symbol dictionary · 5. namespace/section/variable and layout constraints · 6. Declaration order and API design · 7. deprecated conventions · 8. #print axioms and checker placement (Audit.lean) · 9. Mathlib isomorphic paths and LeanProject · 10. lean-action CI integration · 11. grep import full replay · 12. Handoff to other suite components

## 1. lakefile and official project templates

- New projects always `lake new <name> math`: the official math template is built into Lake's source (Init.lean), generating lakefile.toml + lean-toolchain + lake-manifest.json + GitHub workflows (lean-action CI + docgen-action + mathlib-update-action with periodic upgrade PRs/issues); the `math-lax` variant does not pin versions.
- **lakefile.toml is the default**: fully declarative configuration; lakefile.lean is an expert feature for complex needs (the maintainer stance in lean4#4106), and Mathlib keeps .lean precisely because it needs programmatic leanOptions/lintDriver.
- The template pins leanOptions (**the suite's default build and style baseline; do not delete**): `relaxedAutoImplicit = false`, `maxSynthPendingDepth = 3`, `weak.linter.mathlibStandardSet = true`, `pp.unicode.fun = true`; `require "leanprover-community" / "mathlib" @ git v<lean-version>`.
- Division of labor: the template governs project-level defaults; per-proof local exemptions use set_option (for combinations see math-verify-chain references/lean-grading.md).

## 2. File header and module docstring

Fixed skeleton (order must not change): copyright info → the `Authors` line (**use Authors even for a single author**; no period at line end; authors separated by 「, 」) → the `module` keyword on its own line immediately after the copyright header → imports → exactly one blank line → the `/-! ... -/` module docstring (`/-!` and `-/` each on their own line).

- The docstring must contain: file title, content summary (**main definitions and main theorems**), notation used, references (add new bibliography entries to docs/references.bib); docstrings feed the auto-generated docs.
- VS Code skeleton shortcuts: `copy`+TAB, `m`+TAB.
- Suite use: when math-paper-craft archives proof files it indexes provenance by the docstring's Main results (together with the D3 provenance header).

## 3. Import grouping and hygiene

- Blank line after the `module` line; public imports form one group; another blank line, then non-public imports form one group (with import-all, start yet another group); meta imports go at the top of each group (no blank line between meta and non-meta); within each group, alphabetical order.
- Tactic files are usually not meta-imported into theory files.
- Before finalizing, run the import-graph hygiene commands: `#min_imports` (compute the minimal import set), `#norm_imports` (remove transitive redundancy), `#redundant_imports`, `#find_home` (suggests which module a declaration should move up to), `lake exe graph` dependency-graph visualization — shrink the compile surface and injection surface of AI-generated "kitchen-sink" imports.
- Mathlib's own guard: `linter.checkInitImports` + Mathlib.lean `-- shake: keep-all`.

## 4. Naming conventions and the symbol dictionary

- Prop items such as theorems/proofs use **snake_case**; types and structures use **UpperCamelCase**; functions follow the return type; American spelling.
- Symbol dictionary: `∨`→or, `∧`→and, `↔`→iff, `∈`→mem, `∣`→dvd, `⊔`→sup, `•`→smul.
- **Conclusion-style naming**: name by the conclusion (`mul_zero`, `succ_ne_zero`); hypotheses use `of` in order of appearance (`A → B → C` is named `C_of_A_of_B`); two-way implications use `_iff`; injections `f_inj`; extensionality `.ext`/`.ext_iff`.
- Predicates as prefixes: `IsClosed (Icc a b)` → `isClosed_Icc`; exception suffixes `_injective/_surjective/_monotone/_strictMono` and the like; free-state morphisms take the `map_` prefix.
- Variable conventions: α β γ for types, h h₁ for hypotheses, m n k for naturals, p q r for predicates, G for groups, R for rings, 𝕜 for fields, E for linear spaces.
- Suite linkage: AI-generated lemma names follow this section's dictionary and conclusion-style patterns; math-verify-chain's statement audit lists "name inconsistent with statement semantics" as one of its red flags.

## 5. namespace / section / variable / open and file-level layout constraints

- All declarations and commands (variable, open, section, namespace, notation, etc.) go **at top level, flush left**; content inside an opened namespace/section is not indented; `/-! ###` serves as sub-section headings; leave a blank line between declarations.
- Line width ≤100 characters; a single file ≤1500 lines (mathlib `linter.style.longFile`); the file header is checked by `linter.style.header` — split overly long files with `/-! ###` blocks rather than stretching one file.
- `private` is visible only within the file; `protected` is excluded from `open`'s scope and requires a qualified name; mathlib `proof_wanted` elaborates to a private placeholder declaration.
- Suite linkage: mark internal helper declarations `private` to shrink the API surface — math-verify-chain excludes the cheat surface of "unexposed declarations".

## 6. Declaration order and API design

- `def` defaults to semireducible and `abbrev` to reducible; use the defaults unless you give a reason; wrap fully sealed types in structures rather than `irreducible`; use `irreducible_def` only with profiling evidence.
- Needing `erw`/`rfl` after simp/rw is a "missing API" signal; prefer `@[to_additive]`/`@[to_dual]` over hand-writing dual statements.
- Parameters left of the colon beat universal quantifiers/implications; leave a space after binders and make types explicit; `fun x ↦ x * x` (**λ is banned**); **`$` is banned — use `<|`**; types and return types fully explicit.
- Single blank line between declarations; **blank lines inside a declaration are banned by the linter** (use comments instead).

## 7. deprecated conventions

- Deletions/renames/signature changes break downstream: before removing a public declaration you must keep the old one and add `@[deprecated]` — for renames use `@[deprecated (since := "YYYY-MM-DD")] alias old_name := new_name`; with no direct replacement use the message form `@[deprecated "...deprecated in favor of..." (since := "YYYY-MM-DD")]`.
- `@[to_additive]` declarations need deprecation aliases for both the additive and multiplicative versions; auto-generated names like `_match` are exempt, named instances need no deprecation; deprecated declarations may be deleted after **6 months**; relay renames X→Y with W→X are allowed but discouraged.
- Suite linkage: when upgrading the suite's own Lean assets (renaming lemmas / swapping proofs), keep the "old-name alias + since date" transition and log it in the registry; clean up in bulk after 6 months so downstream skill references do not dangle.

## 8. #print axioms and checker placement (Audit.lean)

- `#print axioms <name>` recursively lists all axioms a declaration depends on; the standard three axioms are propext / Classical.choice / Quot.sound; `sorryAx` corresponds to any sorry; native_decide introduces its own dedicated axiom (compiler-dependent).
- **Placement**: `#` commands that produce output do not go into library files — put them in a separate audit file `Audit.lean` (the MathlibTest pattern: a standalone lean_lib + testDriver + standalone leanOptions that "simulate the downstream default environment" at build time), and pin the expected output with `#guard_msgs`:

  ```lean
  /-- info: 'foo' depends on axioms: [propext, Classical.choice, Quot.sound] -/
  #guard_msgs in #print axioms foo
  ```

  Any new axiom (sorryAx / native / custom axioms) sneaking in → #guard_msgs errors → the build goes red. Worked example: lean-loeb's Audit.lean pins the three-axiom footprint of its headline theorems one by one.
- Suite linkage: upgrade math-verify-chain's L2 from a one-shot REPL check to a persistent Audit.lean wired into CI; **whitelist and red-flag adjudication semantics still follow lean-grading.md's L2 section** (see its v2.2 increment section; this file governs how to write files, that one governs acceptance).

## 9. Mathlib isomorphic paths and the LeanProject scaffold

- Mathlib's top-level directories are layered by mathematical branch (34 observed via API: Algebra, Analysis, Combinatorics, Geometry, NumberTheory, Topology, Data, Tactic, etc.); "All files should be modules" — module name = file path.
- Suite-produced .lean files are placed per LeanProject-template semantics: **the proof body goes in `Project/`**; **only library-gap declarations intended for upstreaming go in `Project/Mathlib/<branch>/…`** (stored along Mathlib-isomorphic paths so a future upstream PR needs zero-cost path mapping).
- Lean breakthrough lines start directly from the **LeanProject** template as scaffold (blueprint-driven): `Project/` holds proofs, `Project/Mathlib/` holds declarations currently missing from Mathlib (the template's reserved to-be-upstreamed slots), and the root holds lakefile.toml / lean-toolchain / lake-manifest.json / the aggregate import file; the blueprint renders to GitHub Pages + an upstreaming dashboard via leanblueprint (interfacing with math-verify-chain's blueprint dependency-graph review). For directory general rules see math-research-desk references/folder-taxonomy.md §4 (the placement rules share this section's origin; changes in either place require a synchronized double edit).

## 10. lean-action CI integration

- `.github/workflows/ci.yml`: after checkout, `- uses: leanprover/lean-action@v1` (**the repo has moved to leanprover/lean-action; the old leanprover-community path 404s**); feature inputs include build/test/lint/mk_all-check/leanchecker etc., with `auto-config` auto-detected from the Lake workspace.
- Caching: actions/cache caches `.lake` by default (primary key = OS+architecture+manifest+commit); Mathlib downstream automatically runs `lake exe cache get` (`use-mathlib-cache` force-enables/disables; endpoint `MATHLIB_CACHE_GET_URL` → cache.mathlib.org/mathlib4) — a different thing from GitHub caching; set `LEAN_NUM_THREADS` when running leanchecker.
- Suite wiring: after lean-action, append math-verify-chain's Audit.lean build (the L2 gate) and an rg bypass-scan step so L2/L3 grading becomes a CI gate (command recipes in lean-grading.md).

## 11. grep import full replay

- `lake build` is itself a downstream replay: Lake automatically analyzes module imports, recursively builds the dependency graph, and rebuilds only changed artifacts by trace.
- One-hop grep: `grep -rl "^import <modified-module>" <project>/` lists direct downstream → replay candidate files one at a time with `lake env lean <file>` (the MathlibPR benchmark paper arXiv:2605.07147 uses exactly the one-hop import set as its evaluation context).
- Full-replay convention: `git ls-files -z '*.lean' | xargs -0 -n1 lake env lean`; or rely on a root file (Mathlib.lean lists all library modules with `public import` and marks `-- shake: keep-all`, making `lake build` equivalent to a whole-library replay).
- Text-grep layer-by-layer expansion covers only textual imports; for the exact transitive closure use import-graph's `lake exe graph --from/--to` or in-Lean `#import_diff`.
- Suite discipline: after changing a shared lemma file you must run "grep for downstream → xargs lake env lean replay"; log the replayed file count and the failure-zeroing per D9 (verify-chain records it as the L1.5 engineering check item — see lean-grading.md's v2.2 increment section; it does not change acceptance-mapping labels).

## 12. Handoff to other suite components

- Proof-advancement details (library-first search / hypothesis ledger / gap filling / triage) live in this lane's other file: references/prove-lane-lean.md; this file governs only **file-layer** conventions.
- Acceptance adjudication (L1–L4, the axiom whitelist, --fresh, rg scans) belongs solely to math-verify-chain references/lean-grading.md.
- Project physical directory classification (Lean project placement, large-artifact layering) belongs to math-research-desk references/folder-taxonomy.md; the D4 skeleton is unchanged.
