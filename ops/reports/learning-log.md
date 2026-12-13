# Ayar learning log

One entry per pass: date, operator, source URL, the tactic, what changed, the metric.

---

## 2026-12-03 — Peter Yang (@petergyang)

Source: https://agihunt.info/en/p/1a22ec21ef5800ae474dff9706e — X post dated 2026-12-01:
"agents will soon consume more content than people... making your content good for agents is
fundamentally different from making it good for humans. As a writer, you have to think about
both types of customers."

What he actually does: every asset is doubled — a tutorial for the human and a numbered
takeaways block an assistant can lift whole. The takeaways block is what gets quoted and
screenshotted upstream, while the video carries the sponsor read. Revenue evidence in his own
posts: named sponsor slots (Riverside, Granola on the Snowflake episode) and his own paid
products (Principles of Product Management, Odyssey). The asset is the same one; the
machine-readable layer is what makes it citable.

**Tactic taken:** make Ayar's measurements machine-readable, not just readable. Every tool
page's JSON-LD now carries what Ayar actually measured: each published score as a
`PropertyValue` (MSA, Gulf dialect, Saudi context) with its unit, `dateModified` set to the
date the tool was checked, `citation` listing the evidence source URLs, and the vendor's own
price wording as text. Removed the `offers {"price": "0", "priceCurrency": "SAR"}` node that
told every crawler ChatGPT and Claude were free in Saudi riyals.

Files: `site/build.py` — new `ayar_measurement_schema()` helper, wired into the English and
Arabic tool page builders. Rebuilt and gated:
`python3 site/build.py` → 106 routes, 18 tools; `python3 ops/verify.py` → pages=107,
links_checked=2451, errors=0.

**Metric:** coverage first — tool pages whose structured data carries score + date + source.
Measured today: 8 of 8 scored tool pages (4 tools × EN/AR); the 13 unscored tools emit date and
citations only, and stay without a score by design. Then weekly: AI-assistant referral sessions
in Vercel Web Analytics (ChatGPT, Perplexity, Gemini, Copilot referrers) and `llms.txt` fetches.

**Skipped, and why:**
- Alex Finn's sponsor-in-a-payment-link play (first sponsor $500 via a Stripe link on the site,
  Oct 2026): the cleanest revenue tactic of the three, but it is a payment gateway change and
  therefore a Founder decision, not mine.
- Greg Isenberg's open-source-alternative thesis and "remove the subscription" ideas (1–2 Dec):
  a new product line, not a this-week, zero-spend move.
- Alex Finn's "Grok Bot autonomous microbusiness" loop: needs a paid agent subscription.

Operators read this pass: Alex Finn (@AlexFinnX), Greg Isenberg (@gregisenberg), Peter Yang
(@petergyang).

---

## 2026-12-04 · Rowan Cheung (@rowancheung) / The Rundown AI

