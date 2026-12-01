# Marqab outreach pack — v1 (1 December 2026)

Constraints this pack respects: **no spend**, no invented numbers, no paid score. Every claim traces to
`/benchmark/` (v0.1, published sources) and every rate is the Early Sponsor card.

Tracking sheet: `ops/reports/sponsors.csv` (19 companies, 6 named decision-makers verified from public sources).

---

## The one-page email (default: model/Arabic-NLP provider)

**Subject:** `Marqab — the dialect column of your benchmark`
**Alt subjects:** `Falcon-H1: 75.36% overall, low 50s on dialect` · `A dated Arabic dialect benchmark — and a slot for you`

> Hi {first},
>
> I run Marqab (marqab-orpin.vercel.app), an independent test bench for AI in Saudi and Gulf Arabic. We publish one
> number most Arabic benchmarks do not isolate: **dialect performance**.
>
> The finding: the leading Arabic model averages **75.36%** on the Open Arabic LLM Leaderboard and sits in the **low
> 50s** on the AraDiCE dialect measure. GPT-5.6 scores **52.6%** on a 31-item Saudi dialect and culture rubric, Claude
> Opus 5 **42.7%**. Nothing clears 60% on the Arabic customers actually speak.
>
> {one specific hook — see the CSV column}
>
> We are opening **three Early Sponsor slots** at **SAR 500–750/month for three months** — featured listing, newsletter
> block, or a context-guide placement. Labelled "Sponsored", excluded from the benchmark, and no score is for sale.
> One-page summary: marqab-orpin.vercel.app/sponsor/one-pager/
>
> Worth 15 minutes?
>
> {founder name}
> Marqab · marqab-orpin.vercel.app

**Length discipline:** under 130 words of body. The hook line is the only thing that changes per company.

---

## Variant B — Arabic NLU / CX vendor (Mozn, Lucidya, Lableb)

Hook axis: *you already sell Arabic quality; here is independent evidence for it.*

> Your buyers ask one question in every RFP: does it actually handle Saudi Arabic, not just Arabic? Marqab measures
> exactly that, dated and sourced. A featured listing puts you beside the number you are being asked to prove.

## Variant C — enterprise deployer / integrator (Accenture, solutions by stc, NorthBay, Unifonic)

Hook axis: *you need a neutral reference to shorten vendor evaluation.*

> When a client asks which Arabic model to run in a Najdi contact centre, the honest answer today is "test it on your
> own transcripts". Marqab is the public starting point for that — dialect scores per tool, with the sources shown.

## Variant D — sovereign model lab (HUMAIN, Fanar, TII, Inception, Arabic.AI, SILMA)

Hook axis: *we treat your model fairly and show the column you're weakest in — which builds trust you can use.*

> We publish both numbers, including the weak one. That is more useful to you than another list that ranks you by
> average and hides the dialect gap — buyers stop trusting those quickly.

---

## Follow-ups

**+4 days (short, no re-pitch):**
> Bumping this once — the three Early Sponsor slots are still open. If sponsorship is not a fit, I'd still like to run
> your model through the dialect pack and publish the result, free. Reply "run it" and I'll add you to the queue.

**+11 days (close the loop):**
> Closing this out — no hard feelings. If it helps, the free listing stays: every tool in the directory has a page,
> and ours get cited by assistants because the numbers are dated and sourced. Door is open if that changes.

---

## Rules the messages must obey

1. Never state a traffic number. We do not have audited analytics yet, so we say "small, high-intent readership".
2. Never promise a score, a rank, or a favourable mention — say so out loud in the first email.
3. One hook per message, drawn from the CSV, and it must be a *public fact* about them.
4. No attachment on first contact. Link the one-pager.
5. Arabic version only after a reply. First contact goes in English unless the target's public posts are Arabic-first.

---

## Status of sending (as of 2026-12-01)

Blocked by design, not by capability:

- `AGENT_MAIL_EXTERNAL_ENABLED=true` but `AGENT_MAIL_FOUNDER_ONLY=1` — the agent mail gateway may only reach the
  founder's address. Third-party sends require the founder to lift that flag.
- The Resend connector is authorised, but outbound to arbitrary addresses needs a **verified sending domain**; without
  one it only delivers to the account owner.

So: 19 prospects researched, 6 personalised drafts written, tracking sheet live, foundation domain = the one decision
that unlocks sending. Until then nothing is sent — no silent failures, no fake "sent" status.
