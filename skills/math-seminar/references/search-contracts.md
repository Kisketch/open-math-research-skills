# search-contracts — Search Contracts, Per-Source Division of Labor and Full Pitfall Table, Citation Verification Funnel

Load when: initiating a search / choosing sources and constructing queries / hitting API pitfalls / verifying citations or exporting BibTeX (math-seminar Steps 1, 2, 7).

> Sources: scientific-agent-skills (database-lookup search contract), arxiv-mcp-server (blazickjp), paper-search-mcp (openags), zbmath-mcp (iwaokimura), zotero-mcp (54yyyu) upstream specs, with excerpts from design blueprint §3.2/§6.2/pitfall list items 1/6/7/8/22; the arXiv query syntax is the official arXiv API standard. On conflict with an upstream README, upstream wins and the discrepancy is reported.

## 1. Search Contract Template (contract first, then search; ask when a constraint is missing)

> The trimmed quick-scan version lives at `math-intake/references/search-contracts.md` (the minimal contract for the novelty quick scan); this section is the authoritative copy of the contract template fields and the five-element discipline — any change to either file requires **dual-edit synchronization** to prevent copy drift.

Before initiating any search, fill it in and persist it to the SURVEY.md header (part of the `survey/` directory in the D4 skeleton):

```yaml
# SURVEY.md header · Search boundary (append-only; no retroactive rewriting)
goal_entities: <target entities/results/concepts, precisely named>
identifiers:   <acceptable identifiers: DOI / arXiv ID / zbMATH ID / MSC 2020 code>
filters:       <MSC 2020 codes + year range + keyword combinations; list every query string verbatim>
completeness:  <completeness requirement: exhaustive over one class / sampled to saturation / surveys only>
budget:        <≤10,000 records, ≤100 calls; beyond that, request user confirmation>
sources:       <list of sources actually used>
date:          <search date>
```

- Five elements (target entities / identifiers / filters / completeness / budget): **if any one is missing, ask the user; do not silently fill in defaults** (database-lookup search contract discipline).
- **Count first, then paginate and reconcile**: fetch each source's total first, then pull page by page; at the end, verify per source that "final count = counted total"; on mismatch, stop and troubleshoot (pagination dropping pages / dedup rules); never leave with an unreconciled ledger.
- **"Not found" conclusions may only be phrased as "not found within the recorded boundary"**, citing this boundary block's sources, query strings, and dates alongside (D6); expanding the search beyond the boundary = append a new boundary block, then search — do not mix in the old boundary.

## 2. Four-Tool Per-Source Division of Labor and Full Pitfall Table

| Tool | Division of labor | Key usage and pitfalls |
|---|---|---|
| arxiv-mcp-server (blazickjp) | Preprint full-text work loop: sectioned reading, citation_graph, export_citations, watch_topic | Start with `uvx arxiv-mcp-server`; **never install via npm** (an unrelated same-named package exists; upstream README warns explicitly). Query construction in §2.1. Use watch_topic for long-term topic tracking |
| paper-search-mcp (openags) | Aggregated search across 24+ sources | `uv tool install paper-search-mcp`; **the Unpaywall email must be configured**, otherwise the OA fallback chain is disabled; three-step output spec in §2.2; **partial success is a first-class citizen**: one source failing does not overturn the overall result, but failed sources and reasons must be explicitly registered into the boundary block |
| zbmath-mcp (iwaokimura) | The math-specific prior-art main line (no API key needed) | MSC structured search → `get_document` to read **expert reviews** — the primary material for judging a result's true weight. Pitfalls: parameter names defy intuition (copy from the README; do not guess); 404 requires distinguishing "no results" from "wrong endpoint/parameter"; query strings truncate around 400 characters — split long queries; the author/_search and software/_search endpoints are not wrapped — fall back to curl |
| zotero-mcp (54yyyu) | In-library prior check: query "do I already have / have I already read this" | Requires the Zotero 7+ local API; **verify coverage before asserting**: before asserting "not in the library", confirm the search surface (collections/tags/full-text index) is covered; an empty result ≠ no paper; read long libraries in segments; formula text is unreliable → page-image fallback. **Agents with shell should prefer the CLI/skill route** (measured ~98 vs 7,752 tokens per request — MCP carries the full tool schema on every request) |

