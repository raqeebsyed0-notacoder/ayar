# Marqab — دليل مرقب

An Arabic-first, independently sourced field guide to AI tools in Saudi and Gulf Arabic. Marqab combines a searchable tool directory, dialect and context benchmark, practical prompt library, Saudi-context guides, and a weekly newsletter. The visual language is an editorial field notebook: a custom watchtower mark, paper-and-ink palette, evidence-first rows, and Noto Kufi Arabic.

**Live site:** <https://marqab-orpin.vercel.app>  
**GitHub:** <https://github.com/raqeebsyed0-notacoder/marqab>  
**Newsletter signup:** <https://raqeebs-newsletter.beehiiv.com/subscribe>

## Trust rules

- A numeric score needs a cited source or an archived test run; otherwise it stays blank/untested.
- A model run is not a score until the probe rubric has been applied; native Saudi/Gulf review is required for dialect authenticity.
- Paid placements are labelled and never change scores, ordering, or benchmark conclusions.
- Saudi regulations and employment matters are presented as context, not legal advice; verify against primary sources.

## Build and release

```bash
python3 site/build.py
python3 ops/verify.py
./ops/publish.sh
```

The release script builds the static site, blocks on the link/meta/schema/sitemap QA gate, deploys `dist/` to Vercel, and checks public URLs. It requires authenticated `vercel` CLI access. `dist/` is generated and git-ignored.

## Project map

- `data/tools.json` — tool directory and sourced claims
- `data/prompts.json` — prompt library
- `data/probes.json` — diagnostic benchmark pack and rubric
- `data/lab_runs/` — raw, dated model outputs and limitations
- `site/build.py` — zero-framework static generator
- `site/static/` — design system, favicon, and social preview artwork
- `content/pages.py` — editorial pages and newsletter issue content
- `ops/` — QA, scans, benchmark runner, reports, outreach tracking, release workflow
- `ops/RUNBOOK.md` — daily/weekly/monthly maintenance and escalation rules

## Site structure

Arabic is the primary landing experience at `/`; English is at `/en/`. Main sections include `/tools/`, `/prompts/`, `/benchmark/`, `/context/`, `/newsletter/`, `/sponsor/`, and their Arabic equivalents under `/ar/`. Tool and prompt details have individual pages. `/llms.txt`, `/llms-full.txt`, RSS, sitemap, and JSON data endpoints support search engines and AI retrieval.

The current directory contains 15 tools and the prompt library contains 17 prompts. Benchmark entries remain explicitly sourced, laboratory-recorded, or queued; untested tools have no inferred scores.
