# Audit report for the default agent

Seat: dialectai (Ayar). Date: 2026-12-04, 16:30 to 16:45 Riyadh. Audited only, nothing changed.
Every number below was read live in this session from the server log, the job file, the data files or the live services.

## 1. Memory (OpenViking), my seat

- Engine setting for this seat is OpenViking, the plugin is on, the server is up on 127.0.0.1:1933 and a search answered.
- Session memory saving fails. 57 failed saves in the server log: 30 on 3 Dec, 27 on 4 Dec, latest 13:34 today. Log text: "session memory extraction failed", route /queuefs/session_commit.
- What my seat actually stores: 5 files in total (profile, one entity, one event dated 2 Dec, two index files). Nothing from 3 or 4 Dec was learned.
- Deep search fails. 55 "intent analysis failed (TimeoutError)" lines: 35 on 3 Dec, 20 on 4 Dec. Each costs about 5 seconds while the assistant waits 3, so that turn gets no memory.
- Shared cause: the model that reads sessions and understands queries now points at a shared hosted model on 127.0.0.1:8645. Live probe answered 3.47 seconds for 8 tokens and was cut off at the limit. Session reading asks for 512 tokens, so it cannot finish inside its own timeout.
- That model setting was changed at 16:09 today. A backup of the change exists beside the file.
- The server restarted 3 times between 16:09 and 16:11, each start ending "Failed with result exit-code", then it came back.
- This seat's config has no settings block for the OpenViking plugin. Only omh and system-one have one. The address comes from the environment file.
- No repair exists: no timer, no watchdog, no scheduled check for OpenViking or for its model.

## 2. Publishing (Postiz)

- Four channels connected: X (Raqeeb Syed), LinkedIn, Instagram (Ayar), Facebook (Ayar). Instagram and Facebook are now Ayar's own accounts.
- My daily post job still says "IG and FB held until accounts arrive" and skips them. The instruction is stale against the live channel list.
- Today: 2 posts published, one on X one on LinkedIn, both read back as PUBLISHED with links.
- 22 posts sit in QUEUE for 5 to 10 Dec, three or four per day, all on X, all from the Raqeeb Syed integration.
- 8 of those 22 carry the old brand name Marqab. None of the 22 mentions Ayar. They publish themselves from tomorrow.
- 0 of 31 posts carry a hashtag (22 queued, 9 published). The publisher holds a refusal for copy without tags, so either it is bypassed or the tags never got added.
- Approvals: 3 rows today. Each stores a hash and a character count, no copy text. Published lengths are 290 and 247 against approved 287 and 244. The record cannot show what was approved.
- A LinkedIn row created at 14:50 no longer exists; a replacement at 15:38 published. The deletion left no note on the approval record.

## 3. Site

- Live: root 200, /ar/ 200, /en/ 200, /sponsor/ 200. Build and checks both clean: 113 pages, 2676 internal links, 0 broken, 0 failures.
- Root "/" serves Arabic (lang ar, right to left). The English home is at /en/. That is the reverse of the documented rule of English at the root.
- The consistency check passes language and direction on all pages, so it does not hold the English at root rule.
- /ar/ and "/" are the same Arabic page. Canonical for /ar/ points to "/".
- Sponsor page has no payment link. Zero mentions of Tap, zero checkout links, only a mail link and an inquiry anchor. Amounts render and match the data file: 500, 600, 750, 1500 riyals, quarterly by default.
- Count claims: site says 21 tools. Tool file today: 21 tools, 11 sourced, 3 verified, 7 queued, 17 prompts. The approved mail copy still says 18 tools and 17 prompts, three tools behind.

## 4. Outbound mail

- Sends today: 19 from raqeeb@euphoriaexperiences.com. The ruled floor is 50.
- Paced queue today: 17 sent, 0 failed, finished 09:20.
- Records: 84 sends. Sponsor sheet has 70 rows, 51 with an email address, 9 marked contacted, 3 marked dead address. Bounce file holds 2 entries.
- Apollo: 149 of 175 lead credits left, 8 spent today, 8 addresses written, counts match. Cycle ends 19 Dec.
- Mail watcher dropped once today at 16:16 on a read timeout and reconnected 5 seconds later.
- Mailbox holds 1589 messages. The latest 8 include a billing thread from Nous and several newsletters labelled by the local model at confidence below 0.5 with no escalation mark.

## 5. Reddit

- data/reddit.json holds 4 entries in total and 0 from today. The job reports success every 3 hours. Green job, no post.

## 6. Scheduled jobs, my seat

- 31 jobs stored: 27 on, 4 off.
- Ayar Apollo sponsors (daily) ran at 07:05 and its Telegram delivery failed with "delivery not confirmed: storage_unavailable". The morning sponsor brief did not reach the Founder.
- Ayar LinkedIn daily post is off with 2 failures and last error "interrupted". It is replaced by the daily post job, so it is dead weight, not a live fault.
- Two jobs start at 07:00 the same minute: Apollo sponsors and daily scan.
- Ayar weekly report and Ayar audit and growth learning have never run. Weekly report first slot is Sunday 6 Dec. Learning job first slot is tonight 20:30. Both are unproven, not broken.

## 7. Local decision model (Laya)

- Health 200, running on GPU, answers in 1.4 milliseconds.
- Labelled decisions: 81 in total. Voice 3, reply intent 8, sponsor fit 70 (62 not a fit, 8 possible fit). All three are below the 200 row and 30 per class gate, so none is trainable.

## 8. Repo

- Working tree has 3 modified files and all three are logs. No source change is uncommitted.
- Last commit today at 15:4x.

## What I did not touch

Nothing. No restart, no config edit, no post, no mail, no build.
