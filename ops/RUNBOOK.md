# Ayar — operating runbook

The business is: a dated, sourced test bench for AI in Saudi Arabic; a directory that links from it; a
prompt library that earns the links; and a weekly letter that converts readers into sponsors.

Repo: `~/ayar` · Live: https://ayar-orpin.vercel.app · Data: `data/*.json` · Build: `python3 site/build.py`

**The one rule that keeps this credible: never publish a number without a source URL or a recorded run.
`status: queued` is a feature, not a gap.**

---

## Daily (07:00 Riyadh) — 20 minutes

```bash
cd ~/ayar
python3 ops/scan.py             # vendor pages alive? prices changed?
python3 ops/verify.py           # site integrity
```

Then, agent work:

1. Read `ops/reports/scan-<date>.md`.
2. Failing links → fix `data/tools.json` URL, rebuild, deploy. If the vendor is gone, move the tool to `status: queued` with a note rather than deleting the history.
2b. **Read the page, not only the status code.** A 200 can be an empty placeholder (a renamed Hugging Face org renders "models 0") or a redirect to a different product. Each tool's `scan` field decides what "changed" means: `content` (static page bytes), `hf` (the model card's licence/lastModified/pipeline via the API), `status` (liveness only).
3. `CHANGED` pages → open the page, check price / licence / access. Update the JSON, bump `tested_on`.
4. **One search pass** for new releases: `Arabic LLM release`, `نموذج عربي جديد`, `Saudi dialect AI`, site:arxiv.org Arabic dialect 2026. Anything real → add to `queued` with a source URL.
5. If a change is material (new model from a sovereign lab, a big price cut), draft 3 lines for the next issue.
6. Log the day in `ops/reports/log.md`: what changed, what you skipped, why.
7. **X daily posting:** the Hermes job `Ayar daily X posting` runs at 09:00 Riyadh. Check `ops/reports/x-daily-log.md`; maintain one X root post per calendar day, schedule for 10:00 Riyadh where possible, and count a scheduled thread for its day. The job must verify the X integration, read back Postiz queue state/date/content, keep each post under 280 characters, and use only sourced facts or evergreen prompt/method tips. Because Postiz may omit URLs from `posts:list` content, never claim a destination link is attached until a published post confirms it; ensure copy reads as a complete sentence without relying on the URL. If the queue is missing a day or verification fails, fix or report it that day; do not claim a post is published until state is `PUBLISHED`.

## Weekly (Sunday 08:00) — 90 minutes

```bash
python3 ops/report.py           # deterministic numbers
./ops/publish.sh                # build + QA + deploy + live check + commit
```

1. **Promote one tool** from `queued` → `sourced` (add evidence) or `verified` (run the pack):
   ```bash
   python3 ops/bench.py --models openai:gpt-5.6 --probe najdi-register
   ```
   Review outputs against the rubric in `data/probes.json`, score by hand, update JSON.
2. **Publish one issue** of The Watch: add to `content/pages.py` (`ISSUE`), add a card in `build_newsletter_index`, rebuild.
3. **Five sponsor emails** (templates below). Track in `ops/reports/sponsors.md`.
4. **One prompt added** to `data/prompts.json` — must be a task someone actually asked about.
5. **SEO/AEO check**: Search Console impressions, which queries surface; check whether ChatGPT/Perplexity/Claude cite the site (search the exact stat sentence and see who ranks).
6. Send the founder the report file.

## Monthly (1st) — 3 hours

- Re-verify **every** licence and price in `data/tools.json` (15 entries, ~1 min each).
- Refresh `TODAY` in `site/build.py` and the `updated` fields; bump the changelog in `content/pages.py` methodology.
- Prune: any tool not updated in 90 days loses its `sourced` badge until re-checked.
- Rewrite the highest-impression page that converts worst (usually a tool page).
- Review sponsor pipeline; if < 2 live sponsors, cut a founding-rate offer to 3 named targets.

## Quarterly

- Methodology review. If the rubric changes, bump the version on `/benchmark/` and say what changed.
- Publish the **Dialect Gap v0.x** update with a new dated citation line — this is the asset AI assistants quote.
- Kill or double down: if a section has zero traffic and zero sponsor interest after 90 days, delete it.

---

## SEO plan (Google)

| Lever | Action | Cadence |
|---|---|---|
| Intent pages | One page per real query: "best Arabic AI for customer service", "Absher letter AI", "Qiwa contract explainer" | weekly |
| Title pattern | `<query> — <proof> \| Ayar` (e.g. "AI tools for Saudi dialect — tested, dated") | always |
| Internal links | Every tool page links to 2 prompts and 1 benchmark; every prompt links to 1 tool page | always |
| Freshness | Visible `Last checked` date on every page + sitemap `lastmod` | every publish |
| E-E-A-T | Methodology + corrections log + named operator + no fake authors | standing |
| Arabic | `/ar/` mirrors with `hreflang`; Arabic titles target Arabic queries | monthly |
| Backlinks | The benchmark is the linkable asset: pitch it to Arabic NLP researchers, Saudi tech media, university labs | monthly |

