# Maintaining

The runbook for this repository: document index, research workflow, site workflow, and commands.

## Documents

- [`verification_design.md`](verification_design.md): principles for building agent workflows that verify work through executable external signals rather than self-review.
- [`ai-design-patterns/`](ai-design-patterns/): GoF-inspired pattern catalog for reusable agentic software patterns.
- [`verificationdesign/`](verificationdesign/): Astro static site for publishing verification design principles and pattern cards at `verificationdesign.com`.

## Local Structure

- `research/synthesis.md`: append-only evidence holding area organized by claim, pending maintainer fold.
- `research/reviewed/`: reviewed source notes used before updating the canonical doc.
- `ai-design-patterns/cards/`: AI design pattern cards.
- `ai-design-patterns/scripts/lint_patterns.py`: pattern-card linter driven by `ai-design-patterns/constitution.json`.
- `verificationdesign/src/`: Astro source for the public website.
- `verificationdesign/src/content/loaders/cardsLoader.mjs`: site content loader that reads cards from `ai-design-patterns/cards/`.
- `verificationdesign/scripts/verify-site.sh`: local site verification wrapper.
- `research/scouts/`: arXiv scout query config; raw scout outputs stay local and untracked.
- `research/triage/`: first-pass candidate summaries and relevance judgments.
- `research/link-confirmations.txt`: manual confirmations for valid links that block automated checks.
- `research_tools/`: the tested, stdlib-only package behind the research pipeline; run as `python3 -m research_tools <verify|scout|digest>`. `verify` runs mechanical checks. `scout` performs arXiv OAI-PMH discovery, retrieval only. `digest` produces a compact reading digest from triage notes.
- `research/scouts/config.json`: the project profile for all topic-specific data: arXiv categories, keyword groups, anchor phrases, expand-on seeds, principle titles, canonical doc paths, and digest heuristics. The package code carries no topic text.
- `tests/`: unittest suite with captured fixtures; run with `make test`, also run by `make verify-local` and CI.

## Research Workflow

1. Scout mechanically in `research/scouts/` when looking broadly.
2. Triage promising candidates in `research/triage/` using paraphrase and first-pass judgment.
3. Review a new source in `research/reviewed/` before updating the canonical doc.
4. File new evidence under a claim in `research/synthesis.md`; fold into `verification_design.md` only under the fold-in bar.
5. Keep inline citations and the References table balanced.
6. Run `python3 -m research_tools verify`. Link liveness is required for source updates. By default it covers the canonical docs, README, AGENTS, synthesis, and reviewed notes. Use `--include-triage-links` to check triage links.
7. Treat substantive characterization as a human review item, not a mechanically verified fact.

If a publisher blocks automated link checks but the link is manually confirmed valid, record it in `research/link-confirmations.txt`.

For `ai-design-patterns/`, run the local pattern linter when editing cards. It is expected to fail on cards that have not yet been migrated to the current schema.

## Research tools package

The stdlib-only package requires Python 3.11 or later. Its commands are:

- `python3 -m research_tools verify` runs mechanical checks. Its default link scope covers the canonical docs, README, AGENTS, synthesis, and reviewed notes. `--skip-links` omits network checks. `--base-ref` selects the append-only comparison base.
- arXiv abs and pdf links use one OAI-PMH GetRecord request per distinct id, with at least 10 seconds between requests and progress on stderr. The 2026-12-02 default scope excludes triage because its roughly 3,400 previously harvested ids would take over nine hours to recheck. The link liveness result reports excluded triage and scout file counts.
- `python3 -m research_tools scout`: arXiv OAI-PMH retrieval; `--dry-run` prints requests, `--days` or `--start-date` / `--end-date` sets the window, and `--categories` / `--groups` selects profile keys. `--max-per-category` caps matched records, `--outdir` / `--outfile` selects output, and `--ledger` enables optional ID deduplication.
- `python3 -m research_tools digest`: reading digest from triage notes; `--input` accepts one or more notes, `--outfile` selects output, `--decision` filters candidates, `--max-items` limits the queue, and `--source-label` names the inputs.

