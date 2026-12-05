# Sponsor prospecting on Apollo — free-credit playbook

Owner: `dialectai` (Ayar) · Last verified: 2026-12-02 · Source of truth for the growth cron.

Apollo is connected to this seat through the hosted connector (`connectors__apollo__*`). The
account is live and healthy. This file is the only allowed prospecting routine.

## The budget you must respect (read before every run)

Measured on 2026-12-02 from `connectors__apollo__VIEW_CREDIT_USAGE_STATS`:

| Item | Value |
|---|---|
| `lead_credit` | 2 used, **173 left** of 175 |
| Credit cycle | 2026-11-19 → **2026-12-19** |
| Rate limit | 600 requests/day, 200/hour, 50/minute |
| People search | **0 lead credits** (verified twice: 173 left before and after a 1,014-match search; 172 unchanged across three more searches) |
| Organization search | **1 lead credit per call** (measured 2026-12-02: 2 → 3 consumed after one call) and it returned recruiter noise |
| Enrichment / email reveal | **costs lead credits** — this is the only thing that spends |

Rules, non-negotiable:

1. Read `VIEW_CREDIT_USAGE_STATS` first. If `lead_credit.left_over` is under 20, search only — no enrichment.
2. Search is free; enrichment is not. **Maximum 15 enrichments per day** (Founder ruling 2026-12-04: 15 leads a day, spent from the free credit already on the account; the earlier 40 and 55 figures are retired). Spend them in rank order and never waste one:
   - qualify first: Arabic AI, NLU, CPaaS, enterprise AI or government AI in KSA/GCC, with a hook already written in `sponsors.csv`;
   - never enrich a company that already has a `contact_email`, is marked `contacted` or `do-not-solicit`, or appears in `data/apollo-prospects.json` with an address;
   - one enrichment per target company per day, never a second attempt on a person who returned no email;
   - stop at 20 credits remaining — below that, search only and say why;
   - record the credit delta before and after, and require it to equal the number of addresses actually written.
3. After the run, read the stats again and record `consumed_after - consumed_before` in the run log.
4. Never upgrade the plan, never buy credits, never start an Apollo sequence (sequences send and bill). A paid Apollo motion is a Founder decision.
4b. Do not use organization search to discover accounts: it costs a lead credit and a keyword like `enterprise AI` returned 17,479 rows that were mostly recruitment firms. Discover accounts by domain with people search instead (Pass A below), which is free.
5. Never invent a name, email, or title. Apollo returns obfuscated last names and no email at search time — record exactly what comes back and mark the field empty until a recorded enrichment fills it.

## Who a Ayar sponsor is

- Sells AI into Saudi Arabia or the Gulf: model providers, Arabic AI SaaS, local integrators, AI infrastructure with a GCC desk.
- **Or carries the dialect gap every day** (Founder ruling 2026-12-04): fintech and banking, e-commerce and retail, telecom, HR and workforce, digital government and smart services, cloud and sovereign infrastructure, healthcare. These buy visibility rather than a model, and they are ranked after the AI vendors only where fit is equal. Priority order: fintech and banking first, then e-commerce and retail, because their live workloads are the prompts Ayar publishes (WhatsApp Najdi replies, Absher-style letters, Qiwa questions). The tiered list lives in `ops/reports/priority-targets-2026-12-04.md`.
- Natural placement by industry: fintech gets newsletter primary plus prompt page footers; e-commerce gets prompt library footers and directory featured; telecom gets newsletter and benchmark sidebar; HR gets prompt pages and context guide; government gets benchmark sidebar and newsletter; cloud gets directory featured plus newsletter; healthcare gets context guide and secondary newsletter.
- Never a company Ayar scores: sponsored placements are labelled and excluded from rankings. Government bodies and regulators are do-not-solicit.
- Has a marketing budget and a reason to be seen by practitioners choosing Arabic-capable models.
- Fits one of the six ticker tiers in `data/sponsors.json`: directory 500, prompts 500, newsletter primary 750, newsletter secondary 500, context 600, benchmark 750 (SAR/month).

## The pass ladder (measured yields, 2026-12-02)

Run the passes in this order and stop when the run has 3 qualified companies. Yields below are
real, from this account — do not re-learn them at the cost of credits.

### Pass A — named accounts (free, best yield) — run every time
- Tool: `connectors__apollo__PEOPLE_SEARCH` with `q_organization_domains`.
- Domains: `humain.com`, `mozn.ai`, `elm.sa`, `unifonic.com`, `sirar.sa`, `sdaia.gov.sa`, plus any new
  GCC AI vendor found on the site's tool list or in `data/tools.json`.
- `person_titles: ["marketing","growth","communications","developer relations"]`,
  `person_seniorities: ["founder","c_suite","director","vp"]`, `per_page: 10`.
- Measured: **12 decision-makers** across HUMAIN (CMO, VP Growth), MOZN (CMO), Elm (VP Marketing,
  Marketing Director), Unifonic (Director Product Marketing), SDAIA (CMO, comms directors).
  **0 lead credits.**
- This is the enterprise layer — the accounts that can actually buy a SAR 500–750 placement.

