# search-contracts — Novelty quick-scan search contract (math-intake quick-scan version)

Load when: fetching the search contract template before running a novelty quick scan (math-intake workflow step 2); re-read this file when widening the quick scan or handing off to math-seminar.

> This file is the quick-scan trim of the search contract in math-seminar's `references/search-contracts.md` §1: it contains only the minimal contract and execution discipline that intake's novelty quick scan needs; the full search rules, the per-source division of labor across the four tools with the full pitfall table, and the three-layer citation verification funnel remain in math-seminar's same-named file (the sole authoritative copy of the full version; the authority discipline matches the D4 skeleton's sole owner).
> Follow `notes/shared-discipline.md` (D1–D10) throughout; this file depends particularly on D6 (source URL + retrieval date + search boundary) and D5 (conclusion strength never exceeds evidence strength).

## 1. Quick-scan contract template (contract before search; ask when a constraint is missing)

Fill in and write to disk before running the novelty quick scan (during the quick scan it is staged together with the problem card draft; at handoff it merges into the boundary block at the head of SURVEY.md — append-only, never rewritten after the fact):

```yaml
# novelty quick scan · search boundary (append-only, never rewritten after the fact)
goal_entities: <target entities / results / concepts, precisely named>
identifiers:   <acceptable identifiers: DOI / arXiv ID / zbMATH ID / MSC 2020 codes>
filters:       <MSC 2020 codes + year range + keyword combinations; list every query string verbatim>
completeness:  <quick-scan-level completeness: e.g., "one pass over each of the two main source classes" or "sample until no new similar items appear">
budget:        <quick-scan-level budget: e.g., ≤300 records, ≤10 calls; stop once exceeded, hand the full audit to math-seminar>
sources:       <list of sources actually used>
date:          <retrieval date>
```

- The five elements (target entities / identifiers / filters / completeness / budget): **if any one is missing, ask the user — do not silently fill in defaults** (database-lookup search contract discipline, same as math-seminar §1).
- A quick-scan completeness requirement lower than a full audit is allowed, but it must be **written truthfully into the completeness field** — every later "not found" conclusion is judged against this boundary (D5/D6).
- Extending the search beyond the boundary = append a new boundary block and then search; do not mix in the old boundary.

## 2. Quick-scan execution discipline and precedent report format

- **Count first, then reconcile pagination**: for each source, fetch the total count first, then pull page by page; at the end, check per source that "final count = stated count"; on mismatch, stop and investigate — never exit with unbalanced counts.
- **"Not found" may only be stated as "not found within the recorded search boundary"**, citing the boundary block's sources, query strings, and dates at the same time (D6); never say "no one has worked on this problem".
- **"Title similarity does not constitute a duplicate; only failing to find a difference axis makes it a duplicate"**: every suspected duplicate precedent must state its difference axes, comparing at least three of the four axes —

| Difference axis | Question to ask |
|---|---|
| Problem object | Is the mathematical object/structure studied the same kind as the candidate's? |
| Quantification structure | Are quantifier order, bounds (strict/non-strict), and parameter ranges consistent? |
| Method axis | Is the paper's method in the same family as the candidate's planned method? |
| Result strength | What has been proven: a theorem / a partial result / a conjecture statement / formalization only? |

- Per-entry precedent report format: `<identifier> <title> <year> — similarity: <high/medium/low> — difference axes: <the non-overlapping axes from the table above> — source URL + retrieval date`; entries lacking a stable identifier are downgraded to "clue" and do not count as verified (D6).
- Citation graph / similarity tool output has weak mathematics coverage: clues only, no novelty conclusions (same as math-seminar §3).

## 3. Handoff boundary

- After the quick scan, move the boundary block together with the precedent report into the head of math-seminar's SURVEY.md (append-only); the full prior art audit continues under math-seminar's workflow; this skill does not rebuild the full search contract.
- If the quick scan finds a strongly similar precedent (all difference axes empty) → trigger the fatal-flaw upfront audit from SKILL.md step 6, and score the novelty dimension by citing that precedent directly (D5).

## 4. Quick-scan tool pitfalls and the OEIS pre-check (v2.3 pointer)

> Source: the v2.3 tool operations research (2026-11-29; zbMATH / paper-search / S2 / OpenAlex / OEIS all measured live during the research round). This section gives quick-scan-level pointers only; the sole authoritative body of the full recipes is math-seminar references/search-contracts.md §2.4–§2.10 (that copy is authoritative; a change in either place must be synchronized in both).

- **zbMATH structured search**: always URL-encode parameters as "display names with spaces" (`Author%20name=`/`Year=`/`MSC=`); **snake_case parameters always return 400**; read `status.nr_total_results` first, then reconcile pagination (seminar §2.4).
- **paper-search-mcp**: always pass an explicit `-s <source list>` — **version-drift pitfall: PyPI v0.1.4 lacks the upstream README's `-s fast/fastest` presets and `--sort`** (error confirmed by live testing); its JSON's `source_results/errors` is exactly the reconciliation form of this file's §1 contract sources field (seminar §2.8).
- **Semantic Scholar / OpenAlex**: anonymous S2 hits 429 often — back off and retry on calls, and configure a key first in high-frequency scenarios; OpenAlex's anonymous daily budget is a $0.10 shared pool that can be exhausted at any time, and a free key is a one-step request (`POST https://api.openalex.org/api-keys`); OpenAlex has already merged arXiv preprints with published versions under the same W-id (seminar §2.5/§2.6).
- **OEIS pre-registration check**: before registering sequence-type problems, first `curl -s "https://oeis.org/search?q=id:A<number>&fmt=json"` (known A number), then the fuzzy sequence query (`?q=1,2,5,14,42&fmt=json`, returns a JSON array); on a hit, record the Source ID as the registry entry (novelty: rule out known cases first; OEIS rate-limits — space out batch scans and prefer caching).
