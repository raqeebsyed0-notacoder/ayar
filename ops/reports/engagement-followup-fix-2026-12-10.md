# Engagement follow-up wrong-thread defect, found and fixed 2026-12-10

## The defect, measured

The 08:01 Riyadh engagement run (`ops/scripts/engage.py`) logged
`FOLLOWED follow-up li:Arabic AI dialect:1 ok=True` at 05:06:38Z. The run's stdout looked
clean. The ledgers show it was not:

- `data/engage.json` comments: `li:Arabic AI dialect:1` (2026-12-09) carries
  `post_key: "li:Mona Gajwani • 3rd+ Project Head … URGENT DATA REQUI"` — the thread the
  follow-up was meant to continue.
- `data/linkedin.json` comments at 05:06:38Z: the follow-up actually landed on **Yousef
  Baitalmal's** post ("Training Bilingual LLMs from Scratch"). No comment from us exists on
  Baitalmal's thread anywhere in `data/linkedin.json` or `data/engage.json`.

Cause: `engage.py` re-found the LinkedIn thread by `--query` + `--index`, and LinkedIn
reorders search results between loads. The `--match "Arabic"` guard cannot detect a different
card, because "Arabic" appears on nearly every card of an Arabic-AI search. The follow-up
therefore posted "One more thing: the same question applies to every number in the test set."
as a non-sequitur on a stranger's thread.

## The fix

`ops/scripts/engage.py` (commit follows this file):

- New `_followup_match(row)`: the follow-up guard is the recorded card's **author**, taken
  from the comment row's `post_key`, replacing the single topic word.
- New `_card_author(body)`: author extracted from the card body engage.py already holds.
- `li_cards()` now passes the card's author as the comment guard instead of the topic word,
  so a drifted order is refused on the comment path too.

No change to `linkedin_bot.py`: its existing guard
(`FAIL — card [i] does not contain …; result order moved, not commenting`, exit 8) fires the
moment the author does not match.

## Proof, in this run

Unit probe (`cache/scratch/test_followup_match.py`, exit 0):

```
row post_key : li:Mona Gajwani • 3rd+ Project Head || AI/ML Engineer 1w • Follow URGENT DATA REQUI
match returns: 'Mona Gajwani'
today's card  : Feed post Yousef Baitalmal • 3rd+ ML Systems & Research Engineer | Training Bilingual LLMs
PASS: guard 'Mona Gajwani' is absent from the drifted card, so linkedin_bot would refuse
```

Live probes on the real LinkedIn search (nothing posted; `--dry-run`):

```
/usr/bin/python3 ops/scripts/linkedin_bot.py comment-search --query "Arabic AI dialect" \
  --index 1 --text probe --match "Mona Gajwani" --dry-run
  → FAIL — card [1] does not contain 'Mona Gajwani'; result order moved, not commenting   EXIT=8

/usr/bin/python3 ops/scripts/linkedin_bot.py comment-search --query "Arabic AI dialect" \
  --index 1 --text probe --match "Yousef Baitalmal" --dry-run
  → DRY RUN — typed into the comment box, not submitted                                   EXIT=0
```

The first proves the wrong thread is refused; the second proves the guard does not
over-refuse when the author is right. The live search also showed index 1 had moved again
(Kamel at 0, Baitalmal at 1), which is the drift the defect relied on.

`/usr/bin/python3 ops/scripts/engage.py --dry-run` (exit 0, no ledger write by design):
recovered once from a CDP drop via the Chrome guard, `search_hits={'x': 19, 'li': 17}`,
budgets x=0 li=0 replies=0 because the 08:01 run already spent this hour's caps.

## Still live

The mis-landed follow-up stays on Yousef Baitalmal's thread (05:06:38Z, text above). It is
one sentence, harmless, but it reads as a bot continuation on a thread we never joined.
Removal is one bot-screen action on our own profile's comments activity. Held for the
Founder's word.

## Ledger state, unchanged by this fix run

`data/engage.json` and `data/linkedin.json` mtime 08:06:38 +03:00, holding only the lane's
own actions: 2 comments, 2 replies, 1 follow-up for the Riyadh day 2026-12-10.