## AEO plan (being cited by ChatGPT, Claude, Grok, Perplexity)

The mechanism is simple: assistants quote pages that state a **specific, dated, attributable fact in one sentence**.
Everything below serves that.

1. **Answer-first blocks.** Every page opens with a bullet-proof 3-sentence answer. No preamble.
2. **Citable sentence.** `/benchmark/` carries a "Cite this" block with a single quotable sentence and canonical URL.
3. **`llms.txt`** at the root, hand-curated: key facts, core pages, tool list, prompt list. Also `llms-full.txt` with the whole corpus in markdown.
4. **`robots.txt` explicitly allows** GPTBot, OAI-SearchBot, ClaudeBot, PerplexityBot, Google-Extended, Grok. Most competitors block them.
5. **Structured data**: Organization, WebSite+SearchAction, ItemList, SoftwareApplication per tool, FAQPage, HowTo per prompt, Dataset for the benchmark, Article per issue.
6. **Entity consistency**: the name "Ayar", the tagline and the date must be identical everywhere — page, schema, llms.txt, RSS.
7. **JSON API** (`/api/tools.json`, `/api/benchmark.json`) so an agent can ingest structured facts rather than scrape.
8. **Quotable uniqueness**: the "Dialect Gap" is the only place this specific comparison (leaderboard vs dialect) exists as a dated artifact. That is what makes a model cite you instead of paraphrasing a vendor blog.
9. **Monitor**: monthly, ask each assistant "what are the best AI tools for Saudi Arabic?" and "how good are LLMs at Gulf dialect?" — record whether Ayar appears. Log it in `ops/reports/aeo-log.md`.

## Monetisation (in order of effort → revenue)

1. **Early sponsor slots** — founding rate card at `/sponsor/`: SAR 500–750 per placement per month for the first three sponsors, with a three-month term; six-format bundle SAR 3,600/month. After launch, list prices range from SAR 750–2,500/month. Every placement is labelled; no paid score or rank.
2. **Featured listing** — SAR 500/month early sponsor, labelled and excluded from benchmark; after launch SAR 1,500/month. Sell only to tools already indexed.
3. **Newsletter sponsorship** — the highest-value unit once the list passes ~800. One sponsor per issue, 120 words.
4. **Paid tier (later)** — "Ayar Pro": full dialect-pack raw outputs, the private monthly briefing, and vendor scorecards. SAR 99/month. Only after the free tier has 20+ scored tools.
5. **Testing-as-a-service (later)** — a company pays for its own dialect pack run on its product. SAR 4,000–15,000 per engagement. This is the highest-margin option and uses the harness already built.

Deliberately **not** doing: display ads (destroys the reading experience and the trust the whole model depends on), affiliate links (creates an incentive to recommend), paid scores (kills the business).

## Sponsor email template

> Subject: Ayar — early sponsor slot for <product>
>
> Hello <name>,
> Ayar is a dated test bench for AI in Saudi Arabic; we publish a directory and prompt library alongside the benchmark.
> <one specific observation about their product>.
> We have founding placements from SAR 500–750/month for three months, labelled as sponsored and excluded from scores.
> Would you like the one-page rate card?

## Bug watching

- `ops/verify.py` runs in every publish and blocks a bad deploy: broken links, missing meta, invalid JSON-LD, sitemap drift.
- Runtime watch: check `/api/tools.json` and `/llms.txt` after each deploy (both are in the live check).
- If Vercel reports deployment protection enabled, the site is invisible to crawlers — fix immediately, it silently kills the entire AEO strategy.
- Keep a `known-issues` list at the bottom of this file; fix or explicitly accept within 7 days.

## A failed cron is fixed and rerun now

- Founder ruling 2026-12-05: a failing cron is diagnosed, fixed and rerun in the same window, never
  pushed to tomorrow. The 10-minute watch `6a91e3db876f` (`ops/scripts/cron_fail_watch.py`) reports
  the failure to the seat and reruns the job when a rerun is safe; spend and send jobs are never
  rerun blind and get a repair lane instead. Two failures in a row goes to the Founder.
- The 3-hourly escalation watch (`9de57b69c843`, `ops/scripts/escalation_watch.py`) pages the seat
  first and the Founder only for his own decisions or a fault open past six hours.
- Skill pins: every agent cron and every delegated lane carries its `skills` list. An agent job with
  none is a defect, listed by the 10-minute watch until pinned.
- NEVER delete a Postiz schedule. "Stop the crons" means pause the cron registry and nothing else; the
  queue is the Founder's calendar and only he removes a row. Restore route if one is lost:
  `data/postiz_queue_backup_*.json` recreated at the same publishDate and integration id.
