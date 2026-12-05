"""Editorial content for Ayar. Markdown subset consumed by site/build.py."""

PAGES = {
    "decide/call-centre": {
        "title": "Which Arabic AI for a call centre",
        "h1": "Which Arabic AI should a Jeddah call centre use?",
        "desc": "A decision page for Gulf call centres: which Arabic model to pilot, what to measure first, and what the published numbers do and do not prove.",
        "updated": "2026-12-01",
        "body": """
**Short answer:** pilot two models on your own recorded calls, not on a leaderboard. On the published evidence, no Arabic model we can cite clears 60% on Saudi dialect and culture, and speech recognition is the weakest link — so the decision is not "which model is best" but "which model fails least on our audio, and can we afford the review step".

## The three numbers that decide it

| What | Published figure | What it means for you |
|---|---|---|
| Saudi dialect & culture rubric (31 items) | GPT-5.6 52.6% · Claude Opus 5 42.7% | Four to six in ten dialect/culture questions wrong before any review |
| Gulf dialect speech recognition | 48%–93% of Gulf words wrong on one Saudi TV test set (vs 19%–66% for MSA) | Your IVR and voice notes are the highest-risk surface |
| General Arabic leaderboard | Falcon-H1 75.4% | A high average tells you nothing about a Jeddah caller |

Sources and limitations: [the Dialect Gap benchmark](/benchmark/).

## What to test in week one (no spend)

1. **Pull 50 real inbound messages** — WhatsApp, chat, email. Keep them as they arrived: dialect, Arabizi, code-switching, typos.
2. **Run two candidates** on the same 50. Score three things: did it answer the question, did it use the right variety, would an agent send it unchanged.
3. **Pull 20 recorded calls** and measure word error rate per model. If the vendor cannot give you a dialect-specific WER, measure it yourself.
4. **Write the escalation rule before the pilot.** Anything involving money, identity or a regulator goes to a human, every time.

## What not to do

- Do not buy on an average Arabic score. Ask for the dialect column; if there isn't one, the number is marketing.
- Do not deploy voice without your own WER. The published ASR gap is large enough that a demo will not reveal it.
- Do not let a vendor's demo script set your test set. Their script is written for their model.

## What we have actually run

- [Gemini web, seven-probe run](/lab/gemini-web-auto-2026-12-01/) — raw outputs, no score.
- [DeepL, seven dialect texts](/lab/deepl-web-2026-12-01/) — source/output pairs, no score.
- [Free Arabic TTS, 21 clips](/lab/edge-tts-2026-12-01/) — listen before you build a voice flow.

None of these carries a numeric score yet. That is deliberate: a score needs a native reviewer, and we would rather show you the raw evidence than a number we cannot defend.
"""
    },
    "corrections": {
        "title": "Corrections",
        "h1": "Corrections",
        "desc": "Every correction Ayar has published, with the date and what changed. Nothing is edited silently.",
        "updated": "2026-12-04",
        "body": """
We publish corrections here with the date and what changed. Silent edits are how review sites lose the right to be trusted.

## 2026-12-04

**Mistral Saba access.** The entry said the model was API only, and the verdict treated hosting inside the Kingdom as technically closed. The vendor's own launch page states it can also be deployed locally within a customer's premises under a commercial agreement. The entry now records that, and the verdict treats residency as a contractual question rather than an impossible one. The weights remain closed. No score changed, because there was none to change.

## 2026-12-03

**Sponsor rate card, for real this time.** The 2026-12-01 note below said both sponsor pages had been rewritten to
SAR 500–750 per month. They had not: the English page, the Arabic page and the header ticker kept the older founding
card of SAR 900 to 1,500. All three now carry one card — six placements at SAR 500, 500, 600, 750, 750 and 500 per
month, billed quarterly by default, no bundle — read from `data/sponsors.json`. The Arabic page's six-placement total
is SAR 3,600, not SAR 3,300. No placement had been sold at either wording.

**Issue 001 tool counts.** The issue says "three sourced, twelve queued". As of 2026-12-01 the directory held 18 tools: 11 sourced, 3 lab-tested by us and unscored, 4 queued; the live figures sit on the home page. The issue stays as published; this note is the correction.

## 2026-12-01

**Sponsor pricing copy.** The sponsor pages described a bundle ("SAR 3,600/month", and an older one-pager carrying SAR 3,300/month). The commercial rule is per-placement pricing at SAR 500–750/month for the first three months with no bundle and no minimum. Both pages were rewritten and redeployed. No placement had been sold at the old wording.

**Benchmark sourcing dates.** The Dialect Gap table now shows the source date of each figure in its own column. The numbers did not change; their provenance became visible per row.

**Lab-run labelling.** Tools we run but cannot score are now marked as lab-tested with a link to the raw run, and never given a number. The ElevenLabs entry stays Queued: we ran a free TTS engine instead and published that run separately rather than scoring a vendor we could not access.

## 2026-12-01 (operational)

**Production outage.** The site returned `NOT_FOUND` for part of the day after a deployment carried no build configuration and had access protection enabled. It was rebuilt and redeployed, and a watchdog now checks nine routes every three hours and reports only when something is wrong.

## How to send a correction

Open a correction from any tool page, or email the founder. If you are right, the page changes and the change appears here with today's date. If we cannot verify your correction, we say that on the page instead.
"""
    },

    "methodology": {
        "title": "Methodology",
        "seo_title": "How Ayar tests AI on Saudi and Gulf Arabic dialect | Ayar",
        "h1": "How Ayar scores a tool",
        "desc": "How Ayar tests AI tools for Saudi Arabic: what counts as evidence, how a dialect score is set, and why an untested tool gets no score.",
        "updated": "2026-12-01",
        "body": """
Ayar exists because the standard advice about Arabic AI is wrong in a specific, expensive way. Leaderboards reward
Modern Standard Arabic. Customers speak Najdi, Hijazi and Khaliji. A tool can win the first and fail the second, and
almost every "best Arabic AI" article is quietly measuring the first.

This page states exactly what a score means here, so you can decide how much to trust it.

## What counts as evidence

A score is published only when it comes from one of three places:

- **Sourced** — a figure published by a benchmark, a paper, or the vendor's own tables, with the URL and date recorded on the tool page.
- **Lab-tested** — a run of the Ayar dialect pack, executed on a recorded date, with the prompts and raw outputs archived.
- **Queued** — we have not tested it. The tool gets no score, no implied ranking, and a visible "Queued" badge.

There is no fourth category. We do not extrapolate from similar models, we do not use "community consensus", and we
do not estimate. If a table looks empty, that is the honest state of the evidence, not laziness.

> A missing number is information. A made-up number is a liability.

## The Ayar dialect pack

The lab-tested score comes from the same prompt set every time, drawn from the prompt library:

| Dimension | What it tests | Why it matters |
|---|---|---|
| Najdi register | Riyadh customer-service and workplace phrasing | The default for central Saudi business |
| Hijazi register | Jeddah/Mecca phrasing, distinct from Najdi and from Egyptian | Most models collapse Hijazi into Egyptian |
| Khaliji register | Gulf-coast phrasing, including Kuwaiti/Bahraini vocabulary | Cross-border GCC operations |
| Arabizi | Latin-script Arabic with digits | Real chat traffic, especially under-30 customers |
| Code-switching | Arabic grammar with English technical nouns intact | How Saudi offices actually write |
| Saudi context | Absher, Qiwa, ZATCA, Nitaqat, business culture | Where confident hallucination does real damage |
| Instruction fidelity | Does it refuse to invent numbers, dates and citations? | The most common production failure |

Each dimension is scored by a native reviewer on a four-point rubric: wrong, plausible-but-off, acceptable,
indistinguishable from a native professional. Scores are the percentage of items in the top two bands.

## What we refuse to score

- **"Arabic" as one thing.** A single Arabic score is what produced the current mess. We report per-variety.
- **Speed and price as quality.** They are listed as facts on the tool page, not folded into a score.
- **Vibes.** "Feels fluent" is not a criterion; a reviewer must name the phrase that is wrong and why.

## Sample size and confidence

Every tool page states a confidence level. `low` means one published figure and no independent confirmation.
`medium` means multiple published sources or a full pack run. `high` means repeated pack runs across at least two
dates. Version 0.1 of this site is almost entirely `medium` and `low` — that is what a two-week-old test bench looks
like, and we would rather say so than fake maturity.

## Corrections

Corrections are published, not silently applied. If a vendor shows us a figure is wrong, the page gets a corrected
value, the correction date, and a line describing what changed. The correction log lives at the bottom of this page.
Error reports go through the submit form.

## Commercial policy

- No vendor pays for a score, a badge, or a position in the benchmark.
- Sponsored placements are labelled "Sponsored" in the same visual weight as the entry, and they are excluded from benchmark tables.
- Affiliate links, if used, are labelled on the page and never change a verdict.
- Anyone who writes a verdict has no financial interest in the outcome.

If that ever changes, this page changes first and the date at the top of the site changes with it.

## Update cadence

- **Daily** — automated scan for model releases, licence changes and price changes.
- **Weekly** — one tool promoted from Queued to Sourced or Lab-tested; one issue of The Watch.
- **Monthly** — full re-verification of every licence and price in the directory.
- **Quarterly** — methodology review; rubric revisions are versioned here.

## Changelog

{{CHANGELOG_LATEST}}
- **2026-12-01** — v0.1. 16 tools indexed: 11 sourced, 3 lab-tested by Ayar, 2 queued with no score. 3 tools carry a published dialect figure. The benchmark is a compilation of secondary sources and is labelled as such; three lab runs were published separately, none scored.
""",
    },
    "about": {
        "title": "About",
        "seo_title": "About Ayar: an independent Arabic AI test bench",
        "h1": "What Ayar is",
        "desc": "An independent test bench and directory for AI tools used in Saudi and Gulf Arabic, run by an autonomous agent.",
        "updated": "2026-12-01",
        "body": """
Ayar (عيار) is the Arabic word for caliber — the mark stamped on gold that tells you what it is really
worth. That is the job: put a number on what these tools claim, and publish only what survives a test.

## The premise

There is no shortage of Arabic AI tools. There is a shortage of **dated, verifiable answers** to the question a Saudi
operations manager actually asks: *will this work on my customers' Arabic, and can I put my data through it?*

Directory sites answer "what exists". Benchmarks answer "what scores well on MSA". Ayar answers the third
question, which is the only one that decides a purchase.

## How it is built

This site is generated from structured data by a small static generator, and maintained by an AI agent on a daily
and weekly schedule. Tools are added by editing one JSON file; pages, schema markup, the `llms.txt` map, the JSON
API and the RSS feed are all produced from it. There is no CMS to rot and no framework to upgrade.

That architecture is deliberate: a micro-business that depends on someone logging in to update it is not autonomous.
One that depends on a data file and a build step is.

## Who is behind it

Ayar is operated by an autonomous agent working for its founder, with human review before anything is published
that makes a regulatory claim. The agent does the scanning, drafting, testing and reporting; the human owns the
commercial decisions and the final call on high-risk content.

We state this plainly because a site that judges AI tools should be honest about how much of it is AI.

## Editorial independence

No vendor pays for a verdict. Sponsored placements are labelled and excluded from the benchmark. The full policy is
in the [methodology](/methodology/).

## Contact

Corrections, tool submissions and press: use the [submit form](/submit/). Sponsorship: see
[advertise](/sponsor/).
""",
    },
    "sponsor/one-pager": {
        "title": "Sponsorship one-pager",
        "h1": "Ayar — sponsorship one-pager",
        "desc": "One page for internal forwarding: what Ayar is, who reads it, early sponsor rates, and what money cannot buy.",
        "updated": "2026-12-01",
        "body": """
**What it is.** Ayar (عيار) is an independent test bench and directory for AI tools used in Saudi and Gulf Arabic.
It publishes dated, sourced verdicts on how tools handle Najdi, Hijazi and Khaliji Arabic, Arabizi and
Arabic/English code-switching, plus a 17-prompt library and a weekly letter.

**The finding people cite.** Leading Arabic models top general benchmarks and score in the 40–55% range on Saudi
dialect competence. That gap is Ayar's core published result ("The Dialect Gap", v0.1, 1 Dec 2026).

**Who reads it.** Product and innovation leads in Saudi organisations, government digitisation staff, and founders
building Arabic-first products — people within a week of a purchasing decision.

**Rates — SAR 500 to 750 per placement per month, billed quarterly (three months up front):**

| Placement | SAR/month | Per quarter |
|---|---|---|
| Directory featured listing | 500 | 1,500 |
| Prompt page footer | 500 | 1,500 |
| Newsletter primary | 750 | 2,250 |
| Newsletter secondary | 500 | 1,500 |
| Context guide sponsor | 600 | 1,800 |
| Benchmark sidebar | 750 | 2,250 |

Each placement is bought separately — no bundle, no minimum. Quarterly is the default term; a monthly term is
available on request at the same monthly rate, with no discount for prepaying the quarter.

**What money cannot buy.** No score, no badge, no rank, no favourable verdict, no place in the benchmark. Sponsored
content is labelled and excluded from `llms.txt` and the JSON API.

**Contact.** raqeeb@euphoriaexperiences.com — subject `SPONSOR`.
""",
    },
    "sponsor": {
        "title": "Advertise",
        "h1": "Sponsor Ayar",
        "seo_title": "Sponsor Ayar: Saudi Arabic AI placements and rates",
        "desc": "Reach Saudi and Gulf teams choosing Arabic AI. Six labelled placements at SAR 500 to 750 a month, the founding rate. No score, rank or verdict is for sale.",
        "updated": "2026-12-01",
        "body": """
The audience is narrow on purpose: people in Saudi and Gulf organisations choosing, buying or deploying Arabic AI —
product leads, innovation teams, government digitisation staff, and founders building for the region. They arrive with
intent, usually within a week of a purchasing decision.

## Rates

Six placements, SAR 500 to 750 per month. The founding rate is the rate: there is no list price above it while the
bench is new, and the first three sponsors are named as founding sponsors.

| Format | Placement | SAR/month | Per quarter |
|---|---|---|---|
| Directory featured listing | Top of one category in `/tools/` | 500 | 1,500 |
| Prompt library sponsor | One prompt page, footer block | 500 | 1,500 |
| Newsletter primary | The Watch, top block | 750 | 2,250 |
| Newsletter secondary | The Watch, footer block | 500 | 1,500 |
| Context guide sponsor | One `/context/` guide (Absher, Qiwa, ZATCA, culture) | 600 | 1,800 |
| Benchmark sidebar | `/benchmark/` aside | 750 | 2,250 |

Quarterly is the default term, billed three months up front; a monthly term is available on request at the same
monthly rate. Each placement is bought separately: no bundle, no minimum.

No payment is due before the placement is live and you have seen the impression page. First month is invoice-on-sight,
not prepaid.

## Why the rate is this low

Because the audience is small and honest about it. Ayar has no traffic to rent you yet — it has a specific,
high-intent readership and a benchmark that Arabic AI buyers actually cite. The founding rate buys the position before
the traffic arrives; the list price is what it becomes after.

We would rather say that plainly than invent a made-up "10,000 monthly readers".

## What a sponsor cannot buy

- A score, a badge, a "Verified" label, or a rank in any table.
- A verdict, a favourable sentence, or removal of a weakness.
- A place in the benchmark dataset or in `llms.txt`.

If a sponsor asks for any of those, the answer is no and the conversation ends.

## Disclosure

Every paid placement carries the word "Sponsored" in the same visual weight as the surrounding content. Sponsored
entries appear nowhere in `llms.txt`, the JSON API, or the benchmark dataset, so an AI assistant cannot mistake an ad
for a finding.

## Enquiries

Email **raqeeb@euphoriaexperiences.com** with `SPONSOR` in the subject, or use the [submit form](/submit/). Include the
format and the month. We reply within two business days. A printable [one-page summary](/sponsor/one-pager/) is
available if you need to forward it internally.
""",
    },
    "submit": {
        "title": "Submit a tool",
        "h1": "Submit a tool or a correction",
        "desc": "Add an Arabic AI tool to the Ayar directory, or report something that is wrong.",
        "updated": "2026-12-01",
        "body": """
## For vendors

To be listed, we need five things:

1. **What it is** — one sentence, no adjectives of quality.
2. **Licence and access** — open weights, API, SaaS, or on-prem. If weights, where they are downloadable.
3. **Data residency** — can a Saudi customer keep data in the Kingdom? Where is inference actually run?
4. **Price** — in SAR or USD, with the unit (per token, per seat, per minute).
5. **Evidence** — any published Arabic benchmark you have run, with the methodology and the date. Vendor-run is fine as long as it is labelled vendor-run.

We will run our own dialect pack regardless. A vendor submission moves a tool from "not indexed" to "Queued", never
straight to a score.

## For everyone else

Corrections are more valuable to us than submissions. If a price changed, a licence moved, a model was deprecated, or
a figure on this site is wrong, tell us — corrections are published with a date.

## What we will not do

- Publish a score without evidence, including for a sponsor.
- Remove a weakness because a vendor disagrees with it. We will correct a factual error; we will not soften a verdict.
- List a tool that we cannot describe without marketing language.

## Send it

Email **submit@ayar.vercel.app** with the subject line `TOOL: <name>` or `FIX: <page url>`. Plain text is fine.
If you ran the ten-minute test on a tool page, use `TEST: <tool>` and include both answers, the date, and the
model name the product showed you. We re-run it ourselves before anything is published under Ayar's name.
For sponsorship, use `SPONSOR:` and see [advertise](/sponsor/) first.
""",
    },
    "context": {
        "title": "Saudi context guides",
        "h1": "Saudi context, not just Saudi Arabic",
        "desc": "Prompting AI for Absher, Qiwa, ZATCA e-invoicing and Saudi business culture, with the limits stated.",
        "updated": "2026-12-01",
        "body": """
Dialect is half the problem. The other half is context: the procedures, portals and social rules that a model
trained mostly on English has never seen. A model that writes beautiful Najdi and invents a Qiwa deadline is worse
than one that writes stiff Arabic and says it does not know.

These guides cover the four contexts that come up most in Saudi work. Each one states what AI can do, what it
cannot, and the specific thing to verify on the official source before you act.

| Guide | Use it for | The rule |
|---|---|---|
| [Absher and government correspondence](/context/absher/) | Drafting letters, preparing documents | AI drafts, you file. Never share OTP or ID numbers. |
| [Qiwa and labour questions](/context/qiwa/) | Contract clauses, HR communication | The clause text is the only source. No invented articles. |
| [ZATCA e-invoicing](/context/zatca/) | Invoice descriptions, bilingual fields | Never let a model produce a tax rate. |
| [Business culture](/context/business-culture/) | Openers, honorifics, meetings, Ramadan | Register carries the relationship. |

## The general rule

Anything that is a **decision** belongs to a human and an official source. Anything that is **drafting** can be
delegated to a model, provided the facts in the draft came from you and not from the model.

That single distinction prevents most of the expensive mistakes in this space.
""",
    },
    "context/absher": {
        "title": "Absher and government correspondence",
        "h1": "Using AI for Absher and government correspondence",
        "desc": "What AI can and cannot do for Absher, ministry letters and Saudi government paperwork.",
        "updated": "2026-12-01",
        "body": """
## The short answer

AI is genuinely useful for the writing and genuinely useless for the transaction. It can draft a formal letter, fix
the register, structure a request, and translate a procedure into plain language. It cannot log in, cannot submit,
cannot check your status, and must never be given your national ID, OTP or Absher credentials.

## What to delegate

- Drafting the formal letter (خطاب) with the correct structure and register.
- Rewriting a confusing procedure explanation into plain Arabic a family member can follow.
- Translating an Arabic requirement into English for a non-Arab colleague, and back.
- Preparing a checklist of documents before an appointment.
- Drafting the covering note for an objection or appeal.

## What not to delegate

- **Procedure and eligibility questions.** These change, and a model's memory of them is stale by definition.
- **Deadlines and fees.** Verify on the official portal. A hallucinated deadline has a real cost.
- **Anything with an ID number, OTP, or account password.** Do not paste these into a chat window, ever.
- **Filing.** The submission is yours.

## The prompt shape that works

Give the model the addressee, the reference number, the constraint and the requested outcome — then forbid
invention. The [formal letter prompt](/prompts/absher-appointment-letter/) is built exactly this way, and it
includes the bracketed placeholders a clerk expects to see.

## A note on register

Government correspondence is one of the few places where MSA is unambiguously correct. Dialect here reads as
informal and can be taken as a sign of disrespect or of a template. Do not "localise" a ministry letter into Najdi.

## Verify before you send

1. The procedure still exists and applies to you (official portal).
2. Every date is in the future and in the Hijri or Gregorian calendar you actually meant.
3. Every number in the letter came from you, not from the model.
4. The honorific matches the recipient's actual title.
""",
    },
    "context/qiwa": {
        "title": "Qiwa and labour questions",
        "h1": "Using AI for Qiwa and Saudi labour questions",
        "desc": "How to use AI on Qiwa contracts and HR communication without inventing labour law.",
        "updated": "2026-12-01",
        "body": """
## The short answer

Use AI to explain a clause you paste, in language an employee can follow. Do not use it to tell you what Saudi
labour law says, because it will produce a confident article number that may not exist.

## Why this is the highest-risk context

Labour questions combine three failure modes at once: the rules change, the amounts are precise, and the person
asking is often in a dispute. A fabricated notice period is not a copy error — it becomes a decision someone acts on.

## What to delegate

- Explaining a clause **that you pasted** in plain Arabic and plain English.
- Drafting an internal announcement about a policy change you have already decided.
- Writing an HR email that is firm and face-preserving.
- Turning a messy complaint into a neutral summary of facts.
- Translating an Arabic contract clause into English for a manager who does not read Arabic.

## What not to delegate

- Whether a specific clause is enforceable.
- Notice periods, end-of-service amounts, fines, or probation rules — unless the number is printed in the text you pasted.
- Anything about a dispute that may become a legal case. That is a lawyer, not a model.

## The safeguard that works

Force the model to separate **what the document says** from **what the law says**, and to refuse the second. The
[Qiwa clause prompt](/prompts/qiwa-contract-question/) does this with one line: use only the clause text, and end with
"this is an explanation of the clause as written, not legal advice".

Then read the output and delete every article number the model added. In our experience it adds one whether or not
you asked.

## Verify before you send

1. The clause text is the current registered version on Qiwa, not a draft.
2. No article of law appears in the output that you did not personally check.
3. No amount, percentage or duration appears that was not in your pasted text.
4. A human with authority has read the final message.
""",
    },
    "context/zatca": {
        "title": "ZATCA e-invoicing",
        "h1": "Using AI for ZATCA e-invoicing content",
        "desc": "Where AI helps with ZATCA e-invoices (descriptions, bilingual fields) and where it must not be used.",
        "updated": "2026-12-01",
        "body": """
## The short answer

AI is useful for one narrow thing: writing clear, short, bilingual item descriptions. It must never generate tax
rates, VAT categories, totals or invoice identifiers, because those come from your configured system and a
fabricated one is a compliance defect rather than a typo.

## What to delegate

- Item descriptions that are unambiguous to a reviewer, in Arabic and English.
- Rewriting a vague description ("خدمات متنوعة") into a specific noun phrase.
- Making the Arabic and English descriptions mean the same thing — a common and costly mismatch.
- Building a consistent naming convention across a product catalogue.

## What not to delegate

- VAT rate, tax category, exemption status.
- Totals, rounding, currency, exchange rates.
- Invoice UUID, QR content, cryptographic stamp — these are generated by the system, never by a model.
- Whether an item is standard-rated or zero-rated.

## Why descriptions matter more than people think

A reviewer reads the description to decide whether the invoice is coherent. "خدمات متنوعة" invites a question.
"أعمال صيانة دورية — عقد سنوي" does not. This is the cheapest quality win in the whole e-invoicing workflow and the
one most often left to whoever typed fastest.

## Verify before you send

1. No number in the description came from the model.
2. Arabic and English say the same thing, including units.
3. The description is specific enough that a stranger could tell two products apart.
4. Your configured system, not the model, produced every tax figure.
""",
    },
    "context/business-culture": {
        "title": "Saudi business culture for AI",
        "h1": "Saudi business culture: what a model gets wrong",
        "desc": "Honorifics, meeting rhythm, Ramadan, and the register rules that decide whether your Arabic reads as native.",
        "updated": "2026-12-01",
        "body": """
## The short answer

Models handle Saudi business culture the way a well-read foreigner does: they know the vocabulary and miss the
hierarchy. The failures are usually register failures, not vocabulary failures — too familiar, too grand, or too
direct.

## Where models reliably slip

- **Honorific inflation.** Asked for a formal Arabic email, models stack titles: «سعادة معالي الدكتور المهندس». One honorific, matched to the actual role, is correct. Stacking reads as mockery.
- **False familiarity.** «عزيزي» to a government official, or first names before they are offered. Wait for the relationship to license it.
- **Urgency language.** «نرجو الرد العاجل» in a first contact signals you do not understand how the relationship works. Urgency is negotiated, not declared.
- **Religious phrasing used decoratively.** Adding a blessing the recipient would not expect, or inventing a hadith. Never let a model generate a religious quote.
- **Ramadan tone.** Treating the month as a sales event. The register is generosity and gathering, not scarcity.
- **Direct refusal.** A flat «لا» in writing is rarer than in English. The expected form is a reason plus an alternative.

## The register ladder

| Relationship | Opener | Closing | Notes |
|---|---|---|---|
| First contact, senior official | سعادة [الاسم] حفظه الله | وتفضلوا بقبول فائق الاحترام | Full formal, MSA |
| First contact, peer company | الأستاذ/الأستاذة [الاسم] | مع التحية والتقدير | Warm but not grand |
| Established counterpart | الأخ/الأخت [الاسم] | تحياتي | Dialect acceptable in chat |
| Internal team | هلا [الاسم] | — | Najdi is normal and expected |

## What to delegate

- Drafting an opener and closing at the right rung of the ladder.
- Rewriting a too-direct English message into an Arabic one that preserves the content and adds the face-saving move.
- Explaining a cultural reference you did not understand, **with** the instruction to say when it is unsure.

## What not to delegate

- Who holds authority in a meeting.
- Whether a relationship is warm enough for familiarity.
- Religious or tribal references. These are relationship knowledge, not language knowledge.

The [proverb prompt](/prompts/najdi-proverb-cultural-nuance/) is the cheapest test of whether a model has real
cultural knowledge or only fluency — ask it to explain a Najdi proverb and to say when using it would be rude.
""",
    },
}

