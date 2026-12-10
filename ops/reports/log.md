# Ayar daily log

## 2026-12-02 — SEO/AEO pass (cron)

**Audited:** 12 key routes live (curl) plus the built tree. Wrote two reusable tools:
`ops/scripts/seo_audit.py` (titles 30–65 unique, meta 110–160, single h1, canonical,
hreflang, JSON-LD validity, llms.txt/rss.xml) and `ops/scripts/link_graph.py`
(orphans, dead internal targets, tools-index coverage).

**Found**
- `/decide/call-centre/` was **orphaned**: in the sitemap, zero inbound internal links anywhere.
- hreflang: every page emits only the *other* locale alternate — no self-reference, no `x-default`.
- Title defects: `/en/` 75 chars, `/prompts/whatsapp-customer-reply-najdi/` 80, `/tools/falcon-h1-arabic/` 69, `/benchmark/` 66,
  `/methodology/` 20 ("Methodology | Ayar"), `/context/` 29; two titles double-escaped (`&amp;amp;` renders as `&amp;`).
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

## 2026-12-02 — daily scan + inventory correction

**Scan:** 18/18 vendor links reachable, 0 failing. `Claude` answers 403 to the bot UA (documented bot wall,
already handled). First pass flagged 5 as changed; that was the old hash basis.

**Fixed — the scan's change signal was mostly noise.** `ops/scan.py` hashed raw page bytes, so every JS app
(chatgpt.com, gemini.google.com, deepl.com) and every GitHub/HF page with counters reported CHANGED daily.
Now each tool carries `scan`: `content` (static page, hash the bytes), `hf` (hash the model card's licence,
lastModified, pipeline and parameter count from the model API) or `status` (liveness only — we do not claim
change detection we do not have). Second pass after the change: 18/18 reachable, **0 changed**.

