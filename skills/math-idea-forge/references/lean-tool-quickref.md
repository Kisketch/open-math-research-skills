# lean-tool-quickref — Quick-operation card for driving Lean (lean-lsp-mcp · REPL · lake · lemma-lookup funnel · error crosswalk · channel selection)

Load when: the prove lane actually drives Lean tools (links SKILL.md steps 4/5) — load this file when hooking up MCP/REPL, running lake commands, looking up Mathlib lemmas, reading errors to decide countermeasures, or deciding which interaction channel to use.

> **Division-of-labor boundary (with other suite components, fixed)**: this file governs only the **tool-operation layer** — channel hookup, command recipes, the error crosswalk, channel selection; proof-advancement discipline (library-first search / hypothesis ledger / gap filling / triage) lives in `prove-lane-lean.md`; file-layer conventions live in `lean-file-conventions.md`; acceptance-adjudication semantics (L1–L4, the axiom whitelist, native blind spots) belong solely to `math-verify-chain/references/lean-grading.md`.
> **Sources and hands-on verification basis**: every entry in this file comes from the v2.3 tool-operation research (2026-11-29) — lean-lsp-mcp (README + docs/tools.md fetched), leanprover-community/repl (README + a hands-on transcript on local Lean 4.36.0), the lake CLI (Lean 4.36.0 / Lake 5.0.0 `lake --help`/`lake help build`/`lake help check` measured outputs), the lean4checker README, the leanprover-community install page (install/project.html fetched), the loogle site and /json API measured, leansearch.net, Pantograph (README + doc/repl.md + doc/rationale.md), LeanDojo / LeanDojo-v2 READMEs; the error crosswalk table is entirely verbatim measured output of local `lean sig.lean`.

## Contents
1. The lean-lsp-mcp main channel and the AI proof loop · 2. Prerequisites and rate-limit avoidance · 3. REPL JSON protocol batch checking · 4. REPL allTactics file-level scanning · 5. lake CLI quick reference · 6. Mathlib project scaffolding and caching · 7. The lemma-lookup funnel four-piece set · 8. Common error signals→fixes crosswalk · 9. Interaction-channel selection tiers · 10. Handoff

## 1. lean-lsp-mcp: the main channel for AI-driven Lean