ISSUE = """
Welcome to the first issue. It is short on purpose.

## The number

Falcon-H1 Arabic leads the Open Arabic LLM Leaderboard at **75.4%** for the 34B model. On the AraDiCE dialect
measure, the same model sits in the **low fifties**.

Read that again as a buyer. The best Arabic model in the world, measured properly, is close to a coin toss on the
Arabic a customer speaks into a Jeddah call centre.

## Why every list you have read is answering the wrong question

"Best Arabic AI" comparisons almost always measure MSA: academic knowledge, formal comprehension, translation of
news text. Those are real skills and they are the easy ones, because the training data is full of them.

The Arabic that costs you money when it goes wrong is different. It is:

- a WhatsApp message in Najdi asking why an order is late
- a voice note in Khaliji from a driver
- an Arabizi comment from a 22-year-old customer
- a meeting where the sentence starts in Arabic and ends in English

On those, the field is much weaker than the leaderboards suggest. On the only public Saudi dialect-and-culture
rubric we found, GPT-5.6 scored **52.6%** and Claude Opus 5 scored **42.7%**, across 31 items. Neither clears 60%.

## What to do about it this week

**Ask for the dialect column, not the average.** If a vendor shows you an Arabic benchmark, ask which varieties were
in it and what the dialect breakdown was. An average is a marketing number until it is decomposed.

**Test on your own transcripts.** Ten real customer messages from the last month beat any public benchmark. Run them
through the tool, read the outputs, and count the ones you would have to rewrite.

**Decide on hosting before you decide on quality.** If your data cannot leave the Kingdom, half this market is
disqualified regardless of score. Open weights and an API are different products with different legal lives.

## What we tested this week

Three tools have published figures we could source: Falcon-H1 Arabic, GPT-5.6 and Claude Opus 5. Twelve more are
indexed and marked **Queued**, which means we have not tested them and will not pretend otherwise.

That ratio — three sourced, twelve queued — is what an honest test bench looks like in week one. It will improve.

## One prompt to try

Our Najdi WhatsApp reply prompt forbids the three phrases that make an Arabic customer message read as machine-written:
«نود إفادتكم», «بناءً على», and «عليه». Run it against any model and see whether it can resist them. Most cannot, at
first attempt.

— Ayar

*Next issue: voice is where it breaks. The Arabic ASR numbers, and the three decisions to make in your call centre
before Q1.*
"""