Additional positioning: MathSciNet has no open MCP (subscription-based); the prior-art main line = zbMATH Open + arXiv + OpenAlex; Google Scholar easily triggers a cooldown of up to 15 minutes — not a programmatic search source, only a Tier 2 manual fallback.

### 2.1 arXiv Query Construction Tutorial (arXiv API standard syntax)

- Field prefixes: `ti:` title, `au:` author, `abs:` abstract, `co:` comments, `cat:` category (e.g., `cat:math.AG`), `all:` all fields.
- Boolean operators: `AND` / `OR` / `ANDNOT`, with parenthesized grouping; double quotes for exact phrases; join spaces in author names with underscores.
- Combined example: `cat:math.AG AND abs:"slope stability" ANDNOT abs:optimal transport`.
- Strategy: go wide first (OR to widen the surface) and watch the counts, then narrow one AND at a time; try author-name variants (hyphens, accents, abbreviations) one by one, and record every variant used into the boundary block.

### 2.2 paper-search-mcp Three-Step Output Spec

1. **Declare the surface**: first state the sources used this round, the query strings, the filter conditions, and the per-source counts.
2. **Results per source**: each entry carries a stable identifier (DOI / arXiv ID) + title + year + search date; entries lacking identifiers are demoted to "leads" and do not count as verified (D6).
3. **Reconcile the summary**: reconcile the total count against the per-source counts; explicitly list failed/timed-out sources with reasons, written into the SURVEY.md boundary block.

### 2.3 The mathlib Half (search the library before Lean proofs)

- Hard gate: ≥2 search tools and record which path worked — local existence (lean_local_search) / natural language (leansearch) / type pattern (loogle) / concept (leanfinder) / "what can close the goal" (hammer_premise).
- External search is rate-limited to 3 calls/30 seconds; prefer local (LEAN_LOOGLE_LOCAL can localize it).
- The full decision tree is in math-idea-forge's `references/prove-lane-lean.md` §1 (blueprint §3.3 split checklist). Record the path that worked into SURVEY.md.

### 2.4 zbMATH Structured Search and Citation-Graph Routing (v2.3 increment — making the §2 table's zbmath row executable)

> Counterpart-copy note (added in the v2.3 revision): the tool recipes in this section through §2.10 are the authoritative canonical copy; the quick-scan-level pointer copy is at `math-intake/references/search-contracts.md` §4 — any change to either place requires dual-edit synchronization to prevent copy drift.

> Sources: v2.3 tool operations research (2026-11-29) — fetched and parsed api.zbmath.org/v1/openapi.json + this round's live tests (command records from 2026-11-29); the official 1-line field table (fetched live from zbmath.org/help/one-line-search/); the API front page (CC-BY-SA 4.0 terms). This section upgrades the §2 table's zbmath row "parameter names defy intuition (copy from the README; do not guess)" into executable rules, without changing the row's existing conclusions.

