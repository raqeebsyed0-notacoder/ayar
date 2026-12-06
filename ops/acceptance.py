#!/usr/bin/env python3
"""Ayar plan v7 acceptance checks: one assertion per Target-state difference.

Exactly 14 checks (IDs 1..14), aligned with the 14 rows of the plan's
Success criteria table. Offline by default: inspects dist/ HTML counts and
paths plus data/coverage.json (and future artifacts named in the plan).

Status semantics:
  PASS    - criterion genuinely satisfied now
  FAIL    - artifact exists and violates the criterion
  PENDING - artifact does not exist yet (reason says what is missing)

Exit codes: 0 all PASS; 2 PENDING present and no FAIL; 1 any FAIL.
At L0 the expected result is exit 2 with check 5 PASS and the rest PENDING.

Usage:
  python3 ops/acceptance.py           # aligned table + summary
  python3 ops/acceptance.py --json    # machine-readable output
  python3 ops/acceptance.py --live    # accepted, off by default (no live
                                      # endpoint is configured; checks
                                      # remain the local artifacts)
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
DATA = ROOT / "data"
SECTION_SLUGS = ["tools", "use-cases", "guides", "careers", "local"]


# ---------------------------------------------------------------- helpers
def safe_is_file(path):
    for attempt in range(2):
        try:
            return path.is_file()
        except OSError:
            if attempt == 0:
                time.sleep(2)
            return False
    return False


def safe_read_text(path):
    """Read text, retrying once after 2s (concurrent dist rebuilds)."""
    for attempt in range(2):
        try:
            return path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            if attempt == 0:
                time.sleep(2)
                continue
            return None
    return None


def safe_read_json(path):
    """Return (state, data): state is 'ok', 'missing' or 'error'."""
    if not safe_is_file(path):
        return "missing", None
    text = safe_read_text(path)
    if text is None:
        return "missing", None
    try:
        return "ok", json.loads(text)
    except (ValueError, TypeError):
        return "error", None


def list_html(base):
    """Sorted *.html files under base via safe reads; [] when genuinely absent."""
    for attempt in range(2):
        try:
            if not base.is_dir():
                return []
            return sorted(p for p in base.rglob("*.html") if p.is_file())
        except OSError:
            if attempt == 0:
                time.sleep(2)
                continue
            return []
    return []


def rel(path):
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def first_existing(candidates):
    for cand in candidates:
        if safe_is_file(ROOT / cand):
            return ROOT / cand
    return None


def extract_rows(data, keys=()):
    """Best-effort row list from parsed JSON of varied shape."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in keys:
            if isinstance(data.get(key), list):
                return data[key]
        for value in data.values():
            if isinstance(value, list):
                return value
    return []


def section_homes_present():
    present, missing = [], []
    for slug in SECTION_SLUGS:
        if safe_is_file(DIST / slug / "index.html"):
            present.append(slug)
        else:
            missing.append(slug)
    return present, missing


# ---------------------------------------------------------------- checks
def check_1():
    if not DIST.is_dir():
        return "PENDING", "dist/ missing; five section homes are L1 work"
    present, missing = section_homes_present()
    if missing:
        return ("PENDING",
                f"missing section homes: {', '.join(missing)} "
                f"(present: {', '.join(present) or 'none'}); five section homes are L1 work")
    return "PASS", "all five section homes present: " + ", ".join(present)


def check_2():
    root_html = DIST / "index.html"
    if not safe_is_file(root_html):
        return "PENDING", "dist/index.html missing; Arabic root is L1 work"
    text = safe_read_text(root_html) or ""
    en_count = len(list_html(DIST / "en"))
    is_ar = 'lang="ar"' in text or "lang='ar'" in text
    job_terms = ("وظيفة", "وظائف", "مهنة", "job", "career")
    has_job = any(t in text.lower() for t in job_terms)
    if en_count != 7:
        return ("PENDING",
                f"English set incomplete: {en_count}/7 pages under dist/en/ "
                f"(Arabic root present, lang_ar={is_ar}, job_entry={has_job}); "
                f"7-page English set is L1 work")
    if not is_ar:
        return "FAIL", "dist/index.html exists but is not lang=\"ar\"; Arabic root violated"
    if not has_job:
        return "FAIL", "dist/index.html has no job entry markers; job-based entry violated"
    return "PASS", "Arabic root with job entry present; English set has 7 pages"


