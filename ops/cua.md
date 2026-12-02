# Computer use, fast — what actually made it fast

Objective: make driving a browser cheaper and quicker for the agent. Measured, not assumed.

## The loop

1. **Extract the interactive surface.** One JS call returns ≤40 visible, labelled, clickable elements
   with their centre coordinates. No screenshot, no vision tokens.
2. **Lexical prefilter (free).** Goal terms score each element; the top 8 survive. This costs
   microseconds and removes most of the page.
3. **Laya decides only what is left** — and only in the shape it is good at.

## What the measurements say

| Configuration | Accuracy | p50 latency (model call only) |
|---|---|---|
| Laya chooses 1 of 8 elements + 3 fallbacks | **2/6 (0.33)** | 18 ms |
| Laya as yes/no verifier over the prefilter's top candidate | 6/6 claimed — **but saturates** | 23 ms |
| Deterministic prefilter, top-1 by itself | **6/6** | 0 ms |

The third row is the uncomfortable one: the verifier returns `p(true) = 1.0` on the first candidate
every single time, so it accepts immediately and never discriminates. The 6/6 came from the
prefilter, not from the model. Calling that a Laya win would be exactly the kind of number this
project exists to refuse.

## The rule this produces

- **Primary:** deterministic matching. Exact, free, auditable.
- **Laya's job:** break ties the matcher cannot — two candidates with equal score, or a phrase whose
  wording does not appear on the page ("get rid of that popup").
- **Escalate:** anything Laya answers below 0.6 confidence, or where the top two candidates are
  within 0.1, goes to the strong model. A 20 ms wrong click costs more than a 3 s right one.

## What would change the numbers

Laya's saturation is a calibration problem, and calibration is the thing the fine-tune is for — with
balanced labels (both "this element does the goal" and "this element does something else"), not the
one-sided set our prefilter now hand-feeds it. Until that exists, computer use stays fast because of
the deterministic layer, and Laya stays a tie-breaker with a measured 0.33 when trusted alone.

## Files

- `ops/cua_laya.py` — extractor, prefilter, `decide` (chooser) and `decide_verify` (verifier)
- `ops/cua_eval.py` — six real cases on live LinkedIn and X pages, writes `ops/state/cua_eval.json`