- LinkedIn invites: 4 to 5 a day, spaced. After four invites inside twenty minutes the note dialog
  stopped opening (Saud Alrasheed, Ibrahim Marghalani), so the daily script caps at 5 and the
  invitation manager is the proof, not the script's stdout.

## Escalate to the founder (do not decide alone)

- Any claim about Saudi regulation, labour law, or tax.
- Publishing a score for a named vendor that could be commercially damaging.
- Taking money from a sponsor.
- Buying a domain, or any spend.
- Anything requiring an account, credential, or payment method.

## Known issues

- `ayar-orpin.vercel.app` is still the placeholder host. Canonical URLs are correct for it; when a real domain is approved, set `SITE_URL=<domain>` and republish.
- Beehiiv is live: Issue 001 was published to Email + Web on 2026-12-01 23:48 Riyadh and delivered to **1 active subscriber**. Hosted edition: https://raqeebs-newsletter.beehiiv.com/p/the-dialect-column-is-the-only-column-that-matters . The bot-screen Chrome profile holds the session; exported cookies do not replay (the app answers 401), so operate the browser directly.
- Beehiiv MCP is connected: `hermes mcp add beehiiv --url https://mcp.beehiiv.com/mcp --auth oauth`, OAuth consented by Raqeeb on the bot screen, 258 tools enabled. See `hermes mcp test beehiiv`. CX note: a new session/process is needed before those tools appear in an already-running agent session.
- Issue 001 was shared on X: https://twitter.com/zombie_1810/status/2127868793468694775 and on LinkedIn (Euphoria Experiences page, approved by Raqeeb on 2026-12-01): https://www.linkedin.com/feed/update/urn:li:share:7533635254021029890 . The page is a different brand — future Ayar posts there need per-post approval unless a Ayar LinkedIn account is connected.
- `submit@ayar.vercel.app` is not a real mailbox yet; submissions and corrections should use the public founder contact until this is replaced.
- Deploy path: the Vercel project `ayar` builds with `buildCommand=python3 site/build.py`, `outputDirectory=dist`, no install step, and **deployment protection is disabled** (2026-12-01 outage: protection + missing build config made every git-triggered deploy answer `x-vercel-error: NOT_FOUND`). `ops/publish.sh` now reads the token from `~/.local/share/com.vercel.cli/auth.json` (or `$VERCEL_TOKEN`) because the CLI session expires, deploys from the repo root, and fails loudly on a non-200 live check. Watchdog job `1ab76a51317d` probes nine routes every 3 hours and stays silent when healthy.
- Vercel CLI is authenticated as `raqeebsyed0-notacoder` under team `raqeeb-syeds-projects`; `./ops/publish.sh` deploys project `ayar` and live-verifies six routes. Latest verified production deploy: 2026-12-01, serving per-placement sponsor rates (SAR 500–750/month, no bundle) on `/sponsor/` and `/sponsor/one-pager/`.
- GitHub CLI is authenticated as `raqeebsyed0-notacoder`; `origin/main` is current. Push before deploying so the deployed tree matches the remote.
- Reddit is now an active channel, operated through the real Chrome on the bot screen (`DISPLAY=:20`, profile `/home/euphoria/.cache/google-chrome-bot`, CDP port 9333) as `u/PlaneMiserable9632`. `ops/scripts/reddit_bot.py` attaches over CDP and can post/verify comments; `ops/cron/` still holds the old draft-only toml, which is superseded. Daily job `bcd42e999763` posts at most one comment at 12:00 Riyadh from a keyword-matched queue (`data/reddit_queue.json`) and logs the permalink in `data/reddit.json`.
- Cadence: `data/cadence.json` controls both channels (+1 per day every alternate day, then cap). X cap 4/day, Reddit cap 6/day. `ops/scripts/x_queue.py fill` tops up Postiz and verifies each date; `ops/scripts/reddit_bot.py daily` reads the same file. Job `1fa7ce08639e` runs 08:00 Riyadh (X), `bcd42e999763` every 3 hours (Reddit).
- Reddit reading must go through `old.reddit.com` HTML: `www.reddit.com` listings answer **429** under automation and `/r/*/new.json` returns **403** for this young account. Posting still goes through the www UI on the bot-screen Chrome.
- Reddit constraints in force: r/SaudiForSaudis bans ads/commercial content (Arabic-only posts), r/arabic bans links and self-promo, r/saudiarabia auto-removes low-karma posts. The account is 0 days old with ~1 karma, so no standalone posts and no Ayar links until age ≥ 7 days and karma ≥ 25. Logged-out verification is blocked by Reddit's bot wall, so public visibility is marked unverified on each entry.
- The local prospect file has 19 companies; 15 decision-makers have drafts and source links. Recipient channels and the sender address remain unverified, so no outreach was sent.
- The queued set carries no score by design (live list: `data/tools.json`): ElevenLabs Arabic TTS, HUMAIN Chat, Jais 3 and HUMAIN Voice. Do not infer a number for any of them.
- **Vercel CLI token expiry (2026-12-02).** The token in `~/.local/share/com.vercel.cli/auth.json` expired `2026-12-01T21:21Z` (`invalidToken: true`); refreshing it needs the CLI's own OAuth client, so `vercel deploy` answers `Not authorized` until a human runs `vercel login`. `ops/publish.sh` now falls back to a git push, which the Vercel GitHub App builds from source — proved twice on 2026-12-02 (live build id advanced within 30s of the push). The earlier note that "zero repo webhooks means a push cannot trigger a build" was wrong; the App integration needs no per-repo webhook.
- **A 200 is not a healthy listing.** On 2026-12-02 three tools were alive by status code and wrong by content: `huggingface.co/inceptionai` renders an "org not operational, models 0" placeholder, and ALLaM/SILMA/Command R7B all redirected to renamed orgs. The scan now fingerprints HF model cards through the API (`scan: "hf"`) instead of hashing rendered HTML, so a licence or card edit shows up and download counters do not.
- **Publishing proves itself.** `site/build.py` emits `<meta name="ayar-build" content="<UTC>">`; `ops/publish.sh` reads it back from the live site and fails if the live build is older than the local one. Never report a deploy as done from the host's "deployed" line alone.

