# Ayar — Master Task List (recalled from session start)

## ✅ Completed (12/17)

1. **Concept & structure** — Arabic-first AI directory + prompt library + newsletter + benchmark. Name: Ayar (عيار). Noto Kufi Arabic, RTL, custom watchtower logo.

2. **Static site generator** (`site/build.py`) — 96 routes, 15 tools, 17 prompts, all SEO/AEO artifacts (sitemap, robots, llms.txt, llms-full.txt, RSS, JSON API). Data-driven from JSON.

3. **Visual identity** — Tower logo SVG, paper/ink palette, Noto Kufi Arabic, RTL. OG PNG 1200×630 verified, favicon SVG.

4. **Tool directory** — Live search/filter, evidence-backed scores only, queued labels. 15 tools (11 sourced, 1 verified, 3 queued). Status badges, search by name/vendor/category, filter tabs.

5. **Benchmark page** — Dialect Gap v0.1 with sourced figures, limitations, cite-this block. Falcon-H1 75.36% avg → low 50s AraDiCE; GPT-5.6 52.6% RLE-SA; Claude Opus 5 42.7%.

6. **Prompt library** — 17 practical Saudi/Gulf prompts across 7 dimensions: Najdi, Hijazi, Khaliji, Arabizi, code-switching, Saudi context, instruction fidelity.

7. **Newsletter** — Beehiiv hosted signup CTA → `https://raqeebs-newsletter.beehiiv.com/subscribe`. Static Issue 001 at `/newsletter/issue-001/`. Email delivery unverified.

8. **Sponsor rate card** — Founding rates SAR 500–750/month per placement, 3-month term, SAR 3,600 bundle. 6 placements, disclosure enforced, labelled, excluded from benchmark/llms.txt. One-pager at `/sponsor/one-pager/`.

9. **Daily X posting** — 1 published today (Dec 1), 1 queued for each of next 9 days at 10:00 Riyadh. Postiz OAuth active (4 integrations, X @zombie_1810). Cron job at 09:00 Riyadh maintains 7-day queue. All posts ≤280 chars, sourced claims.

10. **Cron jobs** — Daily scan (7am), Daily X posting (9am), Weekly report (Sun 8am). Hermes cron IDs: 37ca6e22bd2b, 1fa7ce08639e, 14f719a2ac3e.

## 🔄 In Progress (0/17)

## ⏳ Pending (5/17)

12. **Beehiiv Issue 001 send** — DONE 2026-12-01: published to Email + Web, delivered to 1 subscriber. Hosted: https://raqeebs-newsletter.beehiiv.com/p/the-dialect-column-is-the-only-column-that-matters . Beehiiv MCP connected (258 tools, OAuth). Shared on X: https://twitter.com/zombie_1810/status/2127868793468694775 and LinkedIn: https://www.linkedin.com/feed/update/urn:li:share:7533635254021029890

13. **Run 7-probe dialect pack on 3 queued tools** — ElevenLabs Arabic TTS, DeepL Arabic, HUMAIN Chat. Need API credentials for each; no scores inferred without evidence.

14. **Prospect outreach** — 15 decision-maker drafts ready with source links. 19 companies tracked. Send after sender/recipient verification. Resend connector needs sender confirmation.

15. **GitHub push** — `origin/main` at `fb6adb1`; gh authenticated as `raqeebsyed0-notacoder`. Working tree clean.

16. **Vercel production deployment** — live at `https://ayar-orpin.vercel.app`, project `ayar` under `raqeeb-syeds-projects`. 2026-12-01 deploy verified: 96 pages, 2,061 links, 0 QA errors, six routes 200. Sponsor pages serve per-placement SAR 500–750/month; live grep finds no bundle figure.

