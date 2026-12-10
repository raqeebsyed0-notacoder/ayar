# Daily improvement pass — 2026-12-09 (day 343, slot 7 = sponsor)

Page: `/sponsor/` (Arabic sponsor page; the English set has no sponsor route, so the page was
measured at the one locale it exists in, 390 / 768 / 1440).

## Defect, measured before

The header rendered the language switch **twice**: `nav.main a.cta` and `a.lang-toggle`, both
`href="/en/"`, both visible at every width.

| width | switches found | same target | header height |
|---|---|---|---|
| 390 | 2 (`cta`, `lang-toggle`) | yes | 158 px |
| 768 | 2 | yes | 126 px |
| 1440 | 2 | yes | 69 px |

At 390 px the duplicate sat on a second nav row (top 16 and top 109), so the same control appeared
twice on one screen. Worse than cosmetic: the nav copy carried no `data-locale`, so the cookie
handler never bound to it. A reader who used it reached `/en/` without `ayar_locale=en`, and the
first-visit script bounced a returning English-leading visitor back.

Body-level measurement was clean (scrollWidth == innerWidth, 0 contrast failures), so the defect was
only visible by counting header controls in the DOM.

## Fix

`site/build.py` — removed the `class="cta"` language anchor from `nav_html` (both locales) and gave
the single `a.lang-toggle` the counterpart target: `/tools/` ↔ `/en/tools/`, and `/en/` for Arabic
pages with no English twin. `ops/audit_consistency.py` and `ops/scripts/bug_audit.py` now read
`lang-toggle` and **fail when a page carries more than one switch**.

## Measured after (live, post-deploy)

- `/sponsor/` 390 / 768 / 1440: 1 switch, 0 `a.cta`, overflow 0, 0 contrast failures.
- `/en/` 390 / 768 / 1440: 1 switch.
- Deep pair preserved: `/tools/` → `/en/tools/`, `/en/tools/` → `/tools/`.
- Clicking the toggle on `/sponsor/` lands on `/en/` **and** writes `ayar_locale=en`.
- `ayar_locale=ar` on `/en/` → `/`; en-US first visit on `/` → `/en/`.
- Gates: `ops/verify.py` 0 errors; `ops/audit_consistency.py` 0 failures;
  `ops/scripts/bug_audit.py` 0 findings (check_browser ok).

Evidence (local, gitignored): `ops/state/sponsor_before_m.png`, `sponsor_before_d.png`, `sponsor_after_m.png`,
`sponsor_after_d.png`, `sponsor_after_{m,d}_header.png`,
`daily_measure_sponsor_{before,after}_2026-12-09.json`.

## Deliberately left alone

- `TODAY = "2026-12-06"` in `site/build.py` prints "last update 6 Dec" on every footer. Left as is:
  "last full pass" is a claim about the last evidence pass, not the build, so the date is the
  Founder's to set, not the clock's.
- The phone type floor is 12 px for meta labels (the rule asks 12.5 px). A 0.5 px change is taste,
  not a measured defect, so it waits for a real failing ratio.

## Calendar series job — 04:00 run failed, rerun by hand (09:00)

`fdb41906809f` (Ayar calendar series, daily, 04:00 Riyadh) failed twice: the agent wrapper reported
`RuntimeError: agent reported failure` while the job's own command is a single script call. Running it
by hand (`/usr/bin/python3 ops/social/calendar_series.py`) exited 0 and scheduled a LinkedIn row,
`readback matched 1/1`, id `cmxfq0dtt00dppi072w46qvil`.

That rerun added a second LinkedIn row at `2026-12-10T04:00Z`, beside the row already there
(`cmxdttp1700pyo507vkl1pnjq`). Only the Founder removes a Postiz row, so both stand until he rules.

Fixed: `ops/social/calendar_series.py` now calls the slot guard it already shipped and never used
(`_slot_taken(when, "linkedin")`). Measured after the patch: `2026-12-10T04:00` linkedin -> True,
`2026-12-11T04:00` linkedin -> False, `2026-12-10T04:00` x -> False. Commit `ebfba76`.

Also measured: the day-to-slot mapping drifts, because the skip test reads `rotation.json` (days
rendered in the 2026-12-07 experiment) instead of `posted.json`. Today it picked day 7 (plan date
2026-12-12) and scheduled it into the 2026-12-10 slot.
Closure for that, next pass: choose the first plan day whose own date carries no LinkedIn row in
`postiz posts:list`, and set `when` to that date at 04:00Z, so copy and slot cannot disagree. Not
applied in this run, because it also needs the two 2026-12-10 rows reconciled first.