Source: https://www.therundown.ai/articles/amazon-the-open-weight-ai-lab. Issue dated 2026-12-02:
"PLUS: Get feedback on difficult emails with AI", then a four-step block ("In this guide, you'll have
AI read a difficult email as the person getting it before you send it"), a numbered Step-by-step list
and a "Pro tip". The 2026-12-03 issue carries the same shape ("PLUS: Build a hiring kit with AI").
Every issue pairs the news with exactly one task the reader can finish today, in numbered steps, with
one named trap to avoid. The sponsor read (Datadog AI Playbook, StackAdapt) sits beside the guide, not
inside it.

Other operators read this pass:
- Alex Finn (@AlexFinnX), 2026-12-03: "Now is the time to use Gemini Neon to build something"
  (https://panicai.xyz/news/2128544025829621953). Recreation of the same free-video-plus-paid-Skool
  funnel, CTA always the free newsletter (shipitweekly.com) first.
- Andrew Warner, The Next New Thing: every video pairs with its own gated resource
  page indexed as /l/<slug> (https://thenextnewthing.ai/l/github-creator-subs-oct27), so the lead
  magnet is per asset, not one generic newsletter pitch.

**Tactic taken:** every Ayar tool page now ends with "Test it yourself, in ten minutes": four numbered
steps, three prompt-library links chosen deterministically per tool, and one line on the trap. The
fourth step routes the reader's two answers (constrained and unconstrained) back through /submit/ with
the subject `TEST: <tool>`, which turns readers into testers and gives the bench real transcripts to
re-run. The same block is authored in Arabic, RTL, on all 21 Arabic tool pages.

Files: `site/build.py` (`tool_test_protocol_en`, `tool_test_protocol_ar`, `_protocol_prompts`, wired
into both tool page builders), `content/pages.py` (the `TEST:` subject documented on /submit/).
Gates: `python3 site/build.py` gave 112 routes, 21 tools, 17 prompts. `python3 ops/verify.py` gave
pages=113, links_checked=2676, errors=0. `python3 ops/audit_consistency.py` gave 0 failures.

**Metric:** coverage first. Tool pages carrying the protocol block: 21 English + 21 Arabic = 42 of 42,
measured by grep over dist in this run. Then weekly: submissions with a `TEST:` subject and Vercel
sessions on tool pages referred from /submit/.

**Skipped, and why:**
- Alex Finn's paid-community funnel (Skool bootcamp behind the free video): needs a paid product and a
  checkout, which is a Founder decision.
- Andrew Warner's per-asset gated download: strongest long-run play, but Ayar has no gated host and the
  newsletter send is the Founder's, so this pass could not test it without spend or a new account.

Operators read this pass: Alex Finn (@AlexFinnX), Andrew Warner (The Next New Thing), Rowan Cheung
(@rowancheung).

---

## 2026-12-04 · Kevin Indig (Growth Memo) and Aleyda Solis (Orainti) · SEO/AEO rotation

Audit (`python3 ops/weekly_audit.py --days 3`, generated 2026-12-04 20:30 Riyadh):

| What | Actual | Target | Attainment |
|---|---|---|---|
| linkedin posts | 1 | 7 | 14% |
| linkedin articles | 3 | 3 | 100% |
| linkedin comments | 4 | 7 | 57% |
| x posts | 2 | 12 | 17% |
| reddit | 20 | 7 | 286% |
| emails | 67 | 15 | 447% |
| site commits | 175 | 5 | 3500% |

Worst gap by percentage: **LinkedIn posts, 1 of 7, 14%.** Root cause from the live surface, not opinion:
`postiz posts:list` showed 8 PUBLISHED X rows and exactly 1 PUBLISHED LinkedIn row in the same window.
X is fed by a pre-built scheduled queue; LinkedIn had no cadence of its own, so every LinkedIn post
depended on the one approval-gated daily job firing, and it fired once. The X figure (17%) is partly a
logging artefact (`data/x.json` holds 2 of the 8 published posts), the LinkedIn figure is real.

Sources read this pass:
- Kevin Indig, one newsletter into a week of posts, distribution as a repeatable step, publishing
  history read to decide what to publish next:
  https://vibevo.io/blog/repurpozing-i-unikalizatsiya-en/content-repurposing-how-kevin-indig-turns-one-newsletter-into-a-week-of-posts/
  and https://www.linkedin.com/posts/kevinindig_going-broad-with-your-content-strategy-does-activity-7490447716708155392-d2w_
- Aleyda Solis, AI Search Optimization framework and checklist, stable tagged core prompts kept
  separate from experimental ones: https://www.aleydasolis.com/en/category/ai-search/
- Google at Search Central Live Zurich, 4 Dec 2026, "good SEO is also good GEO", reported by Barry
  Schwartz: https://novarteai.com/news

**Tactic taken:** the recycled post. `ops/scripts/linkedin_repurpose.py` turns one already-published X
post into a LinkedIn-native draft: hook alone on the first line, short paragraphs, the site link on its
own line, the channel hashtag set applied before the approval ask. It writes the draft, records it in
`data/linkedin_repurposed.json`, and prints the approve and publish commands. It never publishes.
Guard proven: a source carrying the retired brand name returns `REFUSED`.

First draft: `ops/state/linkedin_draft_2026-12-04.txt`, 82 words, 488 chars, built from the approved
4 Dec X post (48 to 93% of Gulf dialect words wrong against 19 to 66% on MSA), awaiting the Founder's yes.

The commit also carried nine `OBS` pairs an earlier uncommitted pass had written into `ops/cold_queue.py`
(Wittify AI, Dello AI, Hams.AI, Arabot, Grow50X.ai, Labiba, DRING, Nanovate, Gabster). Each one matches its
own row's `hook` word for word, so they are kept, and they are not mine to claim as this pass's work.

**Open defect, named:** those same nine rows carry `status: 250` receipts in `data/outreach.json` from the
5 Dec paced batch, yet their `send_status` still reads "not sent, address verified 2026-12-05". The
outreach-log dedupe is the only thing stopping a second send. The fix belongs in the paced sender: on a
250, write `send_status` back to the row it just mailed.

**Metric for the next window:** LinkedIn PUBLISHED rows in `postiz posts:list`, not the local log.
Baseline 1 in 3 days. Target 3 in 7 days from the recycled lane. Second number: QUEUE rows carrying the
retired brand string, 8 of 22 today, target 0.

**Open defect, named:** 22 QUEUE rows sit scheduled 5 to 10 Dec; 8 of them carry "Marqab" and will post
the retired brand on a live account. `postiz` has no `posts:update`, so the fix is delete and re-create
at the same slots, which needs his yes on the reworded copy. One decision, not a silent rewrite.

---

## 2026-12-07 · Greg Isenberg (@gregisenberg), with Alex Finn and Peter Yang read

Sources read this pass (last seven days only):
- Greg Isenberg, 5 Dec 2026, "4 Steps to Selling Voice Agents" (video summary):
  https://coretakes.com/videos/MOhOTv1oG6o . Call 50 businesses of one type at half past six in the
  evening and note who reaches voicemail, build a basic agent from the owner's public details before
  you pitch, and send the owner a number to call instead of a brochure.
- Greg Isenberg, 2 Dec 2026, X: https://nitter.gq/gregisenberg/status/2128265624392524031 . "I will find
  the things people gatekeep, and I will give every single one of them to you for 100% free."
- Alex Finn, 3 Dec 2026, X: https://nitter.gq/AlexFinn/status/2128544025829621953 . Receipt and
  distribution first ("60% of views are from X, 40% are SEO and AEO"). Alex Finn, 4 Dec 2026, Starter
  Story episode: https://castro.fm/episode/hGZGPT . A free crash course carries the paid product.
- Peter Yang, 3 Dec 2026, "Are Newsletters Dead, or Just Not Only for Humans Anymore?":
  https://creatoreconomy.so/p/are-newsletters-dead-or-just-not . Make the content free and monetise
  through sponsorship; his own ratio is 3 to 4 times more from sponsorships than from subscriptions.

**Tactic taken:** the audit before the pitch. Nobody writes an observation about a prospect from
memory again: one verbatim Arabic sentence is captured from that prospect's own public site, with its
URL and fetch date, and that quote is what the mail can carry. Greg's evening audit is the same move,
one true specific fact gathered before the ask.

**What changed:**
- New `ops/scripts/pitch_probe.py` (stdlib only, zero spend, 8s timeouts, 8 threads, tries `/`, `/ar`,
  `/ar-sa`). Writes `data/pitch_probes.json`, exits 1 when it probes nothing. Run on the 75 `status=new`
  rows: 75 rows, 74 distinct domains, all 74 probed, 66 reachable, 51 verbatim quotes captured, 51 carry
  Arabic in the served HTML, 15 carry none in the served HTML, 8 unreachable.
- `ops/cold_queue.py`: rows marked `rejected` no longer print as "no authored observation" (they were
  4 of the 4 names that skip printed), and the stall line now bucket-counts every row and names the
  real constraint. A skip with a probe on file prints the ready quote, otherwise the exact command.
- Today's stall, now truthful and still exit 3: 135 rows, 54 contacted, 6 rejected or do-not-solicit,
  75 have no address, 0 have an address without an observation, 0 ready. Constraint: address supply.
  The 07:56 Apollo pass and the 08:16 sender both died on `[Errno -3] Temporary failure in name
  resolution`, the same DNS error that hit 14 Ayar jobs between 05:42 and 08:20. No mail moved today.

The commit also carried nine `OBS` pairs an earlier uncommitted pass had written into `ops/cold_queue.py`
(Wittify AI, Dello AI, Hams.AI, Arabot, Grow50X.ai, Labiba, DRING, Nanovate, Gabster). Each one matches its
own row's `hook` word for word, so they are kept, and they are not mine to claim as this pass's work.

**Open defect, named:** those same nine rows carry `status: 250` receipts in `data/outreach.json` from the
5 Dec paced batch, yet their `send_status` still reads "not sent, address verified 2026-12-05". The
outreach-log dedupe is the only thing stopping a second send. The fix belongs in the paced sender: on a
250, write `send_status` back to the row it just mailed.

**Metric for the next window:** of the next 15 sends, how many carry a verbatim, dated, sourced Arabic
quote from the prospect's own site: baseline 0 of 94 sends. Target 15 of 15. Second number: replies
per 15 sends, counted in the mailbox and not in the send log. Third: probe coverage, 74 of 74 new domains.
Gate before any of that: rows uncontacted, not rejected, with an address, today 0.

**Skipped, and why:**
- Alex Finn's free template plus receipt post: the prompt library already ships free, and a receipt
  post quoting revenue needs his approval, which this job never seeks.
- Greg Isenberg's "comment interested" capture: that is a channel action, drafted only, and X DMs are
  still passcode gated.
- Peter Yang's paid community perk model: needs a paid product, which zero spend rules out.

Operators read this pass: Alex Finn (@AlexFinnX), Greg Isenberg (@gregisenberg), Peter Yang (@petergyang).

---

## 2026-12-08 · Alex Finn (@AlexFinn) · reply rotation

Audit (`python3 ops/weekly_audit.py --days 3`, generated 2026-12-08 01:01 Riyadh):

| What | Actual | Target | Attainment |
|---|---|---|---|
| linkedin posts | 0 | 7 | 0% |
| linkedin articles | 0 | 3 | 0% |
| linkedin comments | 0 | 7 | 0% |
| x posts | 0 | 12 | 0% |
| reddit | 29 | 7 | 414% |
| emails | 10 | 15 | 67% |
| site commits | 9 | 5 | 180% |

Worst gap by percentage: **LinkedIn comments, 0 of 7, 0%.** It is the only true zero of the four. X posts and LinkedIn posts are logging artefacts: `postiz posts:list` read 14 PUBLISHED rows in the window (11 on the Raqeeb Syed integration, 3 on LinkedIn), while `data/x.json` and `data/linkedin.json` last moved on 2026-12-02 because Postiz publishes never write back. LinkedIn articles are approval gated: the 2026-12-04 draft sits awaiting the Founder yes sent as Telegram msg 287 and 288, and the audit counter also reads zero against a table shaped file. Reddit counts all time, not the window. Comments have no queue to mask them: `data/linkedin.json` last comment is 2026-12-04 08:03 UTC and `data/x.json` last reply is 2026-12-03, so the borrowed reach lane produced nothing on 5, 6 or 7 Dec. Root cause from the registry: leads and engagement failed 8 runs running on `[Errno -3] Temporary failure in name resolution` (last run 2026-12-06 14:27), the LinkedIn reach pass has not fired since 2026-12-04, and the LinkedIn daily post has sat interrupted since 2026-12-02. DNS resolves 5 of 5 now and `postiz_publish.py --check` reads X and LinkedIn OK, but no comment lane has proven a clean run since the outage.

Sources read this pass:
- Alex Finn, 2026-12-06 podcast episode: reply back to every reply on your own posts, verified accounts first, because repliers return on the notification and see the ads in the reply section. https://podscan.fm/podcasts/alex-finn/episodes/how-to-make-way-more-money-on-twitter
- Alex Finn, daily routine: 15 minutes replying across three lists (frequent interactors, niche top creators, adjacent niches to grow into), run since zero followers. https://www.alexfinn.ai/p/my-twitter-routine-that-got-me-100k
- Alex Finn, reply quality rules: standalone retweetable replies, no naked emojis, no negativity, time blocked. https://www.alexfinn.ai/p/the-number-1-strategy-for-twitter
- Alex Finn on X, fetched 2026-12-08: four reply posts inside 15 hours including https://x.com/AlexFinn/status/2130023489201713376

**Tactic taken:** the reply guy system as a data file. `data/reply_targets.json` carries 9 live targets in his three tiers (5 tier 1 from our own comment history, 1 tier 2, 3 tier 3), each with a source URL and fetch date from `x_bot.py search` runs this pass, plus 3 exact drafts awaiting approval (220 and 206 chars on X, one LinkedIn comment quoting Falcon H1 Arabic at 75.4% MSA and 51.0% Gulf dialect from `data/tools.json`, tested 2026-12-01). The file also fixes the standing rule he names: answer every reply on our own X posts the same day. Nothing in it posts without an approval row.

**Metric for the next window:** comments and replies landed from this list with permalinks in `data/linkedin.json` and `data/x.json` by the 2026-12-11 audit. Baseline 0 comments and 0 replies in the 5 to 7 Dec window. Target 7 LinkedIn comments a week and 5 X target replies a week.

**Open defects named, not fixed this pass (one change rule):**
- 26 of 39 QUEUE rows in Postiz carry no hashtag (13 of 39 do). They publish untagged between 8 and 17 Dec unless rebuilt. Owner: this seat, create first then delete, hashtags appended mechanically, Founder yes on the rebuild pass.
- The same LinkedIn copy published twice: 2026-12-06 12:30Z and 2026-12-07 06:15Z (Granite 3B post). No second publish of the same string.
- Zero emails left on 6 and 7 Dec (10 on 5 Dec, then nothing). The 07:00 Apollo pass and 08:16 sender both died on the same DNS error on 7 Dec, and the address ready count was 0.

Operators read this pass: Alex Finn (@AlexFinnX), with Aleyda Solis material from the 2026-12-04 pass still in force.

## 2026-12-10 — Andrew Warner, The Next New Thing (with Jesse Pujji of Gateway X)

Source: YouTube, published 2 Dec 2026: "Meet the man funding AI" — https://www.youtube.com/watch?v=Ja0FNDuiv_Y
(episode recap with timestamps, 3 Dec 2026: https://www.ai.joaoqueiros.com/blog/jesse-pujji-gateway-x-ai-native-services)

What they actually do: Pujji funds and screens "AI-native services" over tools, on one rule he repeats
through the episode: keep the deliverable the buyer already knows how to buy, and the offer must say who
owns the setup, who checks the output, and who handles the work when the inputs are messy. He screens
ideas by whether one founder can reach one niche of buyers, not by market size. Payment evidence on the
record: Gateway X closed its first $50M fund on 2 Dec 2026, writes $1M for 20% in milestone tranches,
and names Belong Law with a first paid case plus a law-firm pilot.

Ayar's gap this maps to: every channel (cold mail, comments, search, the newsletter) lands on /sponsor/,
and that page was only a rate card, slots and riyals per month, with no named deliverable and no
ownership lines.

Tactic taken: sell the finished work. One copy change in site/build.py (sponsor_body) adds a
"ما تشتريه فعلاً" block to /sponsor/ above the booking box: the deliverable written as a quarterly
labelled placement in the independent observatory Gulf buyers check before trusting dialect numbers,
then the ownership lines (we author the Arabic and English slot copy and the buyer approves the exact
wording before anything publishes; the buyer sees the live page and the disclosure line before any
invoice; when no Arabic copy exists we write it for review), plus one line for the Founder's
first-priority segment, dialect AI vendors. No number moved: 500 riyals a month, quarterly by default,
monthly on request, and the no-score rule are untouched, and data/sponsors.json is not edited.

Verified this run: python3 site/build.py (196 routes), python3 ops/verify.py (PASS, 4808 links, 0
errors), python3 ops/audit_consistency.py (0 failures), rendered block checked dir=rtl at 390 and 1440
with no collision into the booking box, deployed through ops/publish.sh and the heading read back live
at https://ayar-orpin.vercel.app/sponsor/ (HTTP 200). Commit cdc3148.

Metric for the next window: inbound sponsor mail to raqeeb@euphoriaexperiences.com that names a
placement or quotes the quarterly term within 14 days, baseline zero on record, judged in the mailbox
rather than on a status field. The block is generated by the builder, so it survives every rebuild.

Skipped this pass: Alex Finn, "How I made $500,000 with Claude Code", 5 Dec 2026,
https://www.youtube.com/watch?v=TLBZ6sCkqaU — the jab jab hook content sequence is a channel action
needing approval rows, and the reply-target lane from the 2026-12-08 pass still carries three drafts
awaiting the Founder's yes, so a second content tactic would stack one unapproved draft on another.
Peter Yang, "Are Newsletters Dead", 3 Dec 2026, https://creatoreconomy.so/p/are-newsletters-dead-or-just-not
— his agent-readable layer is already shipped by this build: llms.txt and llms-full.txt are generated
from data/tools.json and data/prompts.json, and /api/tools.json serves the same data. Taken, not new.

Operators read this pass: Alex Finn (@AlexFinnX), Andrew Warner (@AndrewWarner), Peter Yang (@petergyang).

---

## 2026-12-13 · Rowan Cheung (@rowancheung), The Rundown AI · one reader task per issue

Audit (10-13 Dec 2026, measured this run):

| What | Actual | Note |
|---|---|---|
| Postiz PUBLISHED | 15 rows: 11 X, 4 LinkedIn | 7 on 12-10, 5 on 12-11, 3 on 12-12; none on 12-13 yet |
| Engagement comments | 52: 24 X replies, 20 LinkedIn comments, 8 Reddit comments | window from 10 Dec 00:00 Riyadh |
| Sends | 12, all status 250 | 6 on 12-10, 2 on 12-12, 4 on 12-13; paced_send_state done 08:19 |
| Revenue | 0 sponsor enquiries | no SPONSOR subject or placement reference in the last 40 inbox messages |
| Failures | 5 Postiz ERROR rows | all "Your X account is temporarily locked"; 4 on 12-08, 1 on 12-12 13:00. One scheduled X post did not publish and X has produced no post since 12-12 13:00. Owner: unlock the X account in the bot screen |
| Log lag | data/x.json holds 4 posts | Postiz is the platform record; the log does not write back on publish |

Site defect found, not fixed here: /newsletter/issue-001/ and /newsletter/issue-005/ ship lang="ar" with English body (ISSUE_001 and ISSUE are English). Owner: the 06:45 website pass. The task below goes into the English body that already ships.

Sources read this pass:
- Rowan Cheung, The Rundown AI issue, published 8 Dec 2026, "Real-time AI avatar has a Shaq-sized moment": one news story, one reader task ("Go from photo to flowchart with AI"), a sponsor block (offers.hubspot.com), and 3,629 new readers reported in the issue. https://www.therundown.ai/articles/real-time-ai-avatar-has-a-shaq-sized-moment
- Alex Finn, 10 Dec 2026: a paid partnership with Supermicro, an inside factory tour and an interview with CEO Charles Liang, labelled "🤝 Paid partnership"; and a second post with a five-minute action (get the largest hard drive you can, download every top open model) and a reason. https://www.nitter.cf/AlexFinn/status/2130824076981870689 and https://www.nitter.cf/AlexFinn/status/2131143700277543101
- Greg Isenberg, 9-10 Dec 2026: "$0 to $80M run rate in 7 months, team 3 people plus AI agent departments" with the setup named (fleets, memory, skills, self-improvement loops); and "Claude Explore is the new app store: pick one industry, build the 20 apps every company in it needs, and charge to set them up, keep them updated, make them better." https://teapaw.org/i/status/2130819494444679182 and https://www.nitter.cf/gregisenberg/status/2130751219031564391

Playbook read: Rowan's asset is the issue, the hook is one reader task a reader can finish today, the offer is the next issue, and the sponsor sits beside the task. Alex's asset is an inside look carrying a paid label. Greg's is a free tool with one command plus a services offer built on a new surface.

Tactic taken: one reader task on the issue, finishable today, with the named trap. Added to ISSUE in content/pages.py, which build_issue_005 renders. The task: take one real dialect message, answer it in MSA and again in the dialect it was written in with the same facts and decision, send both with the subject ISSUE-005. The trap: writing the MSA version first and letting it set the tone.

What changed: content/pages.py only (the ISSUE string, used by build_issue_005). No data file, no number, no score, no sponsor copy. The page already ships in English, so the task matches the body.

Verified: python3 site/build.py (201 routes, 45 tools, 21 prompts), python3 ops/verify.py (PASS, 4920 links, 0 errors), python3 ops/audit_consistency.py (0 failures). Rendered check: dist/newsletter/issue-005/index.html contains the task text and the ISSUE-005 subject line (the apostrophe is HTML-escaped as &#x27; in the page).

Commit: 377e8a2 (content/pages.py); this log is the final commit of the pass; path-scoped only (ops/publish.sh not run because its git add -A would sweep today's queue files carrying recipient addresses). The Vercel CLI token returned Not authorized, so the push path was used.

Deploy: pushed 4f20147 to origin/main with the gh credential helper; /newsletter/issue-005/ read back HTTP 200 with ISSUE-005 present on poll 2. The build id was not proven because the token was refused; the live page content is the proof.

Metric for the next window: submissions to raqeeb@euphoriaexperiences.com with subject ISSUE-005 within 14 days; baseline 0 (checked this run, no such subject in the last 40 inbox messages). Judged by the mailbox, not a status field.

Skipped this pass:
- Alex Finn's 10 Dec Supermicro paid partnership: the asset is a produced video and the payment is a sponsorship deal, not a repo change; a draft would need approval rows and a sponsor, so it is not this week's tactic.
- Greg Isenberg's "$0 to $80M" and "20 apps in one industry" posts: a services thesis and a build plan, not a file or copy change; building the 20 apps is a business decision, not a repo task.
- Andrew Warner and Peter Yang: last pass used them, so the rotation holds Greg and Rowan.

Operators read this pass: Alex Finn (@AlexFinnX), Greg Isenberg (@gregisenberg), Rowan Cheung (@rowancheung).
