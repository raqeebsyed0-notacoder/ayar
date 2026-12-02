# Marqab daily log

## 2026-12-02 — SEO/AEO pass (cron)

**Audited:** 12 key routes live (curl) plus the built tree. Wrote two reusable tools:
`ops/scripts/seo_audit.py` (titles 30–65 unique, meta 110–160, single h1, canonical,
hreflang, JSON-LD validity, llms.txt/rss.xml) and `ops/scripts/link_graph.py`
(orphans, dead internal targets, tools-index coverage).

**Found**
- `/decide/call-centre/` was **orphaned**: in the sitemap, zero inbound internal links anywhere.
- hreflang: every page emits only the *other* locale alternate — no self-reference, no `x-default`.
- Title defects: `/en/` 75 chars, `/prompts/whatsapp-customer-reply-najdi/` 80, `/tools/falcon-h1-arabic/` 69, `/benchmark/` 66,
  `/methodology/` 20 ("Methodology | Marqab"), `/context/` 29; two titles double-escaped (`&amp;amp;` renders as `&amp;`).
- Meta description out of range on 6 routes (`/en/` 173, `/context/` 100, `/context/absher/` 86, `/` and `/ar/` 105, `/methodology/` 108).
- `/ar/` canonicalises to `/` yet is itself listed in the sitemap.
- Internal linking otherwise sound: 16/16 tool pages linked from `/tools/`, benchmark linked from home, 0 dead internal targets.

**Changed (one improvement):** fixed the orphan. `/decide/call-centre/` now has two contextual inbound
links — from `/benchmark/` (in the call-centre audio paragraph) and from `/tools/` ("How to read this directory").
Anchor text: "which Arabic AI for a call centre". No score, price or claim touched.

Measured: live inbound links to the decision page 0 → dist 1 on each of two hub pages. Build 102 routes,
verify 2355 links 0 errors, consistency 0 failures, bug audit 0 findings.

**Blocked:** deploy. The Vercel CLI token in `~/.local/share/com.vercel.cli/auth.json` is rejected by the API
(`invalidToken: true`); `vercel whoami` reports logged out despite a `refreshToken` present. No alternate token on
the host, and the GitHub repo has zero webhooks so a push cannot trigger a Vercel build. The change is committed
locally and will go live with the next successful publish once the token is renewed (`vercel login`).

**Deliberately skipped this run** (one improvement per run): hreflang self-reference + `x-default`, the six
out-of-range titles/descriptions, the `&amp;amp;` double-escape, and the `/ar/` canonical-vs-sitemap contradiction.