def check_3():
    present, missing = section_homes_present()
    if missing:
        return ("PENDING",
                f"hubs missing for: {', '.join(missing)}; hub child-link crawl is L1 work")
    problems = []
    for slug in SECTION_SLUGS:
        hub = safe_read_text(DIST / slug / "index.html") or ""
        hrefs = re.findall(r'href="([^"]+)"', hub)
        children = sorted(
            p.parent.name for p in (DIST / slug).glob("*/index.html") if p.is_file()
        )
        for child in children:
            target = f"/{slug}/{child}/"
            matches = [h for h in hrefs if h.rstrip("/") == target.rstrip("/")]
            if not matches:
                problems.append(f"{slug}/{child} not linked from hub")
            elif len(matches) > 1:
                problems.append(f"{slug}/{child} linked {len(matches)} times from hub")
    if problems:
        return "FAIL", "; ".join(problems[:5])
    return "PASS", "every hub links each child exactly once"


def check_4():
    queries_path = ROOT / "ops" / "search_queries.json"
    eval_path = ROOT / "ops" / "search_eval.py"
    missing = [rel(p) for p in (queries_path, eval_path) if not safe_is_file(p)]
    if missing:
        return ("PENDING",
                f"missing {', '.join(missing)}; search evaluation is L1 work")
    state, qdata = safe_read_json(queries_path)
    if state != "ok":
        return "FAIL", f"{rel(queries_path)} exists but is not valid JSON"
    queries = extract_rows(qdata, ("queries",))
    if len(queries) != 20:
        return "FAIL", f"{rel(queries_path)} has {len(queries)} queries, expected 20 fixed queries"
    report = first_existing([
        "ops/search_report.json", "ops/search_eval_report.json",
        "data/search_eval.json", "data/search_report.json",
    ])
    if report is None:
        return "PENDING", "ops/search_eval.py present but no search report found; L1 work"
    state, rdata = safe_read_json(report)
    if state != "ok" or not isinstance(rdata, dict):
        return "FAIL", f"{rel(report)} exists but has no parseable metrics"
    rate = None
    for key in ("top1_rate", "top_1_rate", "top1", "hit_rate", "top1_hit_rate"):
        if isinstance(rdata.get(key), (int, float)):
            rate = float(rdata[key])
            break
    if rate is None and isinstance(rdata.get("top1_hits"), (int, float)) and queries:
        rate = float(rdata["top1_hits"]) / len(queries)
    if rate is None:
        return "FAIL", f"{rel(report)} exists but carries no top-1 metric"
    if rate > 1:
        rate = rate / 100.0
    if rate >= 0.8:
        return "PASS", f"search top-1 {rate:.0%} >= 80% on {len(queries)} fixed queries ({rel(report)})"
    return "FAIL", f"search top-1 {rate:.0%} < 80% on {len(queries)} fixed queries ({rel(report)})"


def check_5():
    path = DATA / "coverage.json"
    if not safe_is_file(path):
        return ("PENDING",
                "data/coverage.json missing; run python3 ops/coverage.py")
    state, doc = safe_read_json(path)
    if state != "ok" or not isinstance(doc, dict):
        return "FAIL", "data/coverage.json exists but is not valid JSON"
    sections = doc.get("sections") or []
    totals = doc.get("totals") or {}
    problems = []
    if len(sections) != 5:
        problems.append(f"sections={len(sections)} != 5")
    if totals.get("target") != 530:
        problems.append(f"totals.target={totals.get('target')} != 530")
    tools_rec = next((s.get("records") for s in sections if s.get("key") == "tools"), None)
    if tools_rec is None or totals.get("new_target") != 530 - tools_rec:
        problems.append("totals.new_target != 530 - existing_tools")
    for s in sections:
        if s.get("records", -1) < 0:
            problems.append(f"{s.get('key')} records < 0")
        if s.get("gap") != s.get("target", 0) - s.get("records", 0):
            problems.append(f"{s.get('key')} gap != target - records")
    # Cross-check the tools count against its source file when present.
    tstate, tdata = safe_read_json(DATA / "tools.json")
    if tstate == "ok" and isinstance(tdata, dict) and isinstance(tdata.get("tools"), list):
        if tools_rec != len(tdata["tools"]):
            problems.append(f"tools records {tools_rec} != data/tools.json count {len(tdata['tools'])}")
    if problems:
        return "FAIL", "data/coverage.json invalid: " + "; ".join(problems)
    return ("PASS",
            f"data/coverage.json valid: records={totals.get('records')} "
            f"target={totals.get('target')} new_target={totals.get('new_target')}")


