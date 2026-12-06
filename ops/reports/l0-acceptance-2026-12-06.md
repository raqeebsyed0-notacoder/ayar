# L0 acceptance — 2026-12-06

Item: Ayar plan v7 L0 item 1 (`ops/coverage.py`, `ops/acceptance.py`).
All commands below were run from `/opt/data/repos/ayar`. Outputs are the
real observed stdout; `EXIT:n` is the exit code of the command before it
(the trailing `echo` records it). No network, no commit was made.

## 1. Compile both scripts

```
$ python3 -m py_compile ops/coverage.py ops/acceptance.py; echo "EXIT:$?"
EXIT:0
```

Process exit code: 0 (no output).

## 2. Write coverage

```
$ python3 ops/coverage.py; echo "EXIT:$?"
wrote data/coverage.json records=22 target=530 gap=508 new_target=508
EXIT:0
```

Process exit code: 0.

Resulting `data/coverage.json` (generated_at as written by that run):

```json
{
  "generated_at": "2026-12-06T15:30:13.876370Z",
  "sections": [
    {
      "key": "tools",
      "label": "Tools",
      "records": 22,
      "target": 40,
      "gap": 18
    },
    {
      "key": "use_cases",
      "label": "Use cases",
      "records": 0,
      "target": 250,
      "gap": 250
    },
    {
      "key": "guides",
      "label": "Guides",
      "records": 0,
      "target": 120,
      "gap": 120
    },
    {
      "key": "careers",
      "label": "Careers",
      "records": 0,
      "target": 60,
      "gap": 60
    },
    {
      "key": "local",
      "label": "Local",
      "records": 0,
      "target": 60,
      "gap": 60
    }
  ],
  "totals": {
    "records": 22,
    "target": 530,
    "gap": 508,
    "new_target": 508
  },
  "weeks": {
    "planned": 26,
    "rate_per_week": 24
  },
  "source_files": {
    "present": [
      "data/tools.json"
    ],
    "missing": [
      "data/use_cases.json",
      "data/guides.json",
      "data/careers.json",
      "data/local.json"
    ]
  }
}
```

## 3. Coverage arithmetic check

```
$ python3 ops/coverage.py --check; echo "EXIT:$?"
PASS target sum == 530 (530)
PASS new_target == 530 - existing_tools (508 == 530 - 22)
PASS records >= 0 (22)
PASS gap == target - records (all sections)
PASS totals gap == target - records (508 == 530 - 22)
PASS coverage arithmetic
EXIT:0
```

Process exit code: 0.

## 4. Acceptance (14 checks)

```
$ python3 ops/acceptance.py; echo "EXIT:$?"
Ayar plan v7 acceptance (offline)
14 checks: 2 PASS, 0 FAIL, 12 PENDING (exit 2)
ID  Name                                                Status   Reason
--  --------------------------------------------------  -------  ------
 1  Five section homes return 200                       PENDING  missing section homes: use-cases, guides, careers, local (present: tools); five section homes are L1 work
 2  Arabic root with job entry and 7-page English set   PENDING  English set incomplete: 1/7 pages under dist/en/ (Arabic root present, lang_ar=True, job_entry=False); 7-page English set is L1 work
 3  Hub links every child, no duplicates                PENDING  hubs missing for: use-cases, guides, careers, local; hub child-link crawl is L1 work
 4  Search top-1 >=80% on 20 fixed queries              PENDING  missing ops/search_queries.json, ops/search_eval.py; search evaluation is L1 work
 5  Coverage tracked, not page counts                   PASS     data/coverage.json valid: records=22 target=530 new_target=508
 6  Page-worthiness enforced                            PENDING  no page-worthiness reject log found (data/reject_log.json etc.); L2-L5 work
 7  Section appears at 20 records                       PENDING  no nav-diff artifact found (data/nav_diff.json etc.); the 20-record section gate is L2-L5 work
 8  WCAG 2.2 AA and bidi                                PENDING  no WCAG 2.2 AA / bidi audit report found (ops/a11y_report.json etc.); L1 work
 9  No orphan pages                                     PENDING  no orphan report found (ops/orphan_check.py gives no report yet); orphan-page CI is L1 work
10  Per-section analytics                               PASS     data/analytics.json rows carry section (1 rows)
11  Section pricing only after 30 days and 1,000 views  PENDING  no media kit with measured section views found (data/media_kit.json etc.); L2-L5 work
12  508 new records in 26 weeks                         PENDING  coverage records 22/530, gap 508 remaining over 26 weeks; L2-L5 work
13  Arabic sample signed per batch                      PENDING  no Arabic sample review log found (data/review_log.json etc.); L2-L5 work
14  Per-section kill rule                               PENDING  no per-section kill-rule decision record found (data/kill_rule_decisions.json etc.); monthly work
14 checks: 2 PASS, 0 FAIL, 12 PENDING (exit 2)
EXIT:2
```

Process exit code: 2 (PENDING present, no FAIL), as expected at L0.

Note on check 10: it PASSes because a concurrent lane had just created
`data/analytics.json` (15:28:47Z) with one event carrying `"section": "tools"`
before this run. That file and `ops/analytics.py` are not part of this item.
Check 5 PASSes from this item's own `data/coverage.json`. All other checks
are PENDING because their artifacts do not exist yet; none were faked.

## 5. JSON modes (also exercised)

- `python3 ops/coverage.py --json` — printed the computed coverage document
  (`generated_at` 2026-12-06T15:30:50.449677Z), exit 0, wrote nothing.
- `python3 ops/acceptance.py --json` — printed the machine-readable checks
  document, exit 2, with summary total 14, pass 2, fail 0, pending 12.

## Files

- `ops/coverage.py` (new)
- `ops/acceptance.py` (new)
- `data/coverage.json` (new, written by `python3 ops/coverage.py`)
- `ops/reports/l0-acceptance-2026-12-06.md` (this report)

Working tree left uncommitted. No network deploy, publish, email, cron
change, secret, or git commit/checkout/reset was performed by this item.