- **Hookup**: `uvx lean-lsp-mcp` (install uv first); for Claude Code use `claude mcp add lean-lsp uvx lean-lsp-mcp`; for VSCode configure `{"servers":{"lean-lsp":{"type":"stdio","command":"uvx","args":["lean-lsp-mcp"]}}}`. The project root must contain `lean-toolchain` and `lakefile.lean`/`lakefile.toml`; the environment variable `LEAN_PROJECT_PATH` points at the project.
- **Core tools** (full list from docs/tools.md): `lean_goal`/`lean_term_goal` (read proof goals by line/column), `lean_diagnostic_messages` (all diagnostics for a file, filterable by severity), `lean_hover_info`, `lean_declaration_file`, `lean_references`, `lean_completions`, `lean_run_code` (compile a snippet standalone), `lean_multi_attempt` (try several tactics in parallel at one proof position, each returning goal state + diagnostics), `lean_code_actions` (fetch "Try This" suggestions with resolved edits), `lean_verify` (returns the axioms used + a source-pattern scan for sorry/axiom), `lean_minimal_hypotheses`, `lean_profile_proof` (per-line timing to find slow tactics), `lean_build` (lake build and restart the LSP), `lean_local_search` (requires ripgrep).
- **Standard AI proof-loop moves (fixed)**: `lean_goal` reads the goal → `lean_multi_attempt` tries 3–5 candidate strategies in parallel → continue with the one whose diagnostics are clean → finish with `lean_verify` to confirm no sorry/axiom. Exploration and commitment are separated: multi_attempt is only for screening; write it down only after selecting (same origin as prove-lane-lean.md's multi_attempt discipline).

## 2. Prerequisites and rate-limit avoidance (otherwise slow, timeouts, errors)

1. **Run `lake build` manually once at the project root before starting the MCP** (the README explicitly requires it: speeds up startup and avoids client timeouts).
2. **External search tools** (leansearch/loogle/leanfinder/hammer_premise) are rate-limited to 3 requests/30 seconds; when rate-limited, fall back to `lean_local_search` (local ripgrep, no rate limit). If remote Loogle is throttled, enable local Loogle (`LEAN_LOOGLE_LOCAL`; requires an already-built Mathlib project; first indexing peaks around 13 GiB of memory; Unix only — on Windows go through WSL); or self-host endpoints (`LOOGLE_URL`, `LEAN_HAMMER_URL`).
3. `LEAN_MCP_DISABLED_TOOLS` disables specified tools (e.g. disable `lean_run_code`); `LEAN_MAX_OUTPUT_CHARS` defaults to 6000 and controls output truncation.
4. Speeding up `lean_run_code`/`lean_multi_attempt` requires adding the repl dependency to the lakefile and **pinning it to the toolchain-matching rev** (README example `rev = "v4.35.0"`).
5. For stricter isolation use the official Docker image (default project path /workspace, with lean_run_code disabled).

## 3. REPL JSON protocol: resident-process batch checking

- **Hookup in three steps** (measured on local Lean 4.36.0): ① add `[[require]] name = "repl"` + `git = "https://github.com/leanprover-community/repl"` + `rev = "<toolchain tag>"` to lakefile.toml (align the tag with the toolchain version; for the tag list see the GitHub API); ② `lake build repl` (**note: a bare `lake build` does not build dependency exes — you must name the `repl` target**); ③ `lake env .lake/packages/repl/.lake/build/bin/repl < in.json`.
- **Protocol**: JSON on stdin, commands separated by blank lines. `{"cmd": "..."}` opens a new environment (optionally with `"env": N` to continue in a historical environment, enabling backtracking); `{"tactic": "...", "proofState": N}` continues from an existing proof state. Output includes `env` (environment number), `messages` (severity/pos/endPos/data), `sorries` (pos/endPos/goal/proofState), and continued steps return `goals`; on v4.36.0 completion it returns `{"proofStatus": "Completed", "proofState": 1, "goals": []}` — **use proofStatus to decide proof completion**.
- **Measured session**: `{"cmd": "def f (x : Unit) : Nat := by sorry"}` → `sorries[{proofState:0, goal:"x : Unit\n⊢ Nat"}]` + warning "declaration uses `sorry`"; `{"tactic": "exact 37", "proofState": 0}` → `{"proofStatus": "Completed", ...}`.
- **Verify multiple lemmas in batch with a resident REPL process** (JSON in and out) instead of spawning `lean` per lemma: the environment number reuses already-imported context, saving repeated elaboration. Other batch capabilities: pickle persistence `{"pickleTo": "path.olean", "env": N}` / `{"unpickleEnvFrom": ...}`; `lake exe test` runs the bundled test suite.
- **Known pitfall (carried over from lean-grading.md; original wording kept)**: tactic mode self-labels experimental; in term mode sorry produces no proof state — the "proof backfill" stage of a fully automated proof flow may break the chain; fall back to manual work.

## 4. REPL allTactics: file-level batch trajectory extraction

- Batch-check/extract trajectories for an existing file: `echo '{"path": "test_tac.lean", "allTactics": true}' | lake env .lake/packages/repl/.lake/build/bin/repl` (path relative to the project root).
- The output is a `tactics` array; each item carries the `tactic` source text, `pos`/`endPos`, `goals`, `proofState`, `usedConstants` — **the usedConstants of a `sorry` directly shows `"sorryAx"`**, a machine-readable incomplete-proof signal; the full-file `sorries` and `messages` come along.
- **Suite use**: this item is math-verify-chain's final-verification pipeline stage one (allTactics scans the whole file; any usedConstants containing sorryAx gets bounced back); for script recipes and gate semantics see math-verify-chain references/lean-grading.md, checker-quickref section.

## 5. lake CLI quick reference (measured locally on Lean 4.36.0 / Lake 5.0.0)

- `lake build [<targets>...]`: target syntax `@[<package>/][<target>|[+]<module>][:<facet>]`; common global options `--old` (rebuild only changed modules), `--no-build` (exit without building), `-K key=value` (override config), `--wfail`/`--fail-level=lv` (treat warnings as failures), `-q`, `-v`.
- `lake env <cmd> <args>...`: run a command inside the package environment (e.g. `lake env leanchecker X`); `lake lean <file>` elaborates a single file in the Lake context; `lake exe <exe> <args>...`; `lake clean` / `lake update` / `lake query` / `lake serve`.
- `lake check [--paranoid] [--inadvisably-no-sandbox]`: builds the default targets, exports, and runs kernel replay inside the bwrap sandbox; `--paranoid` additionally runs the bundled external checkers (leanchecker-paranoid/lean4lean/nanoda/con-leche/con-ron); requires the project to have `lake-manifest.json`. **On Windows it depends on bubblewrap; not measured whether it passes**.
- CI guards: `lake check-build` / `check-test` / `check-lint` (check whether the default build target / test driver / lint driver are configured).
- ⚠️ **`lake check-env` does not exist** (measured: `lake help check-env` only prints the global command list) — the close matches are check-build/check-test/check-lint; do not write it into scripts.

## 6. Mathlib project scaffolding and object caching (skip compiling the giant library)

- **Project init four-in-a-row (fixed)**: `lake +v4.24.0 new my_project math` (the trailing `math` keyword = mathlib4 enters the dependencies; match the version to the current toolchain) → enter the project and `lake update` → `lake exe cache get` (pull precompiled caches, saving hours of compiling) → `lake build`.
- **On Windows, retry failed downloads with `lake exe cache get!`** ("forces lake to re-download the cache files it failed to download before", the official workaround).
- **Upgrading Mathlib in two steps**: ① update the toolchain `curl -L https://raw.githubusercontent.com/leanprover-community/mathlib4/master/lean-toolchain -o lean-toolchain`; ② `lake update` (updates Lean/Mathlib together and downloads new caches; projects using leanblueprint/doc-gen should instead run `lake -R -Kenv=dev update`). Verify with: `lake exe mk_all && lake build`.
- Note: `lake exe cache put` has no confirmed source and is not included. Caches are several GB (the first download needs user confirmation; blueprint pitfall-avoidance item 9).

## 7. The lemma-lookup funnel four-piece set (local zero-cost first, then rate-limited external)

**Fixed order (fixed)**: tier 1 `exact?`/`apply?` → tier 2 Loogle type patterns → tier 3 LeanSearch natural language → tier 4 `lean_hammer_premise` (hands you relevant lemmas given the current proof state). The funnel is only **directional motivation**; the hard gate is still prove-lane-lean.md §1's "≥2 search tools with the working path recorded".

1. **`exact?`/`apply?`** (built into Lean core, no Mathlib needed; measured on local 4.36.0): `example : 2 ≤ 4 := by exact?` → `Try this: [apply] exact Nat.le_of_ble_eq_true rfl`; `example : List.map f (l ++ l') = List.map f l ++ List.map f l' := by apply?` → `Try this: [apply] exact List.map_append`.
2. **Loogle type patterns** (official site help): constant name `Real.sin`; name substring `"differ"`; subexpression `_ * (_ ^ _)`; metavariable `Real.sqrt ?a * Real.sqrt ?a`; any argument order `(?a -> ?b) -> List ?a -> List ?b` yields `List.map`; conclusion constraint `|- tsum _ = _ * tsum _`; to find data/theorems use `⊢ (_ : Type _)` / `⊢ (_ : Prop)`; comma-separated multiple filters must all hit. Programmatic API: `GET https://loogle.lean-lang.org/json?q=<pattern>` returns `{"count":...,"hits":[{"name":...,"module":...,"type":...}]}`. ⚠️ **Measured lesson: the non-linear pattern `?a + ?b = ?b + ?a` triggers a heartbeat timeout** — keep queries specific and avoid strongly non-linear metavariables.
3. **LeanSearch** (https://leansearch.net): search Mathlib theorems with natural-language descriptions; turn on "Query Augmentation" for better recall; inside MCP use `lean_leansearch`/`lean_leanfinder` (rate-limited 3 requests/30s).

## 8. Common error signals→fixes crosswalk (verbatim measured output of local Lean 4.36.0 `lean sig.lean`)

| Error text (for pattern matching) | Meaning | Action |
|---|---|---|
| `warning: declaration uses 'sorry'` | Proof unfinished | May keep during interactive work; must be zeroed before delivery (REPL checks sorries / lean_verify checks sorryAx / allTactics checks usedConstants) |
| `error: don't know how to synthesize placeholder` (with context: x : Nat ⊢ Nat) | A hole in term mode | Fill the intermediate quantity explicitly with `let`/`have`, or rewrite as a tactic block |
| `error: Type mismatch\n  rfl\nhas type\n  ?m.8 = ?m.8\nbut is expected to have type\n  1 = 2` (with `Not a definitional equality`) | Statement and proof do not match | First check whether the theorem statement was miscopied, then switch proofs |
| `error(lean.synthInstanceFailed): failed to synthesize instance of type class\n  Foo` (with the official Hint: Type class instance resolution failures can be inspected with the set_option trace.Meta.synthInstance true) | Missing instance | **First check namespaces/scoped instances** (`open` the corresponding namespace), then `#check @<Class>` to see the requirements; if still missing, construct it explicitly or use `haveI : Foo := ⟨...⟩`; for debugging enable trace.Meta.synthInstance |
| `error: unsolved goals\ncase left\n⊢ 1 = 1\n\ncase right\n⊢ True` | The tactic block did not close all goals | Fill in each listed remaining goal one by one (exact?, constructor, assumption, etc.) |

- General fallback: `lake env lean <file>` reproduces a single file; `lean_profile_proof` locates slow tactics.
- Big-number decide hitting the `exponentiation.threshold` / `maxRecDepth` guards, or Rat big-number decide hanging → not a statement error; see math-verify-chain references/fidelity-audit.md (decide-channel boundaries) and lean-grading.md L1 guard samples; do not misjudge.

## 9. Interaction-channel selection tiers (fixed)

| Scenario | Channel |
|---|---|
| Rewriting/verifying single proofs, everyday coding | **lean-lsp-mcp or lean4 REPL** (this suite's default channel) |
| Large-scale tactic search / tree search / RL | **Pantograph** (lenianiva, Apache-2.0; "machine-to-machine interaction", designed for the search view — errors such as placeholder do not terminate but are treated as new goals; `goal.start`/`goal.tactic` (fails if the goals field does not exist)/`env.catalog`/`env.inspect`/`goal.save/load` pickle; errors uniformly `{"error": type, "desc": ...}`; needs external timeouts and cgroups as a backstop against infinite loops) |
| Extracting proof-state datasets / training provers | **LeanDojo-v2** (`pip install lean-dojo-v2` + PyPantograph; Python≥3.11, CUDA GPU; HFProver/ExternalProver/RetrievalProver) |
| LeanDojo v1 | **Disabled** (README explicitly deprecated; new projects are pointed to v2) |

- Adjudication: bring in Pantograph / LeanDojo-v2 only when entering the batch-search or training phase; swapping the "working brain" at the model layer (DeepSeek-Prover-V2/LeanCopilot etc.) is covered by blueprint §6.5 and is outside this file's scope.

## 10. Handoff

- Proof-advancement discipline (the library-first decision tree / hypothesis ledger / gap filling / triage / the phrasing bank) → `references/prove-lane-lean.md`; file-layer conventions → `references/lean-file-conventions.md`.
- Acceptance semantics (L1–L4, the #print axioms whitelist propext/Classical.choice/Quot.sound, --fresh, rg scans, native blind-spot tagging) → `math-verify-chain/references/lean-grading.md` and `cheat-hygiene.md`; batch scripted-check recipes → lean-grading.md's checker-quickref section.
- The Mathlib second-half retrieval contract (seminar side) → `math-seminar/references/search-contracts.md` §2.3.

## Sources

- lean-lsp-mcp (oOo0oOo) README + docs/tools.md (fetched in this session): hookup, core tools, prerequisites and rate limits, Docker.
- leanprover-community/repl README + a hands-on transcript on local Lean 4.36.0: the JSON protocol, proofStatus, allTactics/usedConstants, pickle.
- lake CLI measured locally (elan 4.2.4 / Lean 4.36.0 / Lake 5.0.0 `lake --help`, `lake help build`, `lake help check`, `lake help check-env`); lean4checker README (leanchecker usage).
- leanprover-community.github.io/install/project.html (fetched in this session): scaffolding and caching.
- loogle official site + /json API measured; leansearch.net; docs/tools.md rate-limit annotations.
- Pantograph (README, doc/repl.md, doc/rationale.md); LeanDojo / LeanDojo-v2 READMEs (fetched in this session).
- Error crosswalk table: actual `lean` output for the five error classes from a local temp-directory sig.lean (including the error code lean.synthInstanceFailed and the Hint original text).