17. **Custom domain** — measured 2026-12-03: `ayar.com.sa`, `.com`, `.net`, `.dev`, `.app` are registered to other parties. `ayar.sa` answers "No Match" at SaudiNIC whois, so it is available. The earlier "no DNS" note was the wrong test: a parked registration has no A record and is still owned. Free if wanted: `.io .co .org .news .tools .tech`. Purchase is a Founder decision.

18. **Weekly review & reporting to founder** — RUNBOOK.md updated with daily/weekly tasks; `ops/reports/x-daily-log.md` tracks X queue.


## 📈 Cadence ramp (user policy)

- `data/cadence.json` is the single source of truth: **+1 post per day every alternate day**, then hold at cap.
- X: 1/day (1–2 Dec) → 2/day (3–4) → 3/day (5–6) → 4/day cap. Verified in Postiz for 1–10 Dec: 18 new posts created, every day at target (`x_queue.py fill` readback).
- Reddit: 3/day today → 4 (3 Dec) → 5 (5 Dec) → 6 cap. Enforced by `ops/scripts/cadence.py` inside `reddit_bot.py daily`.
- X queue top-up job `1fa7ce08639e` daily 08:00 Riyadh, script `x_queue.sh`; Reddit job `bcd42e999763` now runs **every 3 hours**, script `reddit_daily.sh`.
- Content banks: `data/x_bank.json` (30 texts, 15 spare) and `data/reddit_queue.json` (20 entries). A bank item is used once; the job reports SHORT rather than duplicating.

## 🧑‍🤝‍🧑 Communities (24 subs in rotation, 12 joined)

Joined as u/PlaneMiserable9632: SaudiForSaudis, saudiarabia, arabs, Riyadh, Jeddah, Kuwait, Saudi_Ai, SaudiIT, SaudiBizHub, SaudiProfessionals, RiyadhTechCommunity, Arabic_NLP, NahdatAI_Arabia, Khobar, doha, qatar, dubai, Madinah, learn_arabic, UAE, LanguageTechnology, LocalLLaMA, artificial, ChatGPT.
Added per user request: Riyadh, Jeddah, Dammam/Khobar, Jubail (restricted, read-only for comments), Qatar, Doha, Dubai, Madinah + Saudi/Dubai AI communities.

## 🧪 Active channel: Reddit

- Account `u/PlaneMiserable9632` (0 days old, 1 karma) driven through the bot-screen Chrome on `DISPLAY=:20` (profile `~/.cache/google-chrome-bot`, CDP 9333) by `ops/scripts/reddit_bot.py`.
- 2026-12-01 posted 3 verified comments:
  - r/SaudiForSaudis «اكتب ذا السؤال لذكاءك الصناعي» → https://www.reddit.com/r/SaudiForSaudis/comments/1y9wach/comment/19thbff3q3ew2/
  - r/saudiarabia «الذكاء الاصطناعي ( الذكالي )» → https://www.reddit.com/r/saudiarabia/comments/1xu6q9q/comment/19thbixwd15vn/
  - r/Saudi_Ai «نموذج يساعد في حل المشكلات» → https://www.reddit.com/r/Saudi_Ai/comments/1ya62p2/comment/19thchmmueum8/
- Job `bcd42e999763` runs **every 3 hours** and posts up to the cadence budget from `data/reddit_queue.json` (keyword-matched, 3 min apart); it posts nothing rather than an off-topic comment.
- Gates: no standalone posts and no Ayar links until age ≥ 7 days and karma ≥ 25. r/SaudiForSaudis bans ads, r/arabic bans links, r/saudiarabia removes low-karma posts.
- Public (logged-out) visibility is blocked by Reddit's bot wall, so entries carry `public_visibility: unverified`. Karma rising is the only public signal so far.
- X queue verified 2026-12-01 — 10 posts in Postiz for 1–10 Dec: 1 PUBLISHED, 9 QUEUE at 10:00 Riyadh, one per calendar day, all 154–252 chars, single X integration `cmx4kvpl701y0n507h22ua4gp`. The public API key returns empty; the `postiz` CLI is the working readback path.