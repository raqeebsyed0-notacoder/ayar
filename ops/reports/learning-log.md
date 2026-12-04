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

**Metric for the next window:** LinkedIn PUBLISHED rows in `postiz posts:list`, not the local log.
Baseline 1 in 3 days. Target 3 in 7 days from the recycled lane. Second number: QUEUE rows carrying the
retired brand string, 8 of 22 today, target 0.

**Open defect, named:** 22 QUEUE rows sit scheduled 5 to 10 Dec; 8 of them carry "Marqab" and will post
the retired brand on a live account. `postiz` has no `posts:update`, so the fix is delete and re-create
at the same slots, which needs his yes on the reworded copy. One decision, not a silent rewrite.