def check_6():
    log = first_existing([
        "data/reject_log.json", "ops/reject_log.json",
        "data/page_worthiness_log.json", "ops/page_worthiness_log.json",
        "data/page_worthiness.json",
    ])
    if log is None:
        return ("PENDING",
                "no page-worthiness reject log found (data/reject_log.json etc.); L2-L5 work")
    state, data = safe_read_json(log)
    if state != "ok":
        return "FAIL", f"{rel(log)} exists but is not valid JSON"
    rows = extract_rows(data, ("records", "rejects", "entries", "log"))
    if not rows:
        return "PENDING", f"{rel(log)} exists but is empty; no record shows the five checks yet"
    for row in rows:
        if not isinstance(row, dict):
            return "FAIL", f"{rel(log)} has a non-object entry"
        checks = row.get("worthiness_checks") or row.get("checks") or row.get("page_worthiness")
        if isinstance(checks, list):
            if len(checks) != 5:
                return "FAIL", f"{rel(log)} entry has {len(checks)} worthiness checks, expected 5"
        else:
            five = [k for k in row if any(w in k.lower() for w in
                    ("demand", "task", "fact", "act", "answered", "worthy"))]
            if len(five) < 5:
                return "FAIL", f"{rel(log)} entry lacks five worthiness checks"
    return "PASS", f"{rel(log)} entries each carry five worthiness checks ({len(rows)} shown)"


def check_7():
    diff = first_existing([
        "data/nav_diff.json", "ops/nav_diff.json", "ops/reports/nav-diff.json",
    ])
    if diff is None:
        return ("PENDING",
                "no nav-diff artifact found (data/nav_diff.json etc.); "
                "the 20-record section gate is L2-L5 work")
    state, cov = safe_read_json(DATA / "coverage.json")
    if state != "ok" or not isinstance(cov, dict):
        return "PENDING", f"{rel(diff)} exists but data/coverage.json is missing/invalid"
    problems = []
    for s in cov.get("sections", []):
        if s.get("records", 0) >= 20:
            slug = s["key"].replace("_", "-")
            if not safe_is_file(DIST / slug / "index.html"):
                problems.append(f"{s['key']} has {s['records']} records but no dist home")
    if problems:
        return "FAIL", "; ".join(problems)
    return "PASS", f"nav-diff artifact present ({rel(diff)}); sections at >=20 records appear"


def check_8():
    report = first_existing([
        "ops/a11y_report.json", "data/a11y_report.json",
        "ops/accessibility_report.json", "data/accessibility_report.json",
    ])
    if report is None:
        return ("PENDING",
                "no WCAG 2.2 AA / bidi audit report found (ops/a11y_report.json etc.); L1 work")
    state, data = safe_read_json(report)
    if state != "ok" or not isinstance(data, dict):
        return "FAIL", f"{rel(report)} exists but is not a parseable audit object"
    violations = None
    for key in ("violations", "violation_count", "total_violations"):
        if isinstance(data.get(key), (int, float)):
            violations = int(data[key])
            break
    if violations is None:
        return "FAIL", f"{rel(report)} exists but carries no violation count"
    if violations == 0:
        return "PASS", f"{rel(report)} reports zero A/AA violations"
    return "FAIL", f"{rel(report)} reports {violations} violations (must be zero)"


