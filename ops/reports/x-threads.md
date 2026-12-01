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

## Posting status (2026-12-01)

**Not posted.** Verified blockers, not assumptions:

- No X/Twitter connector is connected (`manage_connections status`: absent from the roster).
- `xurl` CLI is not installed on this machine.
- The self-hosted Postiz instance that provides scheduling is running but its backend is dead: PM2 reports the
  `backend` process "online" while nginx gets `connect() failed (111: Connection refused)` on `127.0.0.1:3000`.

To go live, one of: connect X in Hermes connectors · install and auth `xurl` · repair the Postiz container
(`docker exec postiz pm2 restart backend` then reconnect the X integration).

Thread 1 is the strongest opener — it is the only one where the first post states a complete, surprising, verifiable
fact on its own.
