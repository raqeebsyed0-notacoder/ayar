# SESSION-HANDOFF-2026-12-03 — Ayar rebrand and Arabic parity

## Task

Rename the bench from Marqab to Ayar everywhere (repo, site, mail, profile, services), integrate the
Founder's logo, and make the Arabic site follow the English one. Then audit every page, feature and
button and fix what is broken.

## Session identity

- Date: 2026-12-03 · profile `dialectai` · model `deepseek/deepseek-v4.1-flash-1017` · provider `nous`
- Session id: not exposed in env.
- Repo: `/home/euphoria/ayar` (renamed from `/home/euphoria/marqab` this session)
- Live: `https://ayar-orpin.vercel.app` · build marker `<meta name="ayar-build">`

## Completed (verified this run)

| What | Verified by | Evidence |
|---|---|---|
| Brand renamed repo-wide | bulk script, re-runnable: `ops/scripts/rename_brand.py` (450 in 76 files) then `rename_all.py` (616 in 125 files, 46 paths) | live-tree grep returns 0 `marqab` outside the pre-rename archive |
| Worktree, cron, services renamed | `ls /home/euphoria/ayar`; cron registry parses with 31 jobs; `systemctl --user is-active ayar-mailwatch` = active, IMAP 1143 established | `ops/reports/rename-2026-12-03.md` |
| Skills renamed with matching auto_load | `skills/ayar-operating-contract/SKILL.md` `name:` matches; `config.yaml` auto_load lists `ayar-operating-contract`, `ayar-marketing`, `ayar-publishing-lanes` | 7 skills, all `ayar-*` |
| Logo integrated (Founder file) | artwork byte-identical to the vault SVG apart from the root `fill`; header shows `عيار` only, alt `عيار`; 67×42 px at 390w (was 48×30, unreadable) | `ops/state/header-ar-only.png`, `en-mobile-top2.png` |
| Sponsor price contradiction fixed | live `/sponsor/` and `/ar/sponsor/` and header ticker all read 500/500/600/750/750; AR six-placement total 3,600; source `data/sponsors.json` | correction published on `/corrections/` dated 2026-12-03 |
| Arabic home rebuilt to mirror English | `/ar/` now carries the same six sections in the same order including the Dialect Gap chart; build = 106 routes | `ops/state/ar-chart-desktop.png`, `ar-chart-mobile.png` |
| Arabic dates and figures corrected | raw ISO dates on AR pages now render ١ ديسمبر ٢٠٢٦ via `_dates_for`; `٧٥٫٣٦٪` → `٧٥٫٤٪`; `TODAY` = 2026-12-03 | audit finds 0 raw ISO on AR pages |
| Search/filters repaired | `.hidden` had no `!important`, so `.card`'s display won and nothing hid; search now filters both languages | `ops/scripts/site_audit.py` interaction pass |
| Full-site audit | 109 pages + interactions: **0 blocker, 0 high**, 21 NIT (title/description length) | `ops/state/audit.json` |
| 30-day content plan corrected | old Arabic brand ×4, capitalised URLs ×10, label wording, digit example | vault commit `3db4f3f8a4` |

## Failures and corrections

- **A domain was proposed without a registry check.** Availability was inferred from a missing A
  record; `marqab.ai` was registered and serving someone else. Correction: availability now comes
  from `rdap.org` plus `whois.nic.net.sa`, and a naming gate (registry, Arabic SERP, trademark) is
  written into the operating contract.
- **SOUL.md still defines Ayar as "the watchtower"** (line 6). Writes to protected instruction files
  are refused by the runtime unless the approval prompt is clicked; it timed out twice. This is the
  one open defect on an always-loaded file.
- **My audit produced two false failures** — it typed into the header search instead of
  `#tool-search`, and clicked a breadcrumb instead of a prompt card. Both were test bugs, corrected.
- **A patch broke `content/pages.py` syntax** mid-edit (removed the `body: """` opener); repaired in
  the same turn, lint clean afterwards.

## Frozen / blocked

1. **Domain purchase** — `ayar.com.sa` is free at SaudiNIC (also `.net.sa`, `.org.sa`, `ayar.io`,
   `ayar.tools`, `ayar.tech`). Needs the Founder's account and payment.
2. **SOUL.md line 6** — needs one approved write, or the Founder pastes:
   `عيار (Ayar) = caliber — the mark stamped on gold that says what it is really worth. The bench's job is to put an honest mark on AI tools.`
3. **Platform identities** — X handle, LinkedIn page, Instagram `marqab.ksa`, Facebook page, Beehiiv
   title. Display names and bios can be edited on the bot screen; handles cannot be freed.
4. **Six vendors emailed as Marqab on 2026-12-02** — two-line notice drafted in
   `ops/reports/rename-2026-12-03.md`, needs copy approval before it is sent.
5. **30-day social plan** — read and corrected, deliberately not executed (Founder instruction). Its
   three open questions: language split + native reviewer, face/voice for reels, reach numbers.
6. **Trademark (SAIP)** — never checked; do not claim cleared.

## Decisions received

- Name is **Ayar**; domain work follows from it.
- **Follow the English page** and fix Arabic to match it.
- **No English inside the logo** — Arabic wordmark only.
- Rename **everything**, including identifiers and paths.
- Do not execute the 30-day content plan until commanded.

## Lessons banked

- `ayar-operating-contract`: browser surfaces (bot screen/camofox, never a fresh browser), the Apple
  naming test with sources, registry-not-DNS rule, and the measured finding that the Arabic everyday
  vocabulary is fully registered in `.sa`/`.ai`.
- `ayar-web`: `.hidden` needs `!important`; two home builders existed and the dead one was not the
  live one; Arabic pages must convert ISO dates through `ar_date`; verify at 390px and 1440px.

## Next session

- Agent/profile: `dialectai` · repo `/home/euphoria/ayar` · live `https://ayar-orpin.vercel.app`
- Key files: `site/build.py` (builders, `_dates_for`, `build_ar_home`), `data/sponsors.json` (single
  source for the rate card), `ops/scripts/{rename_brand,rename_all,site_audit,page_shot,compare_home}.py`
- Board: no kanban/Paperclip card owns this work; the repo and `ops/reports/` are the record.

## Resume commands

```bash
cd /home/euphoria/ayar
git log --oneline -5 && git status --short
curl -s https://ayar-orpin.vercel.app/ | grep -o 'name="ayar-build" content="[^"]*"'
python3 ops/scripts/site_audit.py            # expect 0 BLOCKER, 0 HIGH
curl -s https://ayar-orpin.vercel.app/sponsor/ | grep -oE 'SAR [0-9,]+' | sort | uniq -c
systemctl --user is-active ayar-mailwatch.service
```

## Boundary

Every row in Completed was re-read this session (live page, git, systemd, audit output). The
exceptions are named: SOUL.md is **not** fixed; the trademark check is **not** done; the six-vendor
notice is **not** sent. Nothing from the content plan has been executed.