## After a host outage (measured 2026-12-02)

The gateway was down ~08:00-16:59 Riyadh. The scheduler replayed every missed fire at 16:59:56 as a
"catch-up"; six of those replays were then killed at 17:06 when the gateway dropped again, and the
scheduler recorded `interrupted` / "Gateway disconnected; turn outcome is unknown" on the jobs.
Nine jobs ended with incidents that day (leads, LinkedIn reach, article, X post, LinkedIn post, Reddit,
revenue operator, daily scan, website pass).

Reconcile before re-running anything:

1. Read the job's own artifact, not its status: `data/linkedin.json`, `data/x.json`,
   `data/leads.json`, `data/outreach.json`, `ops/reports/articles.md`, `git log` for site passes.
   A poster that already published must not be re-run — the X duplicate came from exactly that.
2. A job whose work landed but whose run died at delivery is reported as landed, not re-run.
3. Only the jobs with no artifact are re-run: `HERMES_HOME=.hermes/profiles/dialectai hermes cron run <id>`
   (it fires on the next tick, one per minute). Watch `hermes cron runs` and the artifact after.
4. Do not re-run a payer blind: the Apollo pass spends lead_credit on enrichment.
5. `hermes cron status` prints the catch-up list ("catch-up after missed fire … 7h late") — use it to
   recover the outage window instead of guessing.

## How a reply reaches the founder — push, not polling

`ayar-mailwatch.service` (user unit, enabled, `Restart=always`, lingering on) runs
`ops/scripts/mail_idle.py`: it holds an IMAP IDLE connection on the Bridge inbox and pushes to the
founder's Telegram the moment the server reports a new message. Measured: a message sent to the
mailbox produced `* 1553 EXISTS` at 16 s and the notification followed; the Bridge sync is the floor,
not the watcher.

Who counts as a reply: a sender we wrote to, a sender on the same domain as someone we wrote to
(Karim wrote from karim@silma.ai after we mailed hello@silma.ai), or a subject starting `Re:` to a
thread we started. Bulk mail (`List-Unsubscribe`) and our own address never do. Message-IDs go to
`ops/state/mail_seen.json` so nothing repeats. Log: `ops/logs/mail_idle.log`, sends in
`ops/logs/mail_idle.out`. The escalation watch restarts the unit if it is down.

`Ayar new-mail watch` (cron `1e0d39d72830`, every 20 minutes) is paused: the daemon supersedes it,
and two writers on one state file risk a duplicate.

`Ayar inbox check (daily)` stays the job that classifies and replies. It may never reply on a thread
the founder answered himself. 2026-12-02, why a rejection went unseen: Karim Ouda (SILMA) declined at
07:51Z; the daily job runs at 10:00 and had already run, the gateway was down 08:00-17:00, and the
catch-up at 14:01Z replied a second time on the thread the founder had answered at 09:56Z and printed
nothing, so its report never reached him.

## Marketing mailbox (switched 2026-12-02)

- Address: `raqeeb@euphoriaexperiences.com` — the founder's Proton mailbox, served by
  `protonmail-bridge.service` on loopback (SMTP 1025, IMAP 1143). `ops/mail.py whoami` prints the
  identity and the inbox count; it never prints the Bridge password. AgentMail and
  `betterbell398@agentmail.to` are retired — no key, no API path, no second provider.
- Proof of both directions, 2026-12-02: a scripted send to the same address returned message id
  `<179623426651.…@euphoriaexperiences.com>` and the message appeared in `ops/mail.py inbox` with
  `From: Raqeeb Syed <raqeeb@euphoriaexperiences.com>`.