`research/scouts/config.json` is the shared project profile. Add a topic term to the appropriate `keyword_groups`, `anchor_phrases`, or `expand_on` entry in config; no code edit is needed. Verify, scout and digest all accept `--profile`; scout also accepts `--config` as an alias.

`make test` runs the unittest suite; `make verify-local` and CI also run it. Fixtures are captured artifacts with provenance recorded in `tests/fixtures/README.md`; synthetic envelopes are labeled.

`local/prototypes/` holds the unversioned rank and triage-scout prototypes.

## Website Workflow

`verificationdesign/` is the publishable website for this research layer. The site reads pattern cards directly from `ai-design-patterns/cards/`; do not fork or hand-copy card prose into the site.

Use `npm run dev` inside `verificationdesign/` for local UX work. Use browser automation, screenshots, and accessibility checks for UI changes when available. Treat visual approval by the model as insufficient; verify layout, navigation, and accessibility through external signals.

Agent-readable markdown twins, `llms.txt`, `llms-full.txt`, and `catalog.json` are generated into `verificationdesign/dist/` after the Astro build. Run `npm run build:twins` to generate them and `npm run check:twins` to verify them. These artifacts are derived from `verification_design.md`, the pattern-card sources, the catalog-list sidecar, and site metadata: never hand-edit them. Catalog lists use card bullets where present. For prose sections, the generator derives the first `Use When` condition and reads hash-bound `Do Not Use When` and `Observable Signal` lists from `ai-design-patterns/catalog-lists.json`. `verificationdesign/src/lib/failure-map.mjs` is the single source for failure routing in the HTML page and generated artifacts. The development server does not serve generated artifacts; they are available only after the post-build generator runs. After deployment, run `npm run smoke:live` to check the live edge. Run `npm run measure:cards` against a running preview after any change to `CategoryGrid.astro` or the card CSS; optional screenshots belong in the gitignored `verificationdesign/local/` directory.

Before site work is considered done, run:

1. `npm run build`
2. `npm run check`
3. `npm run lint:cards`
4. `npm run a11y` when a browser can launch in the local environment

Deployment target is Cloudflare Pages with root directory `verificationdesign`, build command `npm run build`, and output directory `dist`.

## Skills package

`skills/` contains self-contained verification-design and verification-audit Agent
Skills, each with a packaged catalog, scripts and references; repo-side fixtures
exercise validation, routing and rendering. Python 3.11 or later is required.
Install and invocation details are in [skills/README.md](skills/README.md).

Re-pin as a deliberate release: tag the chosen corpus commit with `corpus/vX.Y.Z`.
At that commit, run `GITHUB_SHA=<pin> node scripts/build-md-twins.mjs` from
`verificationdesign/` after the site build. Copy the emitted `dist/catalog.json`
byte for byte into both skills. Update the five metadata fields in both SKILL.md
files: version, corpus-revision, corpus-tag, catalog-sha256 and principles-sha256.
The catalog hash is over file bytes; source hashes normalize UTF-8 CRLF to LF,
strip trailing newlines and append exactly one LF. Bump the skills version (at least
minor for a re-pin), refresh affected records and expected outputs, update CHANGELOG,
and tag the reviewed skills release with `skills/vX.Y.Z`. The maintainer owns tags
and release decisions.

### Skills release checklist

1. Bump `version` in both SKILL.md files together and add the CHANGELOG entry, `## skills/vX.Y.Z (date)`.
2. Run `make verify`, including link liveness and `check_skills.py --links`; all checks must pass.
3. Commit the release candidate; do not push it yet.
4. Run blind host tests on the frozen packages of that commit, on both hosts with all fixtures. Record host versions, outputs and results in the host-tests note; add the blind-test paragraph to CHANGELOG and the blind-test sentence to README. A patch release with no judgment change may skip the rerun only if its CHANGELOG entry explicitly records no blind rerun (v1.3.0 and v1.5.1 precedent).
5. The maintainer adjudicates the blind results.
6. Commit the receipts, then have the maintainer create the annotated tag `skills/vX.Y.Z` on that release commit (v1.4.0 and v1.6.0 precedent). For a re-pin, tag `corpus/vX.Y.Z` first, as described above.
7. Rerun `python3 skills/check_skills.py`; the release tag check must report no warning.
8. On the maintainer's instruction, push the commit and tag together: `git push --atomic origin main skills/vX.Y.Z`, adding `corpus/vX.Y.Z` to the same push for a re-pin.
9. Confirm the CI run for that push is green.