- **Structured search parameters always URL-encode the "display name with spaces"; snake_case always 400s** (pitfall measured this round): verified working via `curl "https://api.zbmath.org/v1/document/_structured_search?Author%20name=Terence%20Tao&Year=2015-2020&results_per_page=5"` (HTTP 200, 66 entries with expert reviews); MSC prefix wildcard `?MSC=11B*&Year=2015-2020` (measured 7112 entries, codes returned per entry such as 11B65); years use ranges `Year=2002-2005`; also available `Document type=dt:j` (journals), `State=st:o` (an open version exists), `Database=db:arxiv`, `Anywhere=`. Measured failures: `year=`/`msc=`/`reference_zbmath_id=` all 400 `internal_code="endpoint=document, no parameters given"` — **the snake_case example field names in the OpenAPI description do not match the real query parameter names; the only valid parameter names are the display names with spaces** (Author name / Year / MSC / Document type / State / Database / DOI / Title / zbMATH Open document ID…).
- **Where the "count first, then paginate and reconcile" discipline lands (§1 discipline made concrete)**: read `status.nr_total_results` first (measured Tao 2015-2020 = 66), then paginate and reconcile; `page` starts at 0 and `results_per_page` defaults to 100.
- **1-line search**: `curl "https://api.zbmath.org/v1/document/_search?search_string=au%3Atao&results_per_page=5"`; official field table: ab=Review text, an=zbMATH ID, any=Anywhere, au=author, br=biography, cc=MSC, dt=type, doi, en=External ID, la=language, pu=publisher, py=year, rv=reviewer, so=source, sw=software, ti=title, ut=keywords; operators `&` (AND, default), `|` (OR), `!ab` (NOT), `abc*` (right wildcard), `"phrase"` (grouping); `cc:*35` searches only the primary MSC.
- **Citation-graph one-hop routing**: backward (whom a paper cites) goes through `GET /v1/document/<id>`'s `result.references[].zbmath.document_id` (measured Zbl 6383667 = Goldston–Pintz–Yildirim "Small gaps between primes"; all 9 references carried document_id and can hop to the next hop); **forward (who cites it) — the API parameter is defunct** — `reference_zbmath_id=6383667` measured 400, and the one-line field table has no citation field: do the forward one-hop via OpenAlex `filter=cites:<W-id>` (§2.5) or S2 `/paper/<id>/citations` (§2.6). §3's conclusion "citation graphs cover math weakly; leads only" stands; only the API landing point is replaced.
- **How to read expert reviews, and the placeholder pitfall**: from the `get_document` response take `text`+`reviewer` from `editorial_contributions[]` where `contribution_type=="review"`; **pitfall (hit in measurement): some entries have their review text replaced by the placeholder string "zbMATH Open Web Interface contents unavailable due to conflicting licenses." (measured Zbl 6700128) — review missing ≠ no review; confirm on the zbMATH web UI**.

### 2.5 OpenAlex Quick Reference and Quota Policy (v2.3 increment)

> Sources: v2.3 tool operations research live tests (2026-11-29 command records); docs.openalex.org (filter/select/cursor docs). OpenAlex is the third source of §2's "prior-art main line = zbMATH Open + arXiv + OpenAlex"; this section provides copy-paste-ready commands.