- CLI: `python3 ops/mail.py whoami|inbox|send|log`; every send is appended to `data/outreach.json`
  with `provider: proton`, a `status: 250` and its message id. A send without an id there did not happen.
- Sending policy: **at least 50 new cold emails per day**
- Pacing (Founder ruling 2026-12-03, second): **never one burst.** `python3 ops/paced_send.py --queue data/queue/<date>.jsonl --batch 5 --gap-min 20` sends five, sleeps twenty minutes, repeats; it rewrites the queue after every send so a restart resumes, holds a pid lock so two senders cannot run, and stops the day on the first bounce or refusal. Launch it detached (`setsid nohup ... >> ops/logs/paced_send.log 2>&1 &`) and let the agent exit. Every message is personalised and carries an opt-out line, never a bulk template; a delivery error means stop and queue for tomorrow, never retry in a loop.
- Replies are classified by the daily inbox job (`Ayar inbox watch`), which replies only from
  `ops/reports/reply-templates.md`, never puts a price in a mail (it points to `/sponsor/`), never
  auto-replies to an acknowledgement or to a prospect who has not written first, and never replies on
  a thread the founder answered himself.
- Historical AgentMail sends stay in `data/outreach.json` as history (append-only). Do not rewrite them.

## Sponsorship ticker (added 2026-12-01)

- `data/sponsors.json` is the only file to edit. Each slot is `house` (our own content, never labelled sponsored),
  `sponsor` (paid: needs `name`, `href`, `placement_en/ar`), or `open` (a clickable empty box).
- `open` slots render as buttons that open a native `<dialog>` with the placement and rate filled in, a link to
  `/sponsor/`, and a `mailto:` to the marketing mailbox. Nothing is sold by clicking; it is an inquiry.
- The track is rendered twice for a seamless loop; the duplicate carries `aria-hidden="true"` and `tabindex="-1"`.
  Animation pauses on `:hover` and `:focus-within`; `prefers-reduced-motion` disables the marquee and makes the
  strip horizontally scrollable instead.
- Cap stays six paid placements. Paid slots render with `rel="sponsored nofollow noopener"` and the word
  "Sponsored" / "إعلان" — a ticker slot never implies a score, rank or verdict.
- Placed full-bleed under the header on both homepages and at the top of `/sponsor/`.

## v3 design layer

- `site/static/style.css` keeps the v2 rules and adds a v3 layer at the end (minimal type scale, sticky header,
  pill nav, prominent search, card grids, calmer spacing). Later blocks win; edit the v3 block, not v2.
- The header search posts `?q=` to `/tools/` (EN) or `/ar/tools/` (AR); both tools pages prefill and filter on load.
- `style.css` is requested with `?v=<sha1>` because `/static/*` is served `immutable` for a year — without the
  version, browsers keep the old CSS after a redesign.

## Consistency contract (enforced by ops/audit_consistency.py)

- Counts are never typed. `len(tools)`, `len(prompts)`, status buckets and `data/lab_runs/*.json`
  feed every number: hero copy, stat strip, CTA labels, JSON API, llms.txt, RSS.
  Sourced (11), lab-tested (3) and queued (2) are mutually exclusive buckets that sum to the total (16).
- One precision: every percentage renders through the same 1-decimal format (`75.4%`). A data file
  that carries `75.36` fails the audit.
- One date per locale: machine badges read `2026-12-01`, human text reads `1 Dec 2026` /
  `١ ديسمبر ٢٠٢٦`. `1 December 2026` and `1 DEC 2026` fail the audit.
- The language switch is route-preserving: EN `/tools/` → AR `/ar/tools/` and back. A page with no
  translation falls back to the locale home at build time, never to a 404.
- `<html lang dir>` is emitted on every page (`en`/`ltr`, `ar`/`rtl`).
- Run `python3 ops/audit_consistency.py` before every deploy; it exits 1 on any FAIL.

## Component sections must reset padding

`section{padding:72px 0}` is the page rhythm. Any `<section>` used as a *component* (ticker, stat strip,
lab callout, sponsor band) must set `padding:0` explicitly — otherwise it renders as a tall empty band
around a few pixels of content. This has now bitten three components; check the computed height, not the markup.

## Bot-screen browser (why logins used to vanish)

Two different browsers were in play, and both discarded cookies:

1. The bot screen ran **Playwright's Chromium** with `~/.hermes/bot-desktop/browser-profile` — a throwaway
   profile the desktop runtime recreates.
2. `~/.config/autostart/townhouse-kiosk.*` launched Chromium with **`--incognito`** — by definition nothing persists.
3. The only real Chrome profile sat in `~/.cache/google-chrome-bot`, and `~/.cache` is subject to cleaners.