Run `python3 skills/check_skills.py` for hermetic pin, fixture and loopback HTTP
tests; `--links` adds live URL and source-hash checks, and `--skills-ref` invokes the
pinned reference validator using uvx on a temporary copy with only the top-level
invocation flag removed. The last two checks require network and run locally, not
in CI. `make skills` and `make verify-local` run the hermetic checker; `make verify`
also runs live checks. A sandbox that refuses a loopback bind cannot pass the
retrieval tests; run them on the maintainer's host and report the failure explicitly.

## Commands

- `make help`: list top-level repo commands.
- `make check`: run full repo verification and full website verification.
- `make verify-local`: run repo mechanical checks without network link liveness.
- `make site`: run the website build, Astro check, card lint, and accessibility smoke check.
- `python3 -m research_tools verify`: run local mechanical checks.
- `python3 -m research_tools verify --include-scout-links` also checks links in scout artifacts.
- `python3 -m research_tools verify --include-triage-links` also checks links in Markdown files under `research/triage/`, including digests.
- `python3 -m research_tools scout --dry-run`: print planned arXiv OAI-PMH requests.
- `python3 -m research_tools scout --start-date 2026-05-30 --end-date 2026-06-02`: run an exact arXiv scout window.
- `python3 -m research_tools digest --input research/triage/2026-08-15-scout-allocation.md --outfile research/triage/digests/2026-08-15-scout-allocation-digest.md`: compact a triage note into a reading queue. Digests under `research/triage/digests/` are generated by this command.
- `python3 ai-design-patterns/scripts/lint_patterns.py`: lint migrated AI design pattern cards.
- `cd verificationdesign && npm run dev`: run the website locally.
- `cd verificationdesign && npm run build:twins`: generate markdown twins and agent discovery files after an Astro build.
- `cd verificationdesign && npm run check:twins`: independently verify generated markdown twins and discovery files.
- `cd verificationdesign && npm run verify`: build, type-check, lint cards, and run the accessibility smoke check.

`python3 -m research_tools scout` harvests arXiv via the OAI-PMH `ListRecords` interface serially with a fixed 10 second delay between requests, stops immediately on `429`, backs off on `503`, timeouts and dropped connections (Retry-After honored up to 300 seconds), caps raw OAI pages per category, marks a category whose read stopped at `--max-per-category`, and exits non-zero rather than writing partial scout output after a request failure. Requests are sent in a curl-shaped form (explicit TLS context with ALPN http/1.1, `Accept: */*`, no automatic identity encoding) because the arXiv edge answered HTTP 406 to the stdlib default request shape when the window ended within about two days of today; `tests/test_arxiv_oai.py` pins that shape. OAI-PMH windows track metadata datestamps, not original submission dates; per-entry Created, Updated, and OAI datestamp fields let triage tell new submissions, re-versions, and metadata corrections apart.

## UX Verification Loop

For website UX work, use a design input as the acceptance contract. The intended loop is:

1. Start the site with `make site-dev`.
2. Use Playwright MCP, when available, to open the running site.
3. Capture desktop and mobile screenshots for the changed surfaces.
4. Mechanically compare the running page against the design input: layout, navigation, text overflow, interaction states, and accessibility-visible labels.
5. Apply focused fixes, then repeat the browser checks.
6. Stop when the requested task is done, or when all tasks in the design input are satisfied.

After the browser loop, run `make site` if the environment can launch a browser for `pa11y-ci`; otherwise run `make site-build site-check site-lint-cards` and report the skipped accessibility step.