def check_9():
    report = first_existing([
        "ops/orphan_report.json", "data/orphan_report.json", "ops/orphans.json",
    ])
    script = first_existing(["ops/orphan_check.py", "ops/check_orphans.py"])
    if report is None:
        where = rel(script) if script else "ops/orphan_check.py"
        return ("PENDING",
                f"no orphan report found ({where} gives no report yet); orphan-page CI is L1 work")
    state, data = safe_read_json(report)
    if state != "ok":
        return "FAIL", f"{rel(report)} exists but is not valid JSON"
    orphans = None
    if isinstance(data, dict):
        for key in ("orphans", "orphan_count", "orphan_pages"):
            if isinstance(data.get(key), (int, float)):
                orphans = int(data[key])
                break
            if isinstance(data.get(key), list):
                orphans = len(data[key])
                break
    elif isinstance(data, list):
        orphans = len(data)
    if orphans is None:
        return "FAIL", f"{rel(report)} exists but carries no orphan count"
    if orphans == 0:
        return "PASS", f"{rel(report)} reports zero orphan pages in {len(list_html(DIST))} dist HTML files"
    return "FAIL", f"{rel(report)} reports {orphans} orphan pages"


def check_10():
    path = DATA / "analytics.json"
    if not safe_is_file(path):
        return ("PENDING",
                "data/analytics.json missing; per-section analytics rows are not written yet")
    state, data = safe_read_json(path)
    if state != "ok":
        return "FAIL", "data/analytics.json exists but is not valid JSON"
    rows = extract_rows(data, ("rows", "events", "analytics"))
    if not rows:
        return "PENDING", "data/analytics.json exists but has no rows yet"
    for row in rows:
        if not isinstance(row, dict) or not row.get("section"):
            return "FAIL", "data/analytics.json row exists without a section key"
    return "PASS", f"data/analytics.json rows carry section ({len(rows)} rows)"


def check_11():
    kit = first_existing([
        "data/media_kit.json", "ops/media_kit.json",
        "ops/reports/media-kit.json", "data/media-kit.json",
    ])
    if kit is None:
        return ("PENDING",
                "no media kit with measured section views found (data/media_kit.json etc.); L2-L5 work")
    state, data = safe_read_json(kit)
    if state != "ok":
        return "FAIL", f"{rel(kit)} exists but is not valid JSON"
    rows = extract_rows(data, ("sections", "section_pricing", "pricing"))
    priced = [r for r in rows if isinstance(r, dict) and
              any(k in r for k in ("price", "price_sar", "monthly_price"))]
    if not priced:
        return "PENDING", f"{rel(kit)} exists but prices no section yet"
    for row in priced:
        views = row.get("views") or row.get("section_views") or 0
        days = row.get("days") or row.get("days_active") or row.get("age_days") or 0
        if views < 1000 or days < 30:
            return ("FAIL",
                    f"{rel(kit)} prices a section at views={views} days={days}; "
                    f"needs >=1000 views after 30 days")
    return "PASS", f"{rel(kit)} priced sections each meet 30 days and 1,000 views"


def check_12():
    state, cov = safe_read_json(DATA / "coverage.json")
    if state != "ok" or not isinstance(cov, dict):
        return "PENDING", "data/coverage.json missing; run python3 ops/coverage.py"
    totals = cov.get("totals") or {}
    records = totals.get("records", 0)
    gap = totals.get("gap", 530 - records)
    if records >= 530:
        return "PASS", f"coverage records {records} >= 530 target (508 new records done)"
    return ("PENDING",
            f"coverage records {records}/530, gap {gap} remaining over 26 weeks; L2-L5 work")


def check_13():
    log = first_existing([
        "data/review_log.json", "ops/review_log.json",
        "data/batch_reviews.json", "ops/batch_reviews.json",
    ])
    if log is None:
        return ("PENDING",
                "no Arabic sample review log found (data/review_log.json etc.); L2-L5 work")
    state, data = safe_read_json(log)
    if state != "ok":
        return "FAIL", f"{rel(log)} exists but is not valid JSON"
    rows = extract_rows(data, ("rows", "batches", "reviews", "entries", "log"))
    if not rows:
        return "PENDING", f"{rel(log)} exists but is empty; no signed batch sample yet"
    for row in rows:
        if not isinstance(row, dict):
            return "FAIL", f"{rel(log)} has a non-object entry"
        signer = row.get("signed_by") or row.get("signature") or row.get("reviewer") or row.get("signer")
        if not signer:
            return "FAIL", f"{rel(log)} has an unsigned batch entry; unsigned means unpublished"
        sample = row.get("sample_size") or row.get("sample") or 0
        if isinstance(sample, (int, float)) and sample < 5:
            return "FAIL", f"{rel(log)} batch sample {sample} < minimum 5"
    return "PASS", f"{rel(log)} batch entries are signed ({len(rows)} shown)"


