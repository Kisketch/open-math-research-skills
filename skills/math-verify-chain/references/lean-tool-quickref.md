# lean-tool-quickref — Pointer card (the sole command-level canonical file is in math-idea-forge)

Load when: a math-verify-chain session needs to look up Lean tool **command-level recipes** (MCP startup prerequisites and rate limits, REPL JSON protocol, lake commands, the lemma-lookup funnel, error cross-reference, interaction-channel selection) — first read this pointer card to get the canonical file's location, then follow the pointer to the sole canonical file for the full text — this card is not a second copy of the body.

> **Nature (fixed)**: this file is the gate-parseable pointer card, **not a copy of the canonical file**.
> The sole command-level canonical file = `../../math-idea-forge/references/lean-tool-quickref.md`
> (suite-root-relative: `skills/math-idea-forge/references/lean-tool-quickref.md`).
> Deployments MUST keep the `skills/<name>/` directory layout intact so this relative link resolves.
> Startup prerequisites: (1) run a manual `lake build` once at the project root before starting
> the MCP (speeds up startup, avoids client timeouts); (2) external search tools
> (leansearch/loogle/leanfinder/hammer_premise) are rate-limited to 3 requests/30 seconds;
> when rate-limited, degrade to `lean_local_search` (local ripgrep, no rate limit).
> **Sync discipline (fixed)**: the tool-operations body lives only in the sole canonical file
> and must not be copied into this card; keep this pointer's path in sync with SKILL.md.

## Linkage

- Full tool-operations text (10 sections: lean-lsp-mcp integration / rate-limit workarounds / REPL JSON / allTactics / lake CLI / Mathlib scaffolding / the lemma-lookup funnel / error cross-reference / channel selection / linkage) → `../../math-idea-forge/references/lean-tool-quickref.md`.
- Within this skill: acceptance verdict semantics (L1–L4, the axiom whitelist, --fresh, the rg scan) → `references/lean-grading.md`; cheat scanning and wrap-up → `references/cheat-hygiene.md`; fidelity and unit tests → `references/fidelity-audit.md`.

## Sources

- This card is a pointer card with no independent survey sources; for all source attributions of the canonical file it points to, see the canonical file's header "Sources and tested baselines" and its closing "Sources" section (the v2.3 tool-operations survey, 2026-11-29).
