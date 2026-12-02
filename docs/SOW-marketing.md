# SOW — Marqab marketing operating layer

Owner: Marqab seat (dialectai) · Written 2026-12-02 · Review cycle: monthly, or when a kill rule fires

## 1. Purpose

Turn the marketing pack installed 2026-12-02 (`skills/marketing/`, 53 skills from
coreyhaines31/marketingskills) into a working operating layer for Marqab: a documented, repeatable
system that produces one asset every day, measures it, and stops what does not move.

This is a statement of work, not a plan of intentions. Every line below names the artefact, the
channel, the cadence and the check that decides whether it continues.

## 2. What the pack changes

Before: posts were written from the operating contract. No ICP, no offer testing, no attribution,
no kill rule, and no hashtag or CTA discipline.

After: each pillar maps to a named skill that is loaded before writing, and each has an acceptance
check.

| Pillar | Skill | Artefact it produces | Check |
|---|---|---|---|
| Positioning | `product-marketing` | one-page position, category, differentiation | a stranger repeats it back in one sentence |
| ICP | `customer-research` | 3 segments with the words they use | 10 real quotes per segment, sourced |
| Offer | `offers`, `pricing` | founding slot SAR 500–750/month, billed quarterly (SAR 1,500–2,250) with a monthly option | 3 slots filled or price re-tested |
| Cold email | `cold-email` | up to 15 sends/day (Founder ruling 2026-12-03), one follow-up at +3 days | reply rate per 20 sends |
| Prospecting | `prospecting` | 5 qualified companies/day from Apollo | verified address + named human |
| Content | `content-strategy` | quarterly theme → weekly slot | publish rate, not ideas |
| SEO / AI search | `seo-audit`, `ai-seo`, `schema` | one page per dialect benchmark + Q&A schema | indexed, cited by an LLM, or rewritten |
| CRO | `cro`, `ab-testing` | one test on the highest-traffic page | ≥ 10% lift or revert |
| Attribution | `attribution`, `conversion-tracking` | UTM on every outbound link, reply log | channel reply/click counts |
| Community | `community-marketing` | Reddit + Arabic AI communities | visible comment ≥ 3 upvotes |
| PR | `public-relations` | one pitch/month to a Gulf AI newsletter | placement or a written no |
| Referrals | `referrals` | sponsor-intro loop: 1 ask per sponsor | 1 intro per 3 sponsors |
| Launch | `launch` | each benchmark release as an event | 200 visits in 72h |

## 3. The spine

Every asset follows the same five steps, in this order:

1. **Research the buyer** — read `customer-research` and `.agents/product-marketing.md`; quote their
   words, not ours.
2. **Write to one segment** — one asset, one reader. A post for a CTO is not a post for a founder.
3. **One ask** — read the page, reply, subscribe, or book. Never two.
4. **Measure** — UTM link, reply count, comment upvotes, session count. Recorded the same day.
5. **Kill** — a channel that produces nothing for 14 days is paused and its time reallocated.

No asset ships without steps 1 and 3 satisfied, and no channel survives without step 4.

## 4. Daily system

What runs every day, whether or not anything else happens:

- **LinkedIn** — one founder-voice post (the company page reposts it). Written with `social` +
  `copywriting`; ≤ 3 buyer hashtags; one ask.
- **X** — one post minimum, two maximum (the cap that already exists in the cron).
- **Reddit** — one comment in an Arabic/LLM thread, no link in the first comment. A post 2–3× a week,
  because the account is new and the last post was filtered from /new.
- **Email** — up to 15 cold sends per day from `raqeeb@euphoriaexperiences.com`, one follow-up at
  +3 days, and same-day handling of any reply.
- **Inbox + engagement** — replies triaged within the day; comments answered in the same thread.

## 5. Weekly and monthly rhythm

- **Weekly (Sun 08:00)**: one carousel or reel (HyperFrames + FFmpeg), one newsletter section, five
  sponsor prospects enriched, one SEO/AEO page or rewrite, attribution table updated.
- **Weekly (Thu 16:00)**: review — what published, what it produced, what gets killed next week.
- **Monthly**: one benchmark release published, one PR pitch, one pricing/offer test, channel review
  against the kill rule.

## 6. Tooling — cross-checked 2026-12-02

Measured on this host, not assumed:

- FFmpeg 6.1.1 (`/usr/bin/ffmpeg`, ffprobe present) — OK.
- HyperFrames 0.10.10 via `npx hyperframes` (requires Node ≥ 22; host runs v24.22.1) — OK, cached.
- Playwright + PIL for stills and cards — OK.
- Bot-screen Chrome on CDP 9333 for LinkedIn, X, Reddit publishing — OK.
- Plugins installed: `fal` and `krea` (image/video generation), `apify` (scraping), seven `web-*`
  search backends, `email-platform`, `sms-platform`, `omh`.
- Marketplace candidates held for approval, not installed: `2pr` (LinkedIn/X posting and analytics
  through MCP), `1toolring` (SEO and search data on one balance), plus video/analytics entries.

## 7. Free stack, stated accurately

- **OpenSEO** — MIT, self-hosts free, gives keyword/rank/backlink/AI-visibility through an MCP that
  Hermes can call. But it needs a **DataForSEO key**: $1 free credit, then a $50 minimum top-up. So
  the app is free, the data is not. Decision for the Founder before install.
- **Google Search Console + Bing Webmaster** — free, and already the honest source for indexing.
- **Beehiiv** — free tier, newsletter already exists, no issue sent yet.
- Everything else in the day-to-day loop (HyperFrames, FFmpeg, Playwright, the pack, the crons) is
  free and already installed.

## 8. Numbers that decide

Tracked in `data/` and reported weekly: posts published per channel, replies per 20 cold emails,
Reddit comment upvotes, site sessions by source, sponsor slots filled, newsletter subscribers,
LLM citations of Marqab pages.

Kill rules: a channel with zero replies/clicks for 14 days is paused. A topic that underperforms
three times is dropped from the calendar. A sponsor price that gets two rejections at SAR 750 is
re-tested at SAR 500 before any discount is offered.

## 9. Non-negotiables

- No invented number, ever; every claim carries a date and a source.
- Sponsored placements never touch scores or rankings.
- One sender, up to 15 cold emails a day, a stop on the first bounce. A founder reply closes the thread.
- Arabic is authored, not translated; English and Arabic stay separate assets.
- Every asset ends with the same line: no score without a source, no rank for sale.

## 10. What the Founder owns

1. The DataForSEO $50 top-up if OpenSEO goes live.
2. The three founding sponsor slots at SAR 500–750/month, billed quarterly by default with a monthly option — the rate is a Founder call, not mine.
3. Whether Reddit stays in the daily mix while the account builds karma.
4. Approval of any plugin install that spends money or holds a credential.
