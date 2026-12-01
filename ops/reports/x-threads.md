# X threads — Marqab launch set (drafted 2026-12-01)

Rules: every number traced to `/benchmark/` (v0.1, published sources). No hype adjectives. Link in the last post
only, plus one mid-thread where it earns it. Under 280 chars per post.

---

## Thread 1 — the headline finding

**1/**
The best Arabic AI model in the world is a coin toss on the Arabic your customers actually speak.

Falcon-H1 Arabic: 75.36% on the Open Arabic LLM Leaderboard.
Same model on AraDiCE, the dialect measure: low 50s.

Same model. Two different languages.

**2/**
This isn't a Falcon problem. It's the field.

GPT-5.6 scores 52.6% on a 31-item Saudi dialect & culture rubric.
Claude Opus 5 scores 42.7%.

Nothing clears 60%.

**3/**
Why: Arabic diglossia. Fusha is what gets written. Najdi, Hijazi and Khaliji are what gets spoken.

Benchmarks measure the first. Call centres employ the second.

**4/**
Also: Arabic is about 0.5% of web training data, against 400 million native speakers.

You cannot scale your way out of a data problem by adding parameters. That's why every release reshuffles the top
three and none of them fixes dialect.

**5/**
So we started Marqab: a dated, sourced test bench for AI in Saudi Arabic.

15 tools indexed. Every score carries a source URL and a date. Untested tools are labelled "Queued" and get no number.

No estimates. Ever.

**6/**
The Dialect Gap, v0.1 — with sources, method and limitations stated:
marqab-orpin.vercel.app/benchmark/

If you're buying Arabic AI this quarter, read the dialect column, not the average.

---

## Thread 2 — voice is where it breaks

**1/**
Voice is the weakest link in Arabic AI, and it's where Gulf businesses feel it first.

On one Saudi television test set, open speech recognisers got 48%–93% of Gulf dialect words wrong.

Against 19%–66% for Fusha.

**2/**
Read that range twice. On the bad end, more than half the words in a voice note are wrong.

Every system on the Open Universal Arabic ASR Leaderboard made more errors on Khaliji than on MSA. Every one.

**3/**
Which means: a vendor demo with clean Fusha audio proves nothing about your call centre.

Your audio is dialect. Your audio is background noise. Your audio is a driver calling from a loading bay.

**4/**
The test costs you an afternoon and no money:

1. Pull 20 real recorded calls.
2. Transcribe them by hand.
3. Run them through the tool.
4. Count word errors yourself.

If the vendor won't do this, that's your answer.

**5/**
We built the free version of that test as a prompt pack — seven probes across Najdi, Hijazi, Khaliji, Arabizi,
code-switching, Saudi context and instruction fidelity:
marqab-orpin.vercel.app/prompts/

---

## Thread 3 — how to buy Arabic AI without getting fooled

**1/**
Five questions that will save you from buying the wrong Arabic AI model.

None of them appear in any vendor deck. All five take under a week to answer.

**2/**
1. "Show me the dialect column, not the average."

An Arabic benchmark average is a marketing number until it's decomposed. Ask which varieties were tested and what
the per-dialect breakdown was.

**3/**
2. "Can I host the weights in the Kingdom?"

Open weights and an API are different products with different legal lives. A 34B model behind a web chat is not
a self-hostable model, no matter what the brochure says.

**4/**
3. "What happens when the model doesn't know?"

The most valuable behaviour in Arabic enterprise work is refusal. A model that invents a labour-law article is worse
than one that says "that's not in the document".

**5/**
4. "Which variant was it trained on, and did you annotate it natively?"

Native annotation is the binding constraint on Arabic evaluation — not model size. If the benchmark was machine-
translated from English, it's measuring English assumptions in Arabic letters.

**6/**
5. "Let me test it on my own 20 transcripts."

Public benchmarks rank vendors. Your transcripts decide your purchase. Those are different questions.

We publish the questions, the method and the numbers: marqab-orpin.vercel.app

---

## Posting status (verified 2026-12-01)

**Thread 1 is live now** on X: [view post](https://twitter.com/zombie_1810/status/2127726226387202443). Postiz state: `PUBLISHED`, release ID `2127726226387202443`.

The duplicate Thread 1 slot previously scheduled for 2 Dec was deleted after the immediate post succeeded. Threads 2 and 3 remain queued:

| Thread | Scheduled (Riyadh) | Postiz ID | State |
|---|---|---|---|
| The headline finding | Published 1 Dec, 14:26 | `cmx4m3ppc009ule07gvdleofc` | PUBLISHED |
| Voice is where it breaks | 4 Dec 2026, 10:00 | `cmx4m07ya007yle07h5y4s9kg` | QUEUE |
| How to buy Arabic AI | 7 Dec 2026, 10:00 | `cmx4m08iy0084le07dq67ovoe` | QUEUE |

Each thread's posts are within X's 280-character limit. The publish state and release URL were confirmed with `postiz posts:list` after the immediate post.

Postiz OAuth2 is active with four integrations, including X account `@zombie_1810`. The Postiz skill is installed under `~/marqab/.agents/skills/postiz`; the installer reported two security alerts / Critical Risk and skipped Hermes Agent installation. It has not been enabled in the active Hermes profile pending review.

## Daily posting cadence (verified 2026-12-01)

The X requirement is **one Marqab post on every calendar day**. The 1 Dec root post is published; the daily queue now has exactly one X root post per day from 2–10 Dec at 10:00 Riyadh. Threads 2 and 3 count for 4 and 7 Dec. Postiz `posts:list` was read back and confirmed each date has one item, all on the `x` integration; 1 Dec is `PUBLISHED`, 2–10 Dec are `QUEUE`.

| Date (Riyadh) | Postiz ID | State | Content chars |
|---|---|---|---:|
| 2 Dec | `cmx4ourp20154p9060698p7pb` | QUEUE | 240 |
| 3 Dec | `cmx4ox2ca018ep906x4e23q5n` | QUEUE | 243 |
| 4 Dec | `cmx4m07ya007yle07h5y4s9kg` | QUEUE · Thread 2 | 1/5 post |
| 5 Dec | `cmx4ox3kh0162md07jqci5kms` | QUEUE | 264 |
| 6 Dec | `cmx4oyigh019lp906d3ik9dhv` | QUEUE | 276 |
| 7 Dec | `cmx4m08iy0084le07dq67ovoe` | QUEUE · Thread 3 | 1/6 post |
| 8 Dec | `cmx4oyjpq019qp906ikigmaqa` | QUEUE | 274 |
| 9 Dec | `cmx4ox7d9018mp906aizhhsof` | QUEUE | 234 |
| 10 Dec | `cmx4oykxy017pmd07au2bd0bu` | QUEUE | 268 |

A recurring Hermes cron job `1fa7ce08639e` (“Marqab daily X posting”) runs daily at 09:00 Riyadh, checks the next seven calendar days, fills uncovered dates with evidence-grounded posts, verifies the queue, and reports status. The existing daily site-health job remains separate. Postiz `posts:list` omits URLs from its returned `content` field, so link attachment is not claimed until a published post confirms it; the queued text itself now ends as a complete sentence.