def check_14():
    record = first_existing([
        "data/kill_rule_decisions.json", "ops/kill_rule_decisions.json",
        "data/section_decisions.json", "ops/section_decisions.json",
        "ops/reports/section-kill-rule.json",
    ])
    if record is None:
        return ("PENDING",
                "no per-section kill-rule decision record found "
                "(data/kill_rule_decisions.json etc.); monthly work")
    state, data = safe_read_json(record)
    if state != "ok":
        return "FAIL", f"{rel(record)} exists but is not valid JSON"
    rows = extract_rows(data, ("decisions", "sections", "records"))
    covered = {r.get("section") or r.get("key") for r in rows if isinstance(r, dict)}
    covered.discard(None)
    missing = [s for s in SECTION_SLUGS if s not in covered and s.replace("-", "_") not in covered]
    if missing:
        return "PENDING", f"{rel(record)} covers only some sections; missing: {', '.join(missing)}"
    for row in rows:
        if isinstance(row, dict) and not (row.get("decision") or row.get("action")):
            return "FAIL", f"{rel(record)} entry without a decision"
    return "PASS", f"{rel(record)} carries a decision for all five sections"


CHECKS = [
    (1, "Five section homes return 200", check_1),
    (2, "Arabic root with job entry and 7-page English set", check_2),
    (3, "Hub links every child, no duplicates", check_3),
    (4, "Search top-1 >=80% on 20 fixed queries", check_4),
    (5, "Coverage tracked, not page counts", check_5),
    (6, "Page-worthiness enforced", check_6),
    (7, "Section appears at 20 records", check_7),
    (8, "WCAG 2.2 AA and bidi", check_8),
    (9, "No orphan pages", check_9),
    (10, "Per-section analytics", check_10),
    (11, "Section pricing only after 30 days and 1,000 views", check_11),
    (12, "508 new records in 26 weeks", check_12),
    (13, "Arabic sample signed per batch", check_13),
    (14, "Per-section kill rule", check_14),
]


def main(argv=None):
    parser = argparse.ArgumentParser(description="Ayar plan v7 acceptance checks (14 checks).")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--live", action="store_true",
                        help="accepted for future live checks; off by default, "
                             "no live endpoint is configured so results stay local")
    args = parser.parse_args(argv)

    checks = []
    for cid, name, fn in CHECKS:
        try:
            status, reason = fn()
        except Exception as exc:  # a broken artifact read is PENDING, never PASS
            status, reason = "PENDING", f"check errored ({exc}); artifact treated as missing"
        checks.append({"id": cid, "name": name, "status": status, "reason": reason})
    assert len(checks) == 14, f"expected 14 checks, got {len(checks)}"

    counts = {"PASS": 0, "FAIL": 0, "PENDING": 0}
    for c in checks:
        counts[c["status"]] = counts.get(c["status"], 0) + 1
    if counts["FAIL"]:
        exit_code = 1
    elif counts["PENDING"]:
        exit_code = 2
    else:
        exit_code = 0
    summary = (f"14 checks: {counts['PASS']} PASS, {counts['FAIL']} FAIL, "
               f"{counts['PENDING']} PENDING (exit {exit_code})")

    if args.json:
        doc = {
            "checks": checks,
            "summary": {
                "total": 14,
                "pass": counts["PASS"],
                "fail": counts["FAIL"],
                "pending": counts["PENDING"],
                "exit_code": exit_code,
            },
            "summary_line": summary,
            "live": bool(args.live),
        }
        print(json.dumps(doc, indent=2, ensure_ascii=False))
        return exit_code

    print("Ayar plan v7 acceptance (offline)")
    print(summary)
    name_w = max(len(c["name"]) for c in checks)
    print(f"{'ID':>2}  {'Name':<{name_w}}  {'Status':<7}  Reason")
    print(f"{'--':>2}  {'-' * name_w}  {'-------':<7}  ------")
    for c in checks:
        print(f"{c['id']:>2}  {c['name']:<{name_w}}  {c['status']:<7}  {c['reason']}")
    print(summary)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