Now: one persistent Chrome, `~/.local/share/ayar-chrome`, launched by `~/.local/bin/ayar-chrome`
with `--password-store=basic` (there is no keyring on this headless display, so cookie encryption must not
depend on one) and CDP on 9333. `scripts/ayar_chrome_guard.sh --reap` runs every 10 minutes and quits the
browser after 20 idle minutes (logins snapshotted first); call `--ensure` before any CDP work, because the
bot screen is no longer kept up around the clock.
The kiosk autostart no longer uses `--incognito` and has its own profile.

- **The bot screen has two layers, and the guard must check both (fixed 2026-12-02 17:05 +03).** Xvfb `:20`
  itself died and left a stale `/tmp/.X11-unix/X20` socket behind. The guard only tested that the socket file
  existed, so every tick relaunched Chrome against a dead display (`Missing X server or $DISPLAY`) while the
  Reddit/LinkedIn/X jobs all failed with `Chrome CDP did not come up on 9333`. The guard now proves the display
  answers with `xdpyinfo` and restarts `Xvfb :20 -screen 0 1600x1000x24 -auth <profile>/bot-desktop/Xauthority`
  before it touches Chrome; it logs to `~/.local/share/ayar-chrome/guard.log` and stays silent when healthy.
  A socket file is not a display.

Check who is signed in with `python3 ops/scripts/session_check.py` — it tests for the auth cookie itself
(`SID`, `li_at`, `auth_token`, `reddit_session`), never a page title and never a generic "session" cookie.
- **AgentMail org ramp (measured 2026-12-02 01:45 +03; RETIRED 2026-12-02 — AgentMail discontinued, this ramp no longer constrains anything):** the three inboxes (`betterbell398` Ayar, `gloriouscell6` mdd, `shystrategy475` Leadjin) share one organization, so they share one new-recipient ramp. The ramp restarted 2026-11-25T12:53:40Z and caps the org at 10 distinct recipients in the first week; the Ayar cold send returned `429 rate_limit_exceeded` on `2026-12-02T22:45Z`. Expect the cap to lift at 2026-12-02T12:53:40Z and never burn a run retrying inside the window — one attempt per day, logged in `data/outreach.json`.

## Daily website pass (cron c9a8ba6ea610, 06:45 Riyadh)

One real defect per day, chosen from measurements, not taste: clipping/overflow, contrast below 4.5:1,
a component inheriting the 72px section rhythm, a wrong link, a missing aria label. It measures at
390/768/1440 in both locales (asserting innerWidth), fixes one thing, runs build + verify + audit,
reverts on any failure, and reports the before/after measurement. Prices, scores and the founding rate
are out of scope for that job.

## Images

Prompt grammar borrowed from the God of Prompt library (subject, action, setting, light, lens/finish,
palette, composition, explicit negatives) and encoded in `ops/scripts/image_prompt.py` with six Ayar
scenes. The platform image tool generates from that prompt; `make_visual.py --from-url` saves it.

## Mobile passes

`python3 ops/scripts/mobile_audit.py` loads eight pages at 360/390/414 in both locales with Playwright
viewports (asserting `innerWidth`) and reports horizontal overflow, elements crossing the viewport edge,
tap targets under 44px, and text under 12.5px. Use it before claiming a mobile fix. It already caught:
the benchmark table clipped with no scroll, a 60px lab-callout gutter pushing copy off-canvas at 360,
the wordmark clipped in Arabic, a 26px logo mark that read as a hamburger, and 10.5px labels.

## Cron inventory (audited 2026-12-02, scripts/cron_audit.py)

16 active, 2 paused. Times are Riyadh.

| Time | Job | Depends on |
|---|---|---|
| 04:45 | SEO + AEO pass | live curl + Playwright |
| 05:30 | bug audit + fix | ops/scripts/bug_audit.py |
| 06:45 | website design pass | mobile_audit.py, Playwright |
| 07:00 | daily scan + health | ops/scan.py, ops/verify.py |
| 08:15 | revenue operator | ops/mail.py, sponsors.csv |
| 09:15 | LinkedIn post | linkedin_bot.py, image_prompt.py |
| 09:30 | Apollo sponsors | Apollo connectors, mail.py |
| 10:00 | inbox check | ayar_mail_check.sh |
| 10:00 Mon/Wed/Fri | LinkedIn article | linkedin_bot.py |
| 11:00 Mon/Wed/Fri | LinkedIn reach pass | linkedin_bot.py comment-search |
| 11:30 | X post | x_bot.py |
| 13:30 | leads + engagement | x_bot.py, data/leads.json |
| Every 3h | Reddit + watchdog | reddit_bot.py, live_check |
| Every 10m | Chrome guard | ayar-chrome |
| Sun 08:00 | weekly report | ops/report.py |

Paused: **X queue ramp** (paused while the profile pointed at the empty self-hosted Postiz; the live
cloud account now reads 3 integrations — re-enable only on the Founder's word, because `x_bot.py`
already posts X daily) and **growth: sponsors + newsletter** (duplicated the daily Apollo job and
carried a stale SAR 500–750 line).

