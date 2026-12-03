# Rename plan — Marqab → Ayar (2026-12-03)

Founder order: the brand is Ayar everywhere; the Vercel project and URL are already
`https://ayar-orpin.vercel.app`. No logo is to be created — the Founder supplies one.

## Phases and gates

| Phase | Work | Gate |
|---|---|---|
| 1 | Inventory every occurrence (done: 623 in repo, 1,042+ in profile) | counts printed |
| 2 | Rename live brand strings in source, content, docs, data that renders the site | dry run reviewed |
| 3 | Rebuild with `SITE_URL=https://ayar-orpin.vercel.app` | build exit 0 |
| 4 | Verify + consistency audit | `ops/verify.py` and `ops/audit_consistency.py` both 0 |
| 5 | Deploy | live page holds 0 "Marqab" |
| 6 | Profile side: AGENTS.md, SOUL.md, skills, scripts, cron prompts | next scheduled run still points at a live path |
| 7 | One line to the six vendors already emailed as Marqab | sent same day as the switch |

## What is renamed

Source and content (`site/`, `content/`, `ops/` code, `README`, `RUNBOOK`, `TASK_LIST`,
`docs/`, `.agents/`), render data (`data/tools.json`, `data/prompts.json`,
`data/sponsors.json`, `data/x_bank.json`), mail templates and footers, and the deploy config.

## What is NOT renamed, and why

Records of what was actually sent or published: `data/outreach.json` (sent subjects and
thread ids — rewriting them would falsify the send log and break reply matching),
`data/linkedin.json`, `data/x.json`, `data/reddit.json`, `data/apollo-prospects.json`,
`data/laya/**` (training records), `ops/logs/**`, dated reports under `ops/reports/`,
`cron/output/**`, and every `*.bak-*` / `state-snapshots/` copy.

The naming decision record `ops/reports/naming-decision-2026-12-03.md` is kept as written:
it is the evidence for why the name changed.

## Paths

The local worktree stays at `/home/euphoria/marqab` for this pass. Renaming the directory
would break every absolute path in the cron registry and the systemd unit in the same
breath as the brand change; the folder name is internal, and it moves in phase 6 with the
registry path updates in the same commit.

## Logo

No logo is drawn, generated or substituted. Whatever mark the build currently shows stays
untouched until the Founder supplies the file.