### Pass B — GCC AI long tail (free) — only if Pass A yields fewer than 3
- `q_keywords: "AI"`, `person_titles: ["head of marketing","marketing director","head of growth","co-founder","founder"]`,
  `person_locations: ["Saudi Arabia","United Arab Emirates"]`, seniorities founder/c_suite/director/vp, `per_page: 10`.
- Measured: **1,014 matches**, mostly small AI studios (Colabz AI Studio, ZORY AI, Sahl AI, HashQ AI,
  Capx AI, Shattara AI, SALTZ AI, AI ProPixel, Maddy AI Labs, AI Policing AI). **0 lead credits.**
- Treat these as directory-tier prospects, not benchmark sponsors.

### Pass C — Arabic keyword (free, do not use alone)
- `q_keywords: "Arabic"` with the same titles returned **1 result** (Abu Dhabi Arabic Language Centre).
  Keyword AND title filters over-narrow; keep it only as a tie-breaker inside Pass A/B domains.

### Then
1. **Qualify** — keep a company only if it sells AI into KSA/GCC and a sponsored listing reaches its buyer. Drop agencies, recruiters, and anything already in `ops/reports/sponsors.csv`.
2. **Enrich sparingly** — `connectors__apollo__PEOPLE_ENRICHMENT` for at most 5 kept contacts, using the Apollo person id. Only a successful enrichment may fill `contact_email`.
3. **Draft** — 60-word email per qualified contact using the template in `ops/RUNBOOK.md`. No send without a recorded sender.
4. **Record** — append to `ops/reports/sponsors.csv` with: company, domain (from enrichment, else blank), segment, country, why_ayar_matters_to_them, hook, target_role, name, role, `source_url: https://app.apollo.io/#/people/<id>`, status `apollo-sourced`, contact_email (blank unless enriched), send_status `not sent`.
5. **Report** — companies found, contacts qualified, credits spent this run, credits left, next action. Eight lines maximum.

## Enrichment yield and the never-solicit list (measured 2026-12-02)

Five enrichments cost 5 lead credits (172 → 167) and returned:

| Contact | Company | Email | Apollo status |
|---|---|---|---|
| Carl Robertson, CMO | MOZN | carl@mozn.sa | verified |
| Kareem Yassin, Director Product Marketing | Unifonic | kyassin@unifonic.com | verified |
| Salman Albarrak, VP Marketing | Elm | salbarrak@elm.sa | extrapolated (0.67, catchall) — confirm before sending |
| Abeer Qadi, CMO | HUMAIN | — | unavailable; LinkedIn only |
| Abdullah Almansour, CMO | SDAIA | — | unavailable |

So expect roughly **2 verified emails per 5 enrichments**. Enrich only contacts you will actually draft to,
and never re-enrich a person already recorded in `data/apollo-prospects.json`.

Never solicit, ever:

- **SDAIA** — government authority, regulator-adjacent. Marked `do-not-solicit` in `ops/reports/sponsors.csv`.
- Any ministry, government body, or state-owned entity that regulates or supervises Ayar's readers.
- Any company Ayar already scores — a sponsor never touches its own ranking.

## What routes to the Founder instead of acting

- Buying credits, upgrading Apollo, or turning on any Apollo sequence.
- Any real payment, invoice, or sponsor contract.
- Any claim about a company that Apollo does not return (revenue, headcount, plans).

## Baseline evidence (2026-12-02)

- Pass A (named domains) → 12 enterprise decision-makers, 0 credits.
- Pass B (AI keyword, GCC, marketing titles) → 1,014 matches, 10 previewed, 0 credits.
- Pass C (Arabic keyword) → 1 match, 0 credits.
- Organization search (`enterprise AI`, 51–1000 employees, KSA/UAE) → 17,479 rows, recruiter-heavy, **1 credit**.
- Credit ledger across all four passes: 173 → **172 left** of 175 (one org-search call). Raw runs in `data/apollo-prospects.json`.


- Search "AI" + KSA/UAE + founder/c-suite/director/vp + marketing titles → `total_entries: 1014`, 10 previewed, 0 lead credits consumed.
- Example returned rows: Colabz AI Studio (Co-Founder & Marketing Director), ZORY AI (Co-Founder), Sahl AI (Co-Founder), HashQ AI (Co-Founder), Capx AI (Co-Founder), AI ProPixel (Marketing Director), Shattara AI (Co-Founder), SALTZ AI (Co-Founder), Maddy AI Labs (Marketing Director), AI Policing AI (Founder).

## Hard rules (added after a real failure)

1. **Never guess a personal address.** `carl@mozn.sa` was attempted from a name pattern and bounced with
   429. A role address published on the company's own site is the only acceptable fallback; a guessed
   `firstname@` is never sent, not even as a test.
2. **Read the price, do not remember it.** Every draft quotes the founding structure from the live
   `/sponsor/` page: 40% off list, first three sponsors, three-month commitment, per placement.
   A number that is not on that page does not go in an email.
3. **One sender.** `ops/mail.py` from `raqeeb@euphoriaexperiences.com` (Proton Bridge) is the only
   path. The one-new-cold-email-per-day cap holds; a delivery error or bounce means stop and queue,
   never retry in a loop.