Run `python3 ~/.hermes/profiles/dialectai/scripts/cron_audit.py` after touching any job.

## Sponsor pipeline — the one command that answers "where is the money"

```bash
python3 ops/pipeline.py          # funnel, ramp state, follow-ups due, next actions
python3 ops/pipeline.py --json   # same, machine-readable
```

It reads `sponsors.csv`, `data/outreach.json` and `data/leads.json` and reports the provider's truth:
if the most recent external send was refused, the ramp is **BLOCKED** no matter what 10-minus-used says.
It never recommends a guessed address (`carl@mozn.sa` was attempted once and bounced; addresses whose
local part looks like a person are excluded from suggestions).

## When email is blocked

AgentMail's new-account ramp is per organisation, so a second inbox does not help. The second channel is
LinkedIn, from the founder's own account:

```bash
python3 ops/scripts/linkedin_bot.py find-people --company "Mozn" --limit 3
python3 ops/scripts/linkedin_bot.py connect --person URL --note "..."
python3 ops/scripts/linkedin_bot.py dm --person URL --text "..."   # only if connected
```

`connect` scrolls the button into view before clicking (a profile's Connect sits far below the fold and a
coordinate click at the pre-scroll position hits nothing). LinkedIn offers a note on some profiles only;
when it does not, the request goes bare and the pitch waits until acceptance. Cap: three requests a day.

## LinkedIn connect: three outcomes, not two

After clicking Connect, LinkedIn does one of three things: shows a modal with **Add a note**, shows a modal
with only **Send without a note**, or sends the invitation silently and flips the profile to **Pending**.
Treating the third case as an error produced a false failure on a request that had actually gone out.
The script now polls for a modal inside `.artdeco-modal` / `div[role=dialog]` only — never the page chrome,
which is what "unexpected dialog buttons: Skip to search…" meant — and accepts `Pending` as sent.

## LinkedIn comment search (reach pass)

```bash
python3 ops/scripts/linkedin_bot.py comment-search --query "Arabic AI Saudi" --index 0 \
    --match "Stuut" --text-file ops/reports/li-comment-<date>-<who>.txt [--dry-run]
```

`--match` is a safety interlock, not a convenience: search result order drifts between two loads, so the
submit run refuses unless the card at `--index` still contains the substring you judged in the dry run.
Run it on every submit. Exit 8 means the order moved and nothing was posted.

Two collisions have already cost a run each:

- **The bot-screen tab is shared.** The sponsor pass (`find-people`) takes "the first linkedin.com page" and
  navigates it, which destroyed the page context mid-search twice. `comment-search` therefore opens its own
  new tab inside the signed-in context. A fresh context reseeded from the `li_at` cookies was measured
  2026-12-04 answering the sign-in page or rendering zero cards on most loads, so the isolated-context
  version was replaced; the sponsor pass still cannot see or navigate a tab it did not open.
- **A submit that leaves the text in the box is not a comment.** `body.innerText.includes(text)` is true
  while the text is still sitting in the composer, so the old check reported COMMENTED for a submit that
  never took. The script now requires the composer to be empty *and* the text to be on the page, and prints
  `UNVERIFIED — text still sitting in the comment box` otherwise. Independent readback is the post's own
  thread: open the company posts page, click the post's Comment button, and read the comment with its
  timestamp (that is how the 2026-12-02 pass was confirmed).
- **Collapsed comments make the card check a false negative.** On 2026-12-04 a comment published while the
  search card still showed no comment text, and the run printed UNVERIFIED. `comment-search` now falls back
  to `linkedin.com/in/<founder>/recent-activity/comments/` and only prints COMMENTED when that page carries
  the text. An UNVERIFIED result is still a "check before retrying" signal: open the comments activity tab
  first, or the retry double-posts.

## Channel status — measured 2026-12-02 (late)

State of each publishing path, as read from the systems that own them. Read this before retrying a
channel; every line here cost a diagnosis once.

- **LinkedIn (bot screen)** — the composer accepts the text and the post never appears on the profile.
  Same result with a video, with a still frame, and with text alone. `linkedin_bot.py` correctly refuses
  to record an unverified post. Do not retry blindly: a second submit risks a duplicate if the first
  one is merely delayed. Fix the publish step, then post once and verify on the feed.