**Fixed — three vendor URLs pointed at renamed or empty pages (all HTTP 200, so the scanner never failed them):**
- ALLaM → `huggingface.co/humain-ai/...` (org renamed from `ALLaM-AI`; old URL only redirects)
- Jais 2 → `huggingface.co/inception42/Jais-2-8B-Chat` (the `inceptionai` org page now says "not operational,
  models 0" — a live 200 with nothing behind it)
- SILMA 9B → `huggingface.co/silma-ai/SILMA-9B-Instruct-v1.0` (silma.ai now leads with TTS, not the LLM)
- Command R7B Arabic → `CohereLabs/...` (org renamed from `CohereForAI`)

Verified from the model API, not from prose: ALLaM 7B `apache-2.0`, Jais 2 8.09B `apache-2.0`, SILMA 9B 9.24B
`gemma`, Command R7B Arabic `cc-by-nc-4.0` + Acceptable Use Policy, AceGPT `apache-2.0`. Whisper repo `MIT`
via the GitHub API. Prices were not changed and `tested_on` was not bumped for chatgpt/gemini/deepl — their
pricing pages are geo-gated and I could not read a figure, so no claim is made.

**Two real releases added, both `queued`, no score:**
- **Jais 3** (IFM/MBZUAI + Inception42, 15 Oct 2026): six open models 0.9B–375B, Apache 2.0, 512K context,
  claims MSA + regional dialect coverage. Sources: ifm.ai press release, docs.ifm.ai, HF model card.
- **HUMAIN Voice** (HUMAIN, 19 Nov 2026): Arabic-first speech platform naming Najdi/Hijazi, open
  `HUMAIN-Voice-Lite-80M` ASR model under Apache 2.0, no accuracy figures published at launch. Sources:
  humain.com newsroom + Al Jazeera's independent read.

**Fixed — inventory numbers on `/methodology/` were typed.** The changelog's newest entry is now generated from
`data/tools.json` at build time (`{{CHANGELOG_LATEST}}`), so it says 18 tools / 11 sourced / 3 lab-tested /
4 queued without anyone typing it. Older entries stay frozen history, and the audit now checks a queued count
against its own line date, so a dated entry is not read as a current claim. The Arabic footer's "last updated"
date is derived from `TODAY` instead of being typed.

**Fixed — deploy was broken and now proves itself.** The Vercel CLI token expired 2026-12-01T21:21Z
(`invalidToken: true`, refresh needs the CLI's own OAuth client). `ops/publish.sh` now: builds, runs verify and
the consistency audit (the audit was missing from the publish path), commits, tries the CLI, and falls back to a
git push that lets the project's git integration build from source. It then reads a new `<meta name="ayar-build">`
marker back from the live site and fails if the live build is older than the local one — the host's
"deployed" line is not evidence.

Measured: live build `2026-12-02T04:35:58Z` vs local `04:35:30Z` after 30s; 7 routes 200
(`/`, `/benchmark/`, `/tools/`, `/llms.txt`, `/sitemap.xml`, `/ar/`, `/api/tools.json`); `/api/tools.json`
serves 18 tools; `/tools/jais-3/`, `/ar/tools/jais-3/` and `/tools/humain-voice/` render with the Queued badge
and null scores; AR footer reads ٢ ديسمبر ٢٠٢٦.

**Correction to yesterday's log:** it recorded "the GitHub repo has zero webhooks so a push cannot trigger a
Vercel build". Measured today, twice: a push does trigger the build (live build id advanced within 30s). The
integration is the Vercel GitHub App, which does not need a per-repo webhook. The deploy was not blocked yesterday
by the repo; it was blocked by the token only.

**Deliberately skipped:** prices for the geo-gated consumer tools; promoting anything out of `queued` (that is the
weekly pass, and neither new entry has a Ayar run behind it).

**Needs the founder:** `vercel login` (or `export VERCEL_TOKEN=...`) when convenient — until then publishes go
through the git path, which works but is a dependency on the host integration rather than on our own credential.

## 2026-12-02 17:00 — inbox watch (both mailboxes)

Read 10 agent inbox / 10 founder inbox messages (scanned 40 proton + 30 agentmail to be sure). One real reply in the window: `Karim Ouda <karim@silma.ai>` declined — "We do not have a need for such a platform. Thanks for reaching out" (2026-12-02 08:51+01).

The founder had already answered that thread by hand at 09:56Z ("No problem. Do visit our website ... refer to someone"). The watch did not check Sent first and sent the template acknowledgement at 14:01Z, so the thread now carries two replies and the ack ("I will not write again") contradicts the founder's referral ask. Evidence: Sent folder 438 msgs; ack id 179622008495.432228, body "Understood, thank you for the reply. I will not write again."

SILMA row in `ops/reports/sponsors.csv` set to `do-not-solicit` per the reply template (no second attempt). No pricing answers, no umbrella-template case, no other replies. Everything else in both boxes: newsletters, LinkedIn notifications, our own sends, old EUP/test threads.

Fix carried: the watcher procedure now reads Sent/All Mail for an existing reply on a thread before it sends anything.

## 2026-12-02 17:0x — Apollo sponsor pass (Pass A extended + Pass B)

Metered 162 lead_credit left (cycle ends 2026-12-19). Pass A on 14 domains returned 26 entries; new at new companies: Mistral, DeepL (G42/TII/SDAIA/HUMAIN/MOZN/Elm/Unifonic/SILMA/Inception already in sponsors.csv). Pass B (AI, KSA/UAE) returned 76 entries, previewed 20; new qualified: CNTXT AI, Magna AI, Harmattan AI (dropped recruiters AI Talent Hunt, Grantify, Qubits Learning). Enriched 5, all five returned **verified** emails: brian.hall@mistral.ai, scott.ivell@deepl.com, rym.bachouche@cntxt.tech, lisiane_lenz@magnaai.com, yasmin.alahmad@harmattan.ai. Credits 162 → 157. sponsors.csv 57 → 62 rows. No send: the one-a-day cap was already used today. Drafts in ops/reports/outreach-drafts-apollo.md, price read live from /sponsor/ (40% off list, first three, three months, per placement).

## 2026-12-02 21:2x — revenue operator (daily, catch-up run)

Email: no send. The one-cold-a-day cap is spent four times over — four Proton cold emails went out at 05:17Z (carl@mozn.sa, kyassin@unifonic.com, azoher@quantaraai.ae, waleed@mezmars.com) from a sender that is one day old. Proved the transport guard live: `ops/mail.py send` refused with "12 new cold email(s) already sent today; cap is 1/day" (exit 1). No second cold send on any transport.

LinkedIn: three connection requests, the day's cap. Yara Alzemaia (Product Owner, Carevision), Ibrahem Ali (Founder & CEO, Gabster), Sarah AlHumoud (Co-Founder & Chief AI Officer, Wittify) — all recorded in `data/linkedin.json` (18:19–18:20Z) and in `ops/reports/sponsors.csv` with channel, sender and date.

Fixes carried in the same run, because they were producing wrong output:
- `ops/scripts/linkedin_bot.py` find-people walked five parents up and returned the first card's text for every row; Connect was searched page-wide, so it could click a stranger's invite in "People you may know"; the invite dialog was looked up through `.artdeco-modal` while it is fixed-position (offsetParent null), and "Add a note" was queried by role although it renders as a link. All four fixed; the note path is verified by a dry run that typed the note and escaped without sending.
- `ops/pipeline.py` reported "nothing actionable: every addressed company has been contacted" over a queue of unsent addressed companies, and listed five Apollo-verified person emails as "addresses to discard" because their local part contains a dot. Both corrected: the queue is printed (16 addressed and unsent), and an apollo.io source counts as verification.

No replies waiting: SILMA declined and is do-not-solicit; the rest of the inbox is newsletters and LinkedIn notifications.

### 2026-12-02 21:4x — unintended LinkedIn invitations withdrawn

The sent-invitations page held eleven pending invites to people who are not on any target list: a procurement officer (Sharjah RTA), three property/commodity contacts, a PhD candidate, an aftermarket sales manager, a tourism CEO, an AI support engineer and two unlabelled profiles. All eleven were sent by a page-wide "Connect" match inside the old `linkedin_bot.py` (it clicked the first visible Connect control, including the "People you may know" sidebar), not by a target list.

Withdrawn and verified gone one by one (Withdraw link → confirm panel → reload, `gone=True` for each). Left in place: the three real targets sent today (Sarah AlHumoud, Yara Alzemaia, Ibrahem Ali) and seven pending invites from earlier passes (Abdullah Asiri, Abdullah Alshalan, Mohammed Hashmi, Naeem Shahzad, Karim Selim, Amal Dokhan, Majed Alsaif) — two of those are named in `data/linkedin.json`, five are unrecorded, and removing a possible deliberate relationship invite is worse than leaving it. They are recorded here for review.

Guard added in the same commit: `connect` now reads the invitee name out of the dialog ("invitation to X by adding a note") and refuses to send unless the profile's own name matches. Verified by a dry run that typed the note and escaped.

## 2026-12-03 07:00 — daily scan + two additions

**Scan.** 18/18 reachable, 0 failing. Claude's 403 is the documented bot wall (`ops/scan.py` counts 401/403/429 as
alive and escalates to a browser); nothing to fix.

**CHANGED, all three opened.** Fanar 2.0 (chat UI churn on chat.fanar.qa), Mistral Saba (the Feb-2025 launch page,
unchanged in substance), ElevenLabs (homepage now lists Eleven v4, Scribe v3, Music v2, Dubbing v2). None of the three
published a price, licence or access change we could read, so no field was rewritten from a guess: Fanar and Saba keep
their terms and their `tested_on` moved to 2026-12-03 (the vendor page was re-read today); ElevenLabs stays `queued`
with `tested_on: null` because it has not been run.

**Two additions, both `queued` with sources.**
- `humain-m3` — HUMAIN's 428B MoE Arabic model on the MiniMax-M3 lineage, >1T Arabic-native tokens, research preview on
  HUMAIN Node, weights planned under the MiniMax Community License. HUMAIN claims the highest average across seven
  public Arabic benchmarks; that is a vendor figure and the entry says so. The newsroom page is dated 3 Sep 2026 and
  local press (Al Eqt) ran it today; the entry carries each source's own printed date and asserts no launch date.
- `rawa-omani-asr` — Rihal's (Oman) 66 MB LoRA adapter over Cohere Transcribe Arabic for conversational Omani Arabic.
  Apache 2.0. Model card: WER 37.0% → 26.1% on a 22-file held-out Omani blind test, 1.9 and 3.1 points on public Gulf
  sets, +2.7 points worse on formal MSA. The card publishes its own losses, which is why it went in without argument.

**Rejected.** A Dubai Times piece reported "Falcon 3.0" as new; TII's own pages show Falcon 3 shipped December 2024 and
the family has since been superseded by Falcon-H1 Arabic, which we already list. Not added — an aggregator's date is
not a release.

**Fixed in the same pass.** Adding tools took the queued bucket from 4 to 6 and the consistency audit failed on the
corrections page, which said "now holds 18 tools … 4 queued". That paragraph was rewritten as an explicit 2026-12-01
snapshot that points at the live counts, so it cannot go stale again.

**Gates and deploy.** build 110 routes / 20 tools / 17 prompts; verify 111 pages, 2,485 links, 0 errors; audit 0
failures. Commit `083c018` pushed (Vercel CLI token still expired, so the git integration built it); live build
`2026-12-03T04:02:51Z` vs local `04:02:38Z`; 7 core routes plus `/tools/humain-m3/`, `/ar/tools/humain-m3/`,
`/tools/rawa-omani-asr/`, `/ar/tools/rawa-omani-asr/` and `/corrections/` all 200; `/api/tools.json` serves 20 tools,
6 queued; AR tool pages emit `<html lang="ar" dir="rtl">`.

**Skipped.** No promotion out of `queued` (weekly pass, and neither addition has an Ayar run behind it). No price,
score or sponsor change.

**Needs the founder.** Nothing blocking. `vercel login` when convenient — until then every publish rides the git
integration rather than our own credential.

---

## 2026-12-03 · 08:15 cold-email pass — transport cap fixed, 23 verified prospects queued

**What changed.** `ops/mail.py` enforced a **1/day** cold cap from 2026-12-02 while `ops/RUNBOOK.md`
("at least 50 new cold emails per day") and `ops/pipeline.py` (`COLD_PER_DAY = 50`, Founder ruling
2026-12-03) both state 50. With the two halves disagreeing, the paced sender would have sent one
message and stopped as a failure. The cap is now one constant, `COLD_PER_DAY` (default 50,
`AYAR_COLD_PER_DAY` overrides), still enforced at the transport.

**Address supply.** 62 companies, 13 already contacted, 23 rows with a verified uncontacted address.
`ops/harvest_addresses.py` (new) reads only addresses the company publishes on its own site — 10
found today (nuxera, fusionai, rime, masnood, northbaysolutions, gaia, revora, stamp, gabster, plus
hbku/qcri which were already contacted and are excluded). 24 rows still publish no address.

**Sent.** 23 bodies built by `ops/cold_queue.py` (new) from the approved `mail-ab-en-v1.md`, asserted
substitutions, 102–108 Arabic words and 126–134 English words each, live counts 20 tools / 17 prompts.
Queue `data/queue/2026-12-03.jsonl`, paced 5 per 20 minutes from 08:41.

**Replies.** 0 prospect replies. Inbox: 5 messages, LinkedIn newsletters and the founder's own copy.
Follow-ups: none due (every prior contact is under 3 days old).



---

## 2026-12-04 · 07:00 daily pulse — one correction, one queued add, no outage

**Pulse.** 20/20 vendor URLs reachable, 0 failing (Claude returns 403, the documented bot wall, as it has all week).
Site QA on the 20-tool build: 111 pages, 2,485 links, 0 errors, 0 warnings.

**Changed pages, read not guessed.** Fanar 2.0, Mistral Saba and ElevenLabs each returned different bytes.
Fanar's chat page still serves and says nothing new about price or licence, so only `tested_on` moved.
ElevenLabs changed shape (Eleven v4 added, platform reorganised around Creative/Agents/API); it stays queued with no
tested date, because the homepage proves the product exists and not what it costs.

**Correction published.** The Mistral Saba entry said API only, and its verdict treated in-Kingdom hosting as
technically closed. The vendor's launch page states the model can also be deployed locally within a customer's
premises. Entry and verdict rewritten, evidence row added, correction logged on `/corrections/` with today's date.

**Queued add.** Falcon-Emirati (TII, 7B, Emirati dialect, vendor-reported 84.83% on Alyah) is now in the directory as
queued with the TII announcement as its source. A secondary outlet claimed a "Falcon 3.0" release today; TII's own
site does not carry it, so it was not added.

**Deployed.** Build 2026-12-04T04:02:28Z live, read back after deploy: `/tools/mistral-saba/` carries the corrected
text, `/corrections/` carries the 2026-12-04 note, `/tools/falcon-emirati/` serves, `/api/tools.json` returns 21 tools
(11 sourced, 3 lab-tested, 7 queued). After the add, the build gate ran 113 pages and 2,529 internal links with 0 failures.

**Needs the founder.** A Vercel token, so publishes stop riding the git integration.

## 2026-12-04 — inbox watch (cron, 10:00 +03)

One real reply since the last report: Nous Support answered the 31 Oct billing question and
cannot find a Portal account under raqeeb@. Replied once at 07:02Z with the org id
(2a26a50b) and one question, unused Plus credit at renewal, verified back in All Mail.
Lucidya's referral stands unanswered on their side; three bounces already retired. Full
table: `ops/reports/inbox-2026-12-04.md`.

## 2026-12-05 daily scan and operator pass

**Pulse.** 21/21 vendor URLs reachable, 0 failing. Claude answers 403, the documented bot wall, and is
recorded as alive, not dead. Site QA on the 21-tool build: 113 pages, 2,676 links, 0 errors.

**Three changed pages, each read.** Mistral Saba returns the same 17 Feb 2025 launch page: 24B, API plus
local deployment inside customer premises, no price or licence text changed, so only `tested_on` moved to
2026-12-05. ElevenLabs reorganized its homepage around Creative, Agents and API and now lists Eleven v4,
Scribe v3 and Dubbing v2. Nothing on the page states a price, so the entry stays queued with no tested date.
Claude's CHANGED flag was our own defect: the blocked-fetch escalation in `ops/scan.py` computed a content
hash even for a liveness-only tool, so every bot wall read as a page edit. The branch now respects
`scan: status`; a rescan of all 22 URLs printed 0 changed.

**Queued add.** Granite 4.0 H 3B Arabic (IBM Research with MBZUAI, Apache 2.0, card last modified
2026-06-30) is now in the directory as queued. Its card names MSA plus Egyptian, Moroccan, Levantine,
Saudi Najdi and Emirati Gulf. Source is the Hugging Face repo, read through the model API today.

**Deployed.** Publish ran build, verify and audit: 114 routes, 22 tools, 17 prompts, 2,727 internal links,
0 failures. Vercel CLI token still expired, so the release rode the git integration. Live build
2026-12-05T04:06:38Z proved at 24s, all seven checked routes 200, and `/api/tools.json` returns 22 tools
with `granite-4-3b-ar` present.

**Needs the founder.** A live Vercel token, so publishes stop riding the git integration.

**Open item, not fixed today.** The rendered pages still carry em dashes in the title separator,
the footer tagline and the corrections line. The copy law rejects dash punctuation, but the same
dash is the documented title pattern in this runbook, so the separator is a copy decision rather
than a typo. Owner: the 06:45 daily website pass, action: pick one separator and apply it to the
title template, the footer and the corrections line in one change.

## 2026-12-06 — daily scan

- checked 22, reachable 22, failing 0, changed 0. Claude (https://claude.ai/) answers 403 to the bot UA (documented bot wall, liveness-only; not a dead link). Build 114 routes / 22 tools / 17 prompts, verify PASS (2727 links, 0 errors). Live: / 200, /api/tools.json 200, /llms.txt 200, /sitemap.xml 200. No edits to data/tools.json.
## 2026-12-08 daily scan and operator pass

**Pulse.** 22/22 vendor URLs reachable, 0 failing. Claude answers 403, the documented bot wall, and is recorded as alive. Site QA on the 22 tool build: 115 pages, 2,727 links, 0 errors, 0 warnings.

**Three changed pages, each read.** Mistral Saba is the same 17 Feb 2025 launch page: 24B, API plus local deployment inside customer premises, proprietary terms unchanged, so only `tested_on` moved to 2026-12-08. ElevenLabs reorganised its homepage around Creative, Agents and API and lists Eleven v4; the page states no price and no Arabic specific terms, so the entry stays queued with no tested date. HUMAIN Voice repeats its 19 Nov 2026 launch claims: Najdi and Hijazi support, HUMAIN-Voice-Lite-80M under Apache 2.0, and no published platform pricing, so its entry is unchanged and stays queued.

**Queued add.** Voho Saudi Chat 4B is now in the directory as queued. It is a 4B fine tune of Qwen3 4B Instruct published 20 September 2026, Apache 2.0 including its training data, tuned to answer in spoken Najdi at phone call length. The model card reports 89.8% of 400 held out replies classified as Gulf by MARBERTv2 against 62.3% for the base model. That figure is the vendor measurement, it lives in evidence only, and the tool carries no Ayar score.

**Deployed.** This entry ships with the tools change through `ops/publish.sh`. The live build is read back after the deploy in the run report.

## 2026-12-09 daily scan and operator pass

**Pulse.** 41/41 vendor URLs reachable, 0 failing, 1 changed. Site QA before edits: 193 pages, 4,523 links, 0 errors. Postiz: 4 integrations live (X, LinkedIn, Instagram, Facebook).

**Changed page read.** ElevenLabs rebuilt its homepage and now publishes a full pricing page, which yesterday's note recorded as absent. Read today: Free $0, Starter $6/mo, Creator $22/mo ($18.33 on annual), Pro $99, Scale $299, Business $990, TTS billed 1 credit per character. Prices are USD and no SAR figure is published, so the field records the dollars and says so. Access now reads API plus studio plus voice agents. `tested_on` moves to 2026-12-09; the tool stays queued with no score.

**Queued adds, all three read at source.** ASL 4B from SAAI: Apache 2.0, 4B on Qwen3.5, card created 26 August 2026, tuned with stated emphasis on Saudi dialect and local institutional context, benchmarks are the publisher's own. NAMAA Saudi TTS: MIT, Chatterbox multilingual base, Saudi dialect voice, card names its own limits (tashkeel affects pronunciation, numeric normalisation unfinished), created 27 January 2026. Bayan from Inception42: launched at GITEX on 8 December 2026, Emirati and Gulf ASR plus TTS for government and enterprise, no published price. The Inception42 site answers a Cloudflare block page to both camofox and the bot-screen Chrome (Ray a6711d782dfdc630), so its launch facts come from a dated press report and the entry says so. None carries a score.

**Skipped, with the reason.** A secondary aggregator reported a TII "Falcon 3.0" release. The TII primary page lists Falcon-H1, Falcon-E, Falcon-Emirati, Falcon-ASR, Falcon-OCR-Arabic, Falcon Perception and H1R 7B, and no Falcon 3.0, so nothing was added. A blog-sourced 27B Arabic-and-code model and an unattributed report of a Saudi model on MiniMax architecture were also left out: no primary source, and humain-m3 already covers the MiniMax-commissioned Saudi case.

**Fixed during the eye pass.** Rendering the new tool pages from a served copy showed the score value column at 54px, which wrapped the Arabic "غير متاحة" onto two lines on every tool page. `.score .val` is now 78px with `white-space:nowrap`; measured before 54x48 two lines, after 78x24 one line, on both 1440 and 390, with no horizontal overflow and the numeric values ("75.4%", "51%") still single line in the same column.

**Open item.** The Arabic tool pages still print English in three data fields: country, licence and price. The schema has no `country_ar`, `licence_ar` or `price_sar_ar`, so the Arabic table shows "Open weights on Hugging Face; self-host" in the middle of an Arabic page. Owner: this seat. Action: add the three Arabic fields with a build-time no-silent-fallback check, like the prompt and evidence fix, then fill them for all 44 tools in one pass.

**Deployed.** Ships through `ops/publish.sh`; the live build is read back below.

## 2026-12-10 daily scan and operator pass

**Pulse.** 44/44 vendor URLs reachable, 0 failing. Canva answers 403 (the documented bot wall) and qwen.ai answered HTTP 500 to the plain extractor; both were re-read live through the camoufox route in `ops/fetch_blocked.py`. Pre-run site QA: 196 pages, 4,783 links, 0 errors. Postiz: 4 integrations live.

**Seventeen changed pages, each opened and read.** Material updates, all with the date moved to 2026-12-10: ElevenLabs restructured the homepage around ElevenCreative, ElevenAgents and ElevenAPI, with TTS API models supporting 29+ languages and Eleven v4 (Sep 2026) as the newest voice model. Qwen lists Qwen4-Max, released 2026/11/16, on a 2.4-trillion-parameter backbone with a one-million-token context, and an OpenAI-compatible API. Llama 4 Scout's Hugging Face metadata re-read confirms license:other with the Llama 4 Community License, gated: manual, lastModified 2025-05-22. Grok's footer now reads 2026 SpaceX Super Intelligence LLC, plans cover Grok Chat, Grok Build and Grok API access, and third-party models in Grok Build are billed separately. Azure Speech now claims audio captioning in more than 100 languages and generally available voice agents with HD v3 voices. Google Speech-to-Text headlines over 125 languages against 85+ in the body, keeps V2 at $0.016 per minute and advertises up to $300 in free credits. Google Text-to-Speech adds Gemini-TTS, steerable by natural-language prompts in 75+ locales. Azure Translator describes NMT plus foundation models such as GPT-4o for tone, gender and style, with a free tier in the FAQ. Microsoft Copilot's page now documents Copilot Code and Copilot Autopilot in Private Preview and shows no price, so the field records both readings. Notion's page shows per-seat credit allowances (1,500 Standard, 500 Select) instead of a dollar price, so the field records both readings. Grammarly shows Pro at $12 and states it is now part of Superhuman. LangGraph's FAQ keeps MIT and adds the hybrid option whose data plane stays in the customer VPC. GitHub Copilot publishes Free $0, Pro $10, Pro+ $39 and Max $100 per user per month with credits at 1 credit = $0.01. Cursor's page reads Cursor branding with a model picker through Composer 2.5 and no price, and the Grok Build rebrand notice recorded on 2026-12-06 did not re-appear; both readings are kept. Canva's page presents Cora as the assistant. Mistral Saba is unchanged: 24B, API plus local deployment inside customer premises.

**Queued add, one tool, two sources.** Qwen4-35B-A3B: Apache 2.0, not gated, created 3 December 2026 and last modified 8 December 2026, read through the Hugging Face API, plus an independent third-party run (Scota, 6 December 2026) of eight Arabic tasks on a 36 GB Mac. Dialect prompts mixed foreign words into Arabic replies with thinking on and cleaned up with thinking off; the card lists no supported languages. The third-party run is evidence, not an Ayar score, and the tool stays queued.

**Independent read added to falcon-emirati.** Rest of World (7 December 2026) reports the 6 October release, the Alyah comparison (institute chatbot 82%, a small Saudi model 77%, Alibaba 75%, Meta 70%) and the institute's own almost 85% claim, and quotes an independent researcher that a benchmark funded by the model's funder is not an independent score. That caveat is now on the record beside the vendor's 84.83%.

**Skipped, with the reason.** A Beijing Post item on a Saudi model built on the MiniMax architecture is already covered by humain-m3. The Voho launch post and the Arabic and English Scota versions of the Qwen test add no new company. Nothing else in the search pass had a primary source.

**Data hygiene.** The backup of `data/tools.json` before the write is `ops/reports/tools.json.bak-2026-12-10`. Added copy was checked programmatically for em dash, en dash and spaced hyphen: zero hits. Every new evidence row carries `claim_ar` and `value_ar` so the Arabic pages do not fall back to English. Build: 196 routes, 45 tools, 17 prompts; verify PASS (4,808 links, 0 errors); audit 0 failures. Directory totals: 45 tools, 27 sourced, 3 verified, 15 queued.

**Deployed, proven live.** Through `ops/publish.sh` twice (tools write, then the falcon-emirati row); the Vercel CLI token is still unavailable, so both releases rode the git integration. Live build `2026-12-10T04:25:07Z` read back from the served page; `/api/tools.json` returns 45 rows including qwen4-35b-a3b; `/tools/qwen4-35b-a3b/` and the falcon-emirati page read 200 with the new rows in them. Three newsletter lines drafted to `ops/reports/newsletter-lines-2026-12-10.md`.

**Open items, carried.** The Arabic tool pages still print English in the country, licence and price fields (from 2026-12-09; the schema has no Arabic variants yet, and today's new tool follows the same schema). The Vercel CLI token still needs a human `vercel login`.
