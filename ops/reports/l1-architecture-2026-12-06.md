# L1 architecture — Arabic at root (2026-12-06)

Status: complete. Arabic is canonical at root paths; `/ar/*` is no longer generated and is 301-aliased in `vercel.json`; English is exactly 7 pages.

## English set (complete — nothing else under `/en/`)

1. `/en/` — home
2. `/en/tools/` — tools index (entry to the Arabic directory)
3. `/en/use-cases/`
4. `/en/guides/`
5. `/en/careers/`
6. `/en/local/`
7. `/en/methodology/`

Source of truth: `EN_PAGES` in `site/build.py`; mirrored in `ops/audit_consistency.py` §11, which fails if the built `/en/` set differs.

## What changed

- Arabic builders moved from `/ar/*` to root: home `/`, tools `/tools/` + records, prompts `/prompts/` + records, benchmark `/benchmark/`, context guides, methodology, about, sponsor, newsletter (all existing Arabic builders reused; only URL prefixes changed).
- Five Arabic hubs: `/tools/`, `/use-cases/`, `/guides/`, `/careers/`, `/local/`. The last four are new with short honest intros and no invented record counts (`/use-cases/` and `/careers/` state plainly that no section record pages are published yet and link only to real pages).
- Two new guide records under the guides hub so the job links are real: `/guides/transfer-sponsorship/`, `/guides/salary-gosi/`. First city page: `/local/riyadh/`.
- Arabic nav, in order: أدوات (`/tools/`)، حالات الاستخدام (`/use-cases/`)، أدلة (`/guides/`)، المسارات المهنية (`/careers/`)، المدن (`/local/`). English nav: Tools, Use cases, Guides, Careers, Cities (all `/en/...`).
- Arabic home job block `ابدأ من مهمتك` with five real links: خطاب أبشر `/context/absher/`, بند قوى `/context/qiwa/`, نقل الكفالة `/guides/transfer-sponsorship/`, الراتب وGOSI `/guides/salary-gosi/`, صفحة الرياض `/local/riyadh/`.
- Breadcrumbs (visible `.crumbs` + `BreadcrumbList` schema) on the five hubs, the new guide/city pages, and record pages (tools, prompts — pre-existing, now at root).
- `vercel.json`: added `"/ar" -> "/"` and `"/ar/:path*" -> "/:path*"` (both `permanent: true`), ahead of existing redirects (all preserved). Two legacy entries were retargeted because the new architecture supersedes them: `/en/tools` -> `/en/tools/` (was `/tools/`; `/en/tools/` is now a real English page) and `/ar/context` -> `/context/` (was `/ar/context/`).
- hreflang: Arabic pages emit `ar` (self) + `x-default` (self) only — no English alternate. The 7 English pages emit `en` (self) + `ar` (Arabic counterpart) + `x-default` (counterpart). Sitemap and canonicals use root Arabic paths; no `/ar/` URLs anywhere in `dist/`.
- Lab runs (`/lab/...`) and newsletter issue 001 are retained at root rendered with `lang="ar"` layout (raw probe data unchanged); their English-only counterparts are not generated. English record pages (tools, prompts, benchmark, context, about, sponsor, etc.) are no longer generated — Arabic root pages replace them; `/en/` holds only the 7 pages above.
- `ops/audit_consistency.py` updated to the new canonical rules: `is_ar` = root except `/en/`; §10 enforces the hreflang rules above; §11 enforces the exact 7-page English set, no `/ar/` in dist, the five hubs with breadcrumbs, Arabic nav order, and the job block. `ops/verify.py` unchanged and passing.

## Verification (commands, exit codes)

- `python3 site/build.py` — exit 0 — `built 89 routes, 40 tools, 17 prompts` (tool count reflects the tools lane's `data/tools.json`; this lane did not edit it). `dist` HTML pages = 90 including `404.html`.
- `python3 ops/verify.py` — exit 0 — `pages=90 links_checked=1948 errors=0 warnings=0` / PASS.
- `python3 ops/audit_consistency.py` — exit 0 — `== 0 failures ==` (Arabic-leakage Latin-string report is a WARN in both old and new audit, not a failure).
- `sha256sum dist/index.html` before/after `python3 site/build.py --dry-run --limit 10` — exit 0, hashes match (`8df9e918…06fa4`), dry run printed `dry-run: 10 HTML routes` (10 HTML in `.dryrun`, cleaned up after).
- `find dist/en -name '*.html' | wc -l` → 7. `find dist/ar -name '*.html'` → 0 (no `dist/ar`).
- Arabic nav labels grepped in built `dist/index.html` in order; English nav likewise.
- `grep -r 'href="/ar/' dist` → 0. `grep -c '/ar/' dist/sitemap.xml` → 0.
- `python3 -m json.tool vercel.json` — exit 0; both `/ar` redirects present at lines 40 and 45.

## Files changed by this lane

- `site/build.py`
- `site/static/style.css` (job-entry + breadcrumb wrap rules)
- `vercel.json`
- `ops/audit_consistency.py`
- `ops/reports/l1-architecture-2026-12-06.md` (this file)

Not edited: `content/pages.py` (no change needed — English `PAGES` are no longer generated except methodology, which `/en/methodology/` reads), `data/tools.json`, `ops/verify.py`, `ops/scripts/a11y*`, `ops/orphan_check.py`.

## Blockers

None.