- **Search and one-hop (`mailto=` or `api_key=` lifts you into the polite pool)**: search `curl "https://api.openalex.org/works?search=<q>&per-page=3&select=id,doi,title,publication_year,cited_by_count&mailto=<email>"`; DOI direct lookup `/works/https://doi.org/<doi>`; forward one-hop `filter=cites:W4408419148` (measured 126 citing entries); backward batch resolution of references: take the `referenced_works` W-ids, then `filter=ids.openalex:W1|W2|…` (`|` is OR; measured 5/5 resolved); combined filters `filter=publication_year:2024-2026,title.search:"sumset"&per-page=200&cursor=*` (paginate via `meta.next_cursor`).
- **Write the `select=` trimmed return into the search contract's budget fine print** (fetch only the needed fields per call).
- **Version-merge dividend**: the arXiv preprint and the journal version of record are auto-merged into one W-id in OpenAlex (measured: Marton/PFR `title.search` returns only 1 entry, doi = the Annals version of record) — OpenAlex results are inherently free of preprint/version-of-record duplicates (dedup pipeline in §2.10).
- **New quota policy (per the verbatim wording of the fetched response's meta.notice on 2026-11-29)**: keyless anonymous daily budget $0.10, shared by everyone on the same IP; free key $1/day — an agent can apply in one step via `POST https://api.openalex.org/api-keys` with body `{"email":"<user email>"}` (effective after email confirmation); **the mailto parameter no longer raises the limit** — the anonymous shared pool can run dry at any time; configure a key first.

### 2.6 Semantic Scholar Quick Reference and Rate-Limit Discipline (v2.3 increment)

> Sources: v2.3 tool operations research live tests (2026-11-29 command records; the official api-docs is an SPA that cannot be text-fetched, so live responses are the basis). S2 ranks after CrossRef and before zbMATH in §3's authority order; the "citation graph is leads only" conclusion stands (§3).

- **Copy-paste-ready commands (the fields parameter controls returns)**: relevance search `GET /graph/v1/paper/search?query=sumset+entropy+pfr&limit=2&fields=title,year,citationCount` (returns total/offset/next); identifier direct lookup `paper/DOI:10.4007/annals.2009.170.819?fields=title,year,citationCount,externalIds` (ID prefixes supported: `DOI:`/`ARXIV:`/`CorpusId:`/`PMID:`/`ACL:`); citation one-hop `/paper/arXiv:2311.05762/citations?fields=title,year&limit=5`; references one-hop `/paper/{id}/references?fields=title&limit=3`, isomorphic.
- **`externalIds` is the cross-source dedup bridging field**: one call gives {DOI, ArXiv, CorpusId, MAG} — `paper/DOI:…` direct lookup yields the same work's arXiv ID; conversely `paper/ARXIV:…` gets the DOI (dedup pipeline in §2.10).
- **Rate-limit discipline (hard rule)**: the anonymous shared pool is heavily rate-limited (measured 3 of 5 calls returning 429); **always pass `fields` to trim returns, write backoff-and-retry into every call assuming a 429 may come, and configure a key first for bulk search and anonymous high-frequency use** (application entry semanticscholar.org/product/api#api-key-form; add the `x-api-key` header to calls). The bulk search token pagination mechanism was not run successfully this round; mark it unverified.

### 2.7 arXiv Batch and Optimal Work Loop (v2.3 increment)

> Sources: v2.3 tool operations research — arXiv API `id_list` live test (HTTP 200); arxiv-mcp-server README main fetched live (PyPI 0.8.2). §2.1's query construction tutorial conclusions stand; this section adds batch and work-loop recipes.

- **Batch metadata**: `curl -sL "https://export.arxiv.org/api/query?id_list=2311.05762,1509.05363&max_results=5"` returns multiple Atom records in one call (**`-sL` is required to follow redirects**).
- **arxiv-mcp-server optimal sequence (ID → outline → sections → BibTeX → topic watch)**: install `uvx arxiv-mcp-server` (**never npm/npx** — an unrelated same-named package exists, §2 table pitfall row); ① `search_papers` (query syntax as in §2.1, plus `date_from/date_to` (YYYY-MM-DD) and `sort_by=relevance|date`; defaults max_results=5/abstract_mode=snippet, the response paginates via total_results/next_start; arXiv enforces ~3s/request, on 429 wait ~60s) → ② `download_paper` (chunked at 12,000 characters, continue reading with `read_paper {paper_id, start:<next>}`, full text only with `return_full_text:true`) → ③ LaTeX source by section: `get_paper_latex` → `list_paper_latex_sections` → `get_paper_latex_section {paper_id, section_id:"3.2", max_chars:12000}` (**the authors' submitted LaTeX, formulas free of transcription damage — the main channel for close-reading math papers**, consistent with math-seminar's "LaTeX source, not PDF extraction" reading method) → ④ batch BibTeX export `export_citations` (official arXiv metadata, multiple IDs in one call; one of §3's "all-BibTeX-programmatic-export" three channels) → ⑤ long-term tracking `watch_topic` (omit categories= to keep the original filter)/`check_alerts`/`list_watches`; `citation_graph` goes through Semantic Scholar (set env `SEMANTIC_SCHOLAR_API_KEY` for stability). For old papers without HTML, use the `uv tool install "arxiv-mcp-server[pdf]"` variant.

### 2.8 paper-search-mcp CLI Discipline (v2.3 increment)

> Sources: v2.3 tool operations research — CLI tested on this machine (PyPI v0.1.4, 2026-11-29) + README main fetched live. §2.2's three-step output spec conclusions stand; this section gives commands and version-drift pitfalls.

- **Search**: `paper-search search "small gaps between primes" -s openalex,crossref,arxiv -n 2` → JSON top level `query/sources_used/source_results{per-source counts}/errors{}/total/papers[]`; papers elements carry `paper_id` (OpenAlex W-id)/`doi`/`citations`/`pdf_url`/`source`/`abstract` — **source_results/errors correspond field by field to §2.2's three-step output spec** (the machine-readable form of "partial success is a first-class citizen").
- **Version-drift pitfalls**: PyPI v0.1.4 lacks the GitHub README's `-s fast/fastest` presets and `--sort` (measured errors "No valid sources selected" and "unrecognized arguments") — **the safe practice = always pass the source list explicitly via `-s`**; for the new features install the git version `uv tool install git+https://github.com/openags/paper-search-mcp.git`.
- **The Unpaywall email must be configured** (when missing, startup warns "Unpaywall fallback will be skipped" and the OA fallback chain is disabled): write `PAPER_SEARCH_MCP_UNPAYWALL_EMAIL=<email>` into `~/.config/paper-search-mcp/.env`. OA full-text fallback chain: `paper-search download semantic DOI:<doi> -o ./downloads`; direct calls to the underlying tools: `paper-search tool search_crossref "<q>" --filter from-pub-date:2024-01-01 --sort published --order desc --max-results 2`. API key list: PAPER_SEARCH_MCP_CORE_API_KEY (recommended) / SEMANTIC_SCHOLAR_API_KEY (stabilizes rate limits) / OPENALEX_API_KEY (daily budget ×10).

### 2.9 zotero-cli Minimal Command Set and Package Name Correction (v2.3 increment)

> Sources: v2.3 tool operations research — zotero-mcp README + docs/cli.md main fetched live; **this machine has no Zotero 7+ runtime environment, so the commands below were not executed; marked as documentation-verified** (per the upstream docs' own wording). §2 table zotero row and §4 conclusions stand.

- **Package name correction**: after the upstream refactor, one package, three routes; **the PyPI package name is `zotero-mcp-server`** (`uv tool install zotero-mcp-server`); the MCP server executable is `zotero-mcp`, the in-library CLI is `zotero-cli` — wherever an install command appears in the suite body, always write zotero-mcp-server; never write `uv tool install zotero-mcp`.
- **Three routes in**: clients without a shell go through `zotero-mcp setup` (auto-configures Claude Desktop) or manually configure mcpServers `{"zotero":{"command":"zotero-mcp","env":{"ZOTERO_LOCAL":"true"}}}`; **agents with a shell go through `zotero-mcp install-skill`** (README's measured figures: MCP default 38 tools = 7,752 tokens/request resident vs the CLI skill's mere 98 tokens upfront — same-origin aligned with the §2 table's "CLI/skill first" row). Prerequisite: on Zotero 7+ enable Settings→Advanced→"Allow other applications on this computer to communicate with Zotero"; on Zotero 10+, grant write permission once via `zotero-mcp authorize-local`.
- **Minimal command set (copy-paste-ready)**: ① search `zotero-cli search "diffusion models" --limit 5 --detail keys_only`; ② key-pipeline batching `zotero-cli --json search "..." --limit 5 --detail keys_only | jq -r '.data.items[].key' | while read -r key; do zotero-cli --json get metadata "$key"; done`; ③ BibTeX: single entry `zotero-cli get metadata KEY --format bibtex`, collection batch `zotero-cli export --collection COLL01 --format bibtex` (the concrete commands for §3's programmatic export channel); ④ idempotent ingestion `zotero-cli add doi <doi> -c "Reading List"` (default `--if-exists file`; reruns converge, no duplicates); ⑤ batch tagging `zotero-cli batch --query "machine learning" --add-tags survey --limit 100`. Page-image fallback: `zotero-cli read KEY --start-page 44 --format image` (needs the `[pdf]` extra; first `zotero-cli outline KEY`, then `--find "<phrase>"` to locate); semantic index `zotero-cli db update`.

### 2.10 Cross-Source Dedup and Quality Filtering (v2.3 increment)

> Sources: v2.3 tool operations research (2026-11-29) — all data sources and fields live-tested; the dedup pipeline logic is a suite recommendation, and thresholds must be explicitly registered in the search contract's budget/completeness fields.

- **Identifier normalization keys**: strip the `https://doi.org/` prefix from DOIs and lowercase them; strip version numbers from arXiv IDs (the Atom response measurably returns `2311.05762v2`, normalized to `2311.05762`; legacy `math/0508185` is not stripped).
- **Cross-source bridging**: S2 `externalIds` gives {DOI, ArXiv, CorpusId, MAG} in one call (§2.6); OpenAlex has the arXiv preprint and the journal version of record merged into one W-id (§2.5) — OpenAlex results are inherently free of preprint/version-of-record duplicates.
- **Dedup pipeline**: take the JSON of `paper-search search "<q>" -s openalex,crossref,arxiv -n 20` → build a key per entry (normalized DOI; without a DOI, fall back to `(year + title lowercased, whitespace-stripped, first 60 characters)` as the fallback key) → for the same key keep the entry with the highest `citations` and record the rest as suppressed + reason; **§2.2 step 3 "reconcile the summary" must also list the suppressed entries (key/reason)**.
- **Quality filtering thresholds (all fields measured and usable)**: citation tiering via OpenAlex `cited_by_count` / paper-search `citations` (measured Maynard 2015 = 473) — **≥50 mainline must-read / 10–49 background / <10 register as leads only**; type filtering OpenAlex `filter=type:article`, zbMATH `Document type=dt:j`; OA availability OpenAlex `filter=open_access.is_oa:true` / paper-search `pdf_url` non-empty.
- **Boundary statement (hard rule)**: this section handles "multi-version/multi-source duplicates of the same work" and is a different matter from math-intake's quick-scan search-contracts §2 four-axis difference table (judging whether an academic precedent is a duplicate); do not conflate them — **cross-source dedup does not clear novelty**.

## 3. Citation Verification: Authority Order + Three-Tier Funnel + locator

- **Verification authority order**: execute per D6 (`notes/shared-discipline.md`) — DOI/publisher first, degrading level by level to arXiv, CrossRef, Semantic Scholar, zbMATH, and verified Zotero metadata; entries without stable identifiers never count as verified.
- **Three-tier funnel** (optional acceleration; any downgrade must disclose its tier): Tier 0 batch API verification (Crossref / OpenAlex / zbMATH batch endpoints) → Tier 1 DOI/publisher entry-by-entry verification → Tier 2 WebSearch (Google Scholar manual fallback).
- **locator anchors**: every registered citation carries "the specific claim it supports + a source anchor" (page / section number / theorem number / URL); claim strength must not exceed evidence strength (D5).
- **All-BibTeX-programmatic export**: zbMATH export / arXiv `export_citations` / zotero-better-bibtex auto export; generating citation entries from memory is forbidden (D6).
- **Where the registry lands**: the citation registry lands in `survey/` and is the sole legal source of citation-type evidence in math-paper-craft's evidence ledger (evidence_ledger) — without a registry entry, the ledger must not cite it.
- Citation graphs (Semantic Scholar, etc.) cover math more weakly than MathSciNet/zbMATH: leads only; no novelty conclusions.

## 4. Zotero Library Organization and Better BibTeX citekey Discipline (v2.2 increment — §10.2 #10)

> Sources: Zotero official collections_and_tags (collections = multi-membership playlists, tags = portable attribute axes; "Tags are portable, but collections are not"), Better BibTeX official docs (retorque.re: the default citekey formula, Keep updated auto-export, "one collection per paper"); the canonical copy of the folder taxonomy is in math-research-desk references/folder-taxonomy.md §6 (same origin as this section; any change to either place requires dual-edit synchronization to prevent copy drift).

- **Ingestion actions (per open problem)**: create one collection (subcollections split by subproblem); use tags from the unified vocabulary as the status/method axes — #to-read / #formalizable / #counterexample-source, etc.; **new tag words enter the vocabulary before use**; one item may belong to multiple problem collections at once (playlist semantics, no copies created); zotero-mcp auto-tags during collection.
- **BBT auto-export**: per-paper collection export beats whole-library export ("one collection per paper"); after checking **Keep updated**, collection/library changes re-export automatically (timing on change / on idle / paused); do not overdo auto-export.
- **citekey formula**: default `auth.lower + shorttitle(3,3) + year` (smith2020a style; conflicts always get an a/b/c suffix); a key can be pinned to any value to prevent drift; formula changes take effect only for entries added/modified afterward — regenerate existing entries via right-click Refresh. **The citation registry's citekey field always uses this formula**; math-paper-craft consumes only the BBT auto-exported references.bib and forbids hand-written entries (the landing point of D6 programmatic export, connecting to §3's "all-BibTeX-programmatic export" row).
