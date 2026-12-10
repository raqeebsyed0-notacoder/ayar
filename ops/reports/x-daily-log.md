# X daily posting log — Ayar

**Cadence:** one post every calendar day, scheduled for 10:00 Asia/Riyadh.  
**X account:** `@zombie_1810` via Postiz integration `cmx4kvpl701y0n507h22ua4gp`.  
**Automated queue maintenance:** Hermes job `1fa7ce08639e`, daily at 09:00 Asia/Riyadh. The job checks the seven-day window, fills only missing dates, then reads the queue back to verify state, date, and integration.

## Queue verified 2026-12-01

- 1 Dec: one post `PUBLISHED` (Postiz ID `cmx4m3ppc009ule07gvdleofc`).
- 2–10 Dec: one X root post per calendar day; all `QUEUE` at 10:00 Riyadh.
- 4 Dec is Thread 2; 7 Dec is Thread 3. Other dates are standalone posts.
- New standalone Postiz IDs and text lengths are recorded in `x-threads.md`.
- The posts use sourced benchmark/lab facts or evergreen prompts and methodology tips. No unpublished score was added.
- Postiz `posts:list` readback omits URLs from its returned `content` field; therefore link attachment is **not claimed** until a published post verifies it. The scheduled copy remains a complete sentence even if the platform separates the URL.

## Operations rule

Before each daily post, check `postiz integrations:list` and `postiz posts:list`; never duplicate an already covered date. Keep the final text within X's 280-character limit, include a relevant Ayar page, avoid unverified comparisons and legal advice, and verify the created post by reading the queue back. If access or verification fails, report the blocker rather than claiming a post was scheduled.

## 2026-12-06 — 11:30 job added no post (day already covered)

- Postiz `posts:list` for 2026-12-06 (UTC window) returns three X rows on integration `cmx4kvpl701y0n507h22ua4gp`:
  - `cmx99okjf009jof07id506tm4` — **PUBLISHED** 07:00Z (10:00 Riyadh), 261 chars, https://twitter.com/zombie_1810/status/2129471239508914522 — "AI can parse, not replace official sources…"
  - `cmx54k1rp07bbmp08v7lb7wnt` — QUEUE 10:00Z (13:00 Riyadh) — "Voice is where the Arabic gap is loudest…"
  - `cmx54k2af07bcmp08qw8lcbqk` — QUEUE 13:00Z (16:00 Riyadh) — "Most 'the Arabic sounds wrong' complaints…"
- The 11:30 job therefore published nothing: the 10:00 Riyadh daily slot had already gone live, and a fourth top-level post would break the 2/day cap recorded in `ops/reports/2026-12-02-x-botscreen.md`.
- The published row was added to `data/x.json` (the same gap the 2026-12-02 report flagged: posting paths other than this job do not write that file).

## 2026-12-07 — 11:30 job added no post (day already covered)

- 7 Dec is Thread 3. Its root went out at 07:00Z (10:00 Riyadh): `cmxcvd6g30r0go607kw2jb375`, state **PUBLISHED**, 177 chars, https://twitter.com/zombie_1810/status/2129833464664867310
- Three more X top-level rows are queued today (10:00Z, 13:00Z, 16:00Z = 13:00, 16:00, 19:00 Riyadh): `cmxcvd7gd0r0ho6077ki4kpqt` (211), `cmxcvd8eq0r0jo607olfchbfa` (215), `cmxcvd9ec0r0lo607zi0prte0` (184). The day's one-post minimum was already met and the 2/day cap in `ops/reports/2026-12-02-x-botscreen.md` was already exceeded by the queue, so this run published nothing rather than add a fifth top-level post.
- The published root was written into `data/x.json` with its real readback text, id and state.

## 2026-12-09 — queue filled to 18 Dec, dedupe fixed, bank exhausted, 32 rows unapproved

- 08:00 run created 4 X rows for 18 Dec (`cmxfntr5j…` 07:00Z, `cmxfntrqp…` 10:00Z, `cmxfntsaa…` 13:00Z, `cmxfntsuf…` 16:00Z), all state QUEUE on readback.
- All four repeat text already queued: dialect-column (also 3, 11, 17 Dec), newsletter-cta (13, 17 Dec), prompt-library (13 Dec), ar-tools-list (15 Dec). Cause: `x_queue.py` compared the bank text (with URL) to the stored body, and X strips URLs, so a used text read as unused. Fixed with `_cmp()` (NFKC, URLs and hashtag runs stripped, whitespace collapsed); `x_queue.py plan` now reports spare 0 and creates nothing.
- Same fix gates creation on tagged copy with an approval row: fill prints `STALL <day>` and exits 3 when a day falls short, instead of posting untagged or unapproved text.
- Bank is exhausted: 30 texts, 0 unused, 0 tagged, 0 approved. 19 Dec needs 4 new texts; 10 more are needed to hold the full 10-day window at 4/day.
- Measured on `postiz posts:list`: 32 X rows for 11–18 Dec carry 0 hashtags and 0 approval rows; `data/social/standing.json` covers X only with one of the three approved designs. They will publish unapproved unless the Founder approves the block or directs removal.


