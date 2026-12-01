# Session audit — 2026-12-01/02

An honest list of what went wrong in this run, and the rule that now prevents it. The rules live in
skills (`marqab-ceo`, `marqab-web`, `marqab-social-operator`), not in this file.

| # | Mistake | Cost | Rule now in force |
|---|---|---|---|
| 1 | Reported "done" before verifying each line of a brief | Founder had to ask twice, twice | Every claim in a report is re-derived from a command run in that turn |
| 2 | Published rate card drifted from outreach copy (500–750 vs 40% off list) | Outreach would have quoted a price the page contradicted | `/sponsor/` is the single price source; no message quotes a number that is not on it |
| 3 | `ops/mail.py` logged 429 rejections as sends | Pipeline read 12 sent when 6 left | Only `ok == true` counts as a send; attempts are separate |
| 4 | Section padding bug shipped twice (stat strip, lab callout) before the ticker exposed it | Three components rendered as tall empty bands | Component `<section>` must reset padding; verify computed height |
| 5 | Trusted CDP viewport emulation that silently did nothing | Desktop numbers reported as mobile | Assert `innerWidth` before any responsive claim; use Playwright viewports |
| 6 | Assumed the browser on the bot screen was the profile the founder logged into | Every login vanished, repeatedly | One persistent profile, documented path, guard cron, session checker on auth cookies |
| 7 | `pkill -f` matched its own shell command line | Killed the command mid-run | Anchor the pattern (`^/opt/google/chrome/chrome --user-data-dir=`) or kill by PID |
| 8 | Tried an RTL "animation reversal" without checking the origin | Item #1 disappeared under the label | One scroll direction, mask the edges, measure the first item |
| 9 | Planned image generation without checking for a key | Would have blocked the daily post job | Local PIL card is the default; fal.ai only when `FAL_KEY` exists |
| 10 | Judged a page from the markup instead of the render | Dark theme, giant boxes, clipped CTA all shipped | Screenshot and measure before calling a design done |

## What is verified as of this audit

- Site: 102 routes, 2,353 internal links, 0 errors, consistency audit 0 failures.
- Browser: Chrome persistent profile, CDP 9333, guard cron every 10 minutes.
- Sessions: google, linkedin (personal), x (@zombie_1810), reddit signed in; beehiiv no.
- Posting: `linkedin_bot.py` and `x_bot.py` reach the real composer and type a draft (`--dry-run`).
- Sending: 6 confirmed cold emails, remaining addresses queued behind the AgentMail ramp.
- Crons: 12 total, 5 of them commercial/content, one paused (Postiz queue).
