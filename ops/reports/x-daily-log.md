# X daily posting log — Marqab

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

Before each daily post, check `postiz integrations:list` and `postiz posts:list`; never duplicate an already covered date. Keep the final text within X's 280-character limit, include a relevant Marqab page, avoid unverified comparisons and legal advice, and verify the created post by reading the queue back. If access or verification fails, report the blocker rather than claiming a post was scheduled.
