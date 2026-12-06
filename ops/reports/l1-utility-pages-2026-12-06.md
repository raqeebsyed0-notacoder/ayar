# L1 utility pages restored — 2026-12-06

## Problem

After the L1 inversion (Arabic canonical at root, English reduced to 7 pages
under `/en/`), `/submit/`, `/corrections/` and `/sponsor/one-pager/` were
linked from built tool/sponsor pages but no HTML existed in `dist` (a11y
audit listed them MISSING). Those routes are trust/rate-card surface, so
they are restored here as Arabic pages at root.

## Change

`site/build.py` only (no `style.css` change needed — existing `crumbs`,
`note`, `tablewrap`, `btn` classes reused):

- `build_ar_static_pages()` now also returns `submit`, `corrections`, and
  `sponsor/one-pager`. The existing `main()` loop writes each to
  `<slug>/index.html` and appends `/<slug>/` to `routes`, so all three are
  in `sitemap.xml` automatically. No `/en/` duplication (verified: no
  `dist/en/submit`, `dist/en/corrections`, `dist/en/sponsor/one-pager`).
- All three use `layout(..., lang="ar")` (→ `lang="ar" dir="rtl"`),
  root canonical URLs, visible crumbs plus `BreadcrumbList` schema.

### `/submit/`

Arabic rendering of `content/pages.py` `PAGES['submit']`: the five vendor
requirements (what it is / licence and access / data residency / price with
unit / evidence with methodology and date), own dialect-pack re-run and
"queued, never straight to a score", test-pair instructions, correction
invitation, and the three refusals (no evidence-free score incl. for a
sponsor; no softening a verdict; no marketing-only listings).

Contact is a `mailto:` to `FOUNDER_EMAIL` (no form backend, no invented
inbox — `submit@ayar.vercel.app` from the English source is not used).
Subjects: `TOOL: <name>`, `FIX: <page url>`, `TEST: <tool name>` (mailto
href `?subject=TEST:%20%3Ctool%20name%3E`), `SPONSOR` with a link to
`/sponsor/`.

### `/corrections/`

Policy from `PAGES['corrections']`: corrections are published with date and
what changed, no silent edits; what gets corrected (wrong numbers/prices/
licences/access, withdrawn models, wrong source dates or benchmark
attributions, unsupported evidence states); if a correction cannot be
verified it is said on the page; factual errors are corrected, verdicts
are not softened. Links to `/submit/`.

Dated log states honestly: «لا توجد تصحيحات منشورة بعد» ("no published
corrections yet"). No dated entries were invented or transplanted into
this Arabic log in this change.

### `/sponsor/one-pager/`

Arabic rendering of `PAGES['sponsor/one-pager']`: what Ayar is, the
40–55% Saudi-dialect finding, who reads it, and the founding rate —
`SAR 500` per month stated first for the run-of-site placement, with the
per-placement table SAR 500/500/750/500/600/750 per month (quarterly
figures alongside), each placement sold separately (no bundle offered, no
minimum, monthly on request at the same monthly rate). What money cannot
buy: no score, badge, rank, favourable verdict, or benchmark place;
sponsored content is labelled and excluded from scores/the benchmark, the
index file and the JSON API. Contact is a `mailto:` to `FOUNDER_EMAIL`
with subject `SPONSOR`, plus a link to `/sponsor/`.

## Verification (all run locally, 2026-12-06)

- `python3 site/build.py` → exit 0:
  `built 92 routes, 40 tools, 17 prompts -> /opt/data/repos/ayar/dist`
- Files exist: `dist/submit/index.html`,
  `dist/corrections/index.html`, `dist/sponsor/one-pager/index.html`.
  Each has `lang="ar"`, `dir="rtl"`, root canonical, visible crumbs and
  `BreadcrumbList` schema; all three routes are in `dist/sitemap.xml`;
  no `/en/` copies exist.
- Local HTTP check (ephemeral localhost server over `dist/`):
  `GET /submit/ 200`, `GET /corrections/ 200`,
  `GET /sponsor/one-pager/ 200`.
- Content checks: submit page has the `TEST:` mailto to `FOUNDER_EMAIL`
  and no `submit@ayar…` address and no form; corrections page links to
  `/submit/` and states no published corrections yet; one-pager contains
  `SAR 500`, `run-of-site`, labelled/excluded wording and the `SPONSOR`
  mailto, and contains no bundle total.
- No internal link to `/submit/`, `/corrections/` or
  `/sponsor/one-pager/` is broken (targeted scan: none).
- `python3 ops/verify.py` → `pages=93 links_checked=2001 errors=0
  warnings=0` / `PASS`, exit 0.
- `python3 ops/audit_consistency.py` → `== 0 failures ==`, exit 0
  (all sections PASS, incl. lang/dir, hreflang, English set exactly 7,
  2001 internal links resolve).

No deploy, no git commit, no cron change. `data/tools.json`,
`ops/` scripts (other than this report), `vercel.json` and other pages
were not edited by this task.
