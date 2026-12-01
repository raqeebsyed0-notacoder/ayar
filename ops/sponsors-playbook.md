# Sponsor prospecting on Apollo — free-credit playbook

Owner: `dialectai` (Marqab) · Last verified: 2026-12-02 · Source of truth for the growth cron.

Apollo is connected to this seat through the hosted connector (`connectors__apollo__*`). The
account is live and healthy. This file is the only allowed prospecting routine.

## The budget you must respect (read before every run)

Measured on 2026-12-02 from `connectors__apollo__VIEW_CREDIT_USAGE_STATS`:

| Item | Value |
|---|---|
| `lead_credit` | 2 used, **173 left** of 175 |
| Credit cycle | 2026-11-19 → **2026-12-19** |
| Rate limit | 600 requests/day, 200/hour, 50/minute |
| People search | **0 lead credits** (verified: 173 left before and after a 1,014-match search) |
| Enrichment / email reveal | **costs lead credits** — this is the only thing that spends |

Rules, non-negotiable:

1. Read `VIEW_CREDIT_USAGE_STATS` first. If `lead_credit.left_over` is under 20, search only — no enrichment.
2. Search is free; enrichment is not. **Maximum 5 enrichments per run**, and only for companies that pass the fit test.
3. After the run, read the stats again and record `consumed_after - consumed_before` in the run log.
4. Never upgrade the plan, never buy credits, never start an Apollo sequence (sequences send and bill). A paid Apollo motion is a Founder decision.
5. Never invent a name, email, or title. Apollo returns obfuscated last names and no email at search time — record exactly what comes back and mark the field empty until a recorded enrichment fills it.

## Who a Marqab sponsor is

- Sells AI into Saudi Arabia or the Gulf: model providers, Arabic AI SaaS, local integrators, AI infrastructure with a GCC desk.
- Has a marketing budget and a reason to be seen by practitioners choosing Arabic-capable models.
- Fits one of the six ticker tiers in `data/sponsors.json`: directory 500, prompts 500, newsletter primary 750, newsletter secondary 500, context 600, benchmark 750 (SAR/month).
- Never a company Marqab scores: sponsored placements are labelled and excluded from rankings.

## The run (one pass)

1. **Search** — `connectors__apollo__PEOPLE_SEARCH`
   - `person_titles: ["head of marketing","marketing director","head of growth","co-founder","founder"]`
   - `person_locations: ["Saudi Arabia","United Arab Emirates"]`
   - `person_seniorities: ["founder","c_suite","director","vp"]`
   - `q_keywords: "AI"` (refine with `"Arabic"`, `"LLM"`, `"enterprise AI"` on later runs)
   - `per_page: 10`, then page through only as far as you need. Write every returned record into
     `data/apollo-prospects.json` under `runs[]` with the filters used and `total_entries`.
2. **Qualify** — keep a company only if it sells AI into KSA/GCC and a sponsored listing would reach its buyer. Drop agencies, recruiters, and anything already in `ops/reports/sponsors.csv`.
3. **Enrich sparingly** — `connectors__apollo__PEOPLE_ENRICHMENT` for at most 5 kept contacts, using the Apollo person id. Only a successful enrichment may fill `contact_email`.
4. **Draft** — 60-word email per qualified contact using the template in `ops/RUNBOOK.md`. No send without a recorded sender.
5. **Record** — append to `ops/reports/sponsors.csv` with: company, domain (from enrichment, else blank), segment, country, why_marqab_matters_to_them, hook, target_role, name, role, `source_url: https://app.apollo.io/#/people/<id>`, status `apollo-sourced`, contact_email (blank unless enriched), send_status `not sent`.
6. **Report** — companies found, contacts qualified, credits spent this run, credits left, next action. Eight lines maximum.

## What routes to the Founder instead of acting

- Buying credits, upgrading Apollo, or turning on any Apollo sequence.
- Any real payment, invoice, or sponsor contract.
- Any claim about a company that Apollo does not return (revenue, headcount, plans).

## Baseline evidence (2026-12-02)

- Search "AI" + KSA/UAE + founder/c-suite/director/vp + marketing titles → `total_entries: 1014`, 10 previewed, 0 lead credits consumed.
- Example returned rows: Colabz AI Studio (Co-Founder & Marketing Director), ZORY AI (Co-Founder), Sahl AI (Co-Founder), HashQ AI (Co-Founder), Capx AI (Co-Founder), AI ProPixel (Marketing Director), Shattara AI (Co-Founder), SALTZ AI (Co-Founder), Maddy AI Labs (Marketing Director), AI Policing AI (Founder).
