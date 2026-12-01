# Marqab — Master Task List (recalled from session start)

## ✅ Completed (10/17)

1. **Concept & structure** — Arabic-first AI directory + prompt library + newsletter + benchmark. Name: Marqab (مرقب). Noto Kufi Arabic, RTL, custom watchtower logo.

2. **Static site generator** (`site/build.py`) — 96 routes, 15 tools, 17 prompts, all SEO/AEO artifacts (sitemap, robots, llms.txt, llms-full.txt, RSS, JSON API). Data-driven from JSON.

3. **Visual identity** — Tower logo SVG, paper/ink palette, Noto Kufi Arabic, RTL. OG PNG 1200×630 verified, favicon SVG.

4. **Tool directory** — Live search/filter, evidence-backed scores only, queued labels. 15 tools (11 sourced, 1 verified, 3 queued). Status badges, search by name/vendor/category, filter tabs.

5. **Benchmark page** — Dialect Gap v0.1 with sourced figures, limitations, cite-this block. Falcon-H1 75.36% avg → low 50s AraDiCE; GPT-5.6 52.6% RLE-SA; Claude Opus 5 42.7%.

6. **Prompt library** — 17 practical Saudi/Gulf prompts across 7 dimensions: Najdi, Hijazi, Khaliji, Arabizi, code-switching, Saudi context, instruction fidelity.

7. **Newsletter** — Beehiiv hosted signup CTA → `https://raqeebs-newsletter.beehiiv.com/subscribe`. Static Issue 001 at `/newsletter/issue-001/`. Email delivery unverified.

8. **Sponsor rate card** — Founding rates SAR 500–750/month per placement, 3-month term, SAR 3,600 bundle. 6 placements, disclosure enforced, labelled, excluded from benchmark/llms.txt. One-pager at `/sponsor/one-pager/`.

9. **Daily X posting** — 1 published today (Dec 1), 1 queued for each of next 9 days at 10:00 Riyadh. Postiz OAuth active (4 integrations, X @zombie_1810). Cron job at 09:00 Riyadh maintains 7-day queue. All posts ≤280 chars, sourced claims.

10. **Cron jobs** — Daily scan (7am), Daily X posting (9am), Weekly report (Sun 8am). Hermes cron IDs: 37ca6e22bd2b, 1fa7ce08639e, 14f719a2ac3e.

## 🔄 In Progress (1/17)

11. **Vercel production deployment** to `marqab-orpin.vercel.app` — Build passes QA (96 pages, 0 errors). CLI auth expires; MCP connected but needs team auth for `raqeeb-syeds-projects`. Temporary deployment live at `prompt-emerald-i1lc1bk.tmp.now` (expires ~50 min).

## ⏳ Pending (6/17)

12. **Beehiiv Issue 001 email send** — Requires Google SSO past Cloudflare. Static page published; admin login blocked; need browser vault Google sign-in flow.

13. **Run 7-probe dialect pack on 3 queued tools** — ElevenLabs Arabic TTS, DeepL Arabic, HUMAIN Chat. Need API credentials for each; no scores inferred without evidence.

14. **Prospect outreach** — 15 decision-maker drafts ready with source links. 19 companies tracked. Send after sender/recipient verification. Resend connector needs sender confirmation.

15. **GitHub push** — Local commit `0b0bb9c` not synced to remote `ae947b1`. `gh auth` unavailable; need `gh auth login`.

16. **Custom domain decision** — `marqab.ai` and `marqab.sa` had no DNS earlier; `marqab.dev` resolves.

17. **Weekly review & reporting to founder** — RUNBOOK.md updated with daily/weekly tasks; x-daily-log.md tracks X queue.