- **X (Postiz)** — two Postiz surfaces exist and only one posts. The self-hosted container
  (127.0.0.1:4007, social.euphoria-vision.com) holds one organization and zero integrations — it is
  not the account. The live account is the cloud one at `https://api.postiz.com`, authenticated by the
  OAuth token in `~/.postiz/credentials.json` (what the `postiz` CLI uses, verified valid). The
  dialectai profile `.env` now carries that same credential as `POSTIZ_API_URL` +
  `POSTIZ_API_KEY`. **Do not trust a frozen channel list — read it live** (`postiz integrations:list`, or
  `scripts/postiz_guard.py --check`). The Founder sets the channel list himself (2026-12-03: X
  `zombie_1810`, Instagram `ayar.ksa`, Facebook `Ayar`, LinkedIn
  `ravoof-hussain-raqeeb-syed-0104931b2`) — when a channel changes, ask him what he wants rather than
  writing a cause. Public API reads need `startDate`/`endDate` ISO strings; `postiz posts:list` is the
  readback path. Guard: cron `a4e0098d8ec6` (`scripts/postiz_guard.py`, every 6h) re-reads the
  credential, counts integrations and resyncs `.env` — failures alert Telegram, successes stay local.
- **Publishing rule (Founder, 2026-12-03)** — posts, reels and carousels go out on **all four** channels
  through Postiz: `python3 ops/scripts/postiz_publish.py --text "<...>" --media <file|url>`, which reads the
  live channels, creates one grouped post, and proves it by reading the queue back (draft by default;
  `--type schedule --when <ISO>` to publish). Articles, research, comments and learning stay on the
  bot-screen lane for X and LinkedIn. Full rule: skill `ayar-publishing-lanes`.
- **Hashtags are mandatory (Founder, 2026-12-04, reinforced 2026-12-06: "always use hashtags on X and
  LinkedIn — lack of hashtags decreases our reach")** — every post carries the channel set. Sets and
  minimums live in `data/hashtags.json`: X **2–4** tags, LinkedIn **3–5**, chosen by topic
  (`dialect`, `voice`, `benchmark`, `tools`, `prompts`, `default`). Apply them before the approval ask:
  `python3 ops/scripts/hashtags.py --text-file <copy> --platform <x|linkedin> --topic <topic>`
  (idempotent — leaves already-tagged copy alone). `postiz_publish.py` refuses copy below the minimum
  with exit 3, so a zero-tag post cannot reach a channel; the gate is the enforcement, not a reminder.
  Adding tags is mechanical and needs no new Founder approval — but the approval row must cover the
  final string including the tags, so tag first, approve after. Audit 2026-12-06: 16 posts had already
  published with no tags (14 X, 2 LinkedIn) before this gate existed; the 10 queued X rows were
  rebuilt tagged the same day (create tagged copy at the same publish time, verify, delete the old row —
  Postiz has no `posts:update`).
- **Reddit** — comments work (two landed 2026-12-02). Standalone posts are gated by design: the account
  must be 7+ days old and 25+ karma, so the "draft … (not posted)" lines in the log are the gate, not a bug.
- **Newsletter** — issue 001 is live at `/newsletter/issue-001/`. The email send is pending a Beehiiv draft.
- **Bot desktop** — Xvfb `:20` and Chrome on CDP 9333 are guarded every 10 minutes by
  `ayar_botdesktop_guard.sh`. After a crash, clear `~/.local/share/ayar-chrome/Singleton{Lock,Socket,Cookie}`
  before relaunching, or the launcher exits on the stale lock.

## Arabic direction — non-negotiable

Every Arabic paragraph is `dir="rtl" lang="ar"`, right-aligned, in mail, posts, articles and pages. `ops/footer.py::para_html` sets it per paragraph; `footer.is_arabic()` decides by letter ratio, never by guessing. A bilingual mail carries both directions in one message — the English mirror is LTR, the Arabic is RTL, and neither is retyped.

## LinkedIn cadence: the recycled post lane (`ops/scripts/linkedin_repurpose.py`)

The 3-day audit of 2026-12-04 read LinkedIn at 1 published post against a target of 7, while Postiz
showed 8 X posts in the same window. The cause was cadence ownership, not copy: X is fed by a
pre-built scheduled queue, and every LinkedIn post waited on the single approval-gated daily job.

The recycled-post lane closes that gap without a new cron and without touching the approval gate:
one already-published X post becomes a LinkedIn-native draft (hook on its own first line, short
paragraphs, the site link on its own line, the channel hashtag set), written to `ops/state/` and
recorded in `data/linkedin_repurposed.json` so the same post is never recycled twice.
It publishes nothing: it prints the `approve_post.py` and `postiz_publish.py` commands and stops.

```
python3 ops/scripts/linkedin_repurpose.py --list
python3 ops/scripts/linkedin_repurpose.py --pick latest --topic benchmark
```

- Source is the live Postiz PUBLISHED X rows plus `data/x.json`, deduped on a normalised prefix.
- A source carrying the retired brand name (Marqab) is refused: recycling it would republish the
  dead name on a second platform, and rewording is a copy decision, not a transform.
- The body is restructured, never extended with new numbers. Under 80 words it takes Ayar's own
  identity line (no figures, no dates) so the post does not land thin.
- No dash punctuation; hashtags are applied through `ops/scripts/hashtags.py` before the approval ask.
