#!/usr/bin/env python3
"""Ayar L2 use-case records: loader, schema checker, Arabic-review sample,
and an in-memory render test (plan v7 lane L2; target 250 sourced records).

Record schema (exact — no extra keys at record level; see also
ops/reports/l2-pipeline-2026-12-06.md):

  {
    "slug": str,                       # ^[a-z0-9]+(?:-[a-z0-9]+)*$, unique
    "title_ar": str,                   # Arabic, non-empty
    "task_ar": str,                    # Arabic, non-empty; exactly one task
    "audience_ar": str,                # Arabic, non-empty
    "search_intent_ar": str,           # Arabic, non-empty
    "source": {"title": str, "url": str, "read_date": "YYYY-MM-DD"},
    "unique_fact_ar": str,             # Arabic; one fact from `source`
    "steps_ar": [str, ...],            # >= 1 Arabic step
    "pitfalls_ar": [str, ...],         # >= 1 Arabic pitfall
    "tools": [{"slug": str, "why_ar": str}, ...],  # slug in tools.json
    "related": [slug, ...],            # slugs of other records, not self
    "status": "draft" | "published" | "held",
    "batch": str | int,                # e.g. "seed", "batch-01", or 1
    "checks": {"demand": bool, "one_task": bool, "unique_fact": bool,
               "saudi_acts": bool, "not_answered": bool},
    "review": {"arabic_signer": str, "signed_date": "YYYY-MM-DD"} | null
  }

Page-worthiness test (the five `checks`, each an editorial attestation):
  demand         a real recurring task people search for (search_intent_ar)
  one_task       the record covers exactly one task (task_ar)
  unique_fact    one concrete fact traceable to `source` (unique_fact_ar)
  saudi_acts     the specific Saudi platform/official act the user must
                 still perform themselves is named; AI only assists
  not_answered   this task is not already answered by a published page

Rules enforced by --check:
  * every record matches the schema above (types, Arabic-script *_ar text)
  * slugs are unique across data/use_cases.json and data/use_cases/*.json
  * source.url is http(s) with a host; source.read_date is a valid ISO date
  * every tools[].slug exists in data/tools.json
  * every related slug exists and is not the record itself
  * all five checks are true whenever status != "held"
  * status "published" requires a native Arabic signature (review.signer
    + signed_date); nothing may publish before that signature

Loading order (also the --sample order): data/use_cases.json first, then
data/use_cases/*.json sorted by filename, in-file order preserved. Each
file is either a bare list of records or an object holding the list under
"use_cases" (a "meta" object alongside it is ignored by the loader).

Usage:
  python3 ops/use_cases.py --check        # per-record PASS/FAIL, exit 0/1
  python3 ops/use_cases.py --sample N     # first N records for Arabic review
  python3 ops/use_cases.py --render-test  # render one draft in memory, no dist write
  python3 ops/use_cases.py                # same as --check
"""
import argparse
import html
import importlib.util
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
MAIN_REL = "data/use_cases.json"
BATCH_DIR_REL = "data/use_cases"
LIST_KEYS = ("use_cases", "use-cases", "usecases", "records")
CHECK_KEYS = ("demand", "one_task", "unique_fact", "saudi_acts", "not_answered")
STATUSES = ("draft", "published", "held")
RECORD_FIELDS = {
    "slug", "title_ar", "task_ar", "audience_ar", "search_intent_ar",
    "source", "unique_fact_ar", "steps_ar", "pitfalls_ar", "tools",
    "related", "status", "batch", "checks", "review",
}
AR_TEXT_FIELDS = (
    "title_ar", "task_ar", "audience_ar", "search_intent_ar", "unique_fact_ar",
)
SOURCE_FIELDS = {"title", "url", "read_date"}
TOOL_ENTRY_FIELDS = {"slug", "why_ar"}
REVIEW_FIELDS = {"arabic_signer", "signed_date"}
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ARABIC_RE = re.compile(r"[\u0600-\u06FF]")


class LoadError(Exception):
    """A data file is missing a usable record list or is not valid JSON."""


# ------------------------------------------------------------------ loading
def _records_from_doc(doc, rel):
    if isinstance(doc, list):
        return doc
    if isinstance(doc, dict):
        for key in LIST_KEYS:
            value = doc.get(key)
            if isinstance(value, list):
                return value
        raise LoadError(f"{rel}: no record list under any of {LIST_KEYS}")
    raise LoadError(f"{rel}: top level must be a list or an object")


def load_records_with_sources(root=ROOT):
    """Return [(record, rel_path), ...] from the main file plus batch files.

    A missing main file or batch directory contributes no records (the
    checker reports a missing main file itself); malformed JSON or a wrong
    top-level shape raises LoadError naming the file.
    """
    out = []
    main = root / MAIN_REL
    files = []
    if main.is_file():
        files.append(main)
    batch_dir = root / BATCH_DIR_REL
    if batch_dir.is_dir():
        files.extend(sorted(batch_dir.glob("*.json")))
    for path in files:
        rel = str(path.relative_to(root))
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise LoadError(f"{rel}: invalid JSON ({exc})") from exc
        for record in _records_from_doc(doc, rel):
            out.append((record, rel))
    return out


def load_records(root=ROOT):
    return [record for record, _rel in load_records_with_sources(root)]


def load_tool_slugs(root=ROOT):
    path = root / "data/tools.json"
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise LoadError(f"data/tools.json: invalid JSON ({exc})") from exc
    tools = doc.get("tools") if isinstance(doc, dict) else doc
    if not isinstance(tools, list):
        raise LoadError("data/tools.json: no tools list")
    return {t.get("slug") for t in tools if isinstance(t, dict)}


def load_tools_by_slug(root=ROOT):
    path = root / "data/tools.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    tools = doc.get("tools") if isinstance(doc, dict) else doc
    if not isinstance(tools, list):
        return {}
    return {t["slug"]: t for t in tools if isinstance(t, dict) and t.get("slug")}


# --------------------------------------------------------------- validation
def _valid_iso_date(value):
    if not isinstance(value, str) or not ISO_DATE_RE.match(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _valid_url(value):
    if not isinstance(value, str) or not value.strip():
        return False
    parsed = urlparse(value)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def _non_empty_str(value):
    return isinstance(value, str) and bool(value.strip())


def _check_ar_text(errors, label, value):
    if not _non_empty_str(value):
        errors.append(f"{label} must be a non-empty string")
    elif not ARABIC_RE.search(value):
        errors.append(f"{label} has no Arabic text")


def _check_ar_list(errors, label, value):
    if not isinstance(value, list) or not value:
        errors.append(f"{label} must be a non-empty list")
        return
    for i, item in enumerate(value):
        _check_ar_text(errors, f"{label}[{i}]", item)


def validate_record(record, tool_slugs, all_slugs):
    """Return the list of schema/rule errors for one record ([] = valid)."""
    errors = []
    if not isinstance(record, dict):
        return ["record is not an object"]
    for field in sorted(RECORD_FIELDS - set(record)):
        errors.append(f"missing field: {field}")
    for field in sorted(set(record) - RECORD_FIELDS):
        errors.append(f"unknown field: {field}")

    slug = record.get("slug")
    if not _non_empty_str(slug) or not SLUG_RE.match(slug or ""):
        errors.append("slug must match ^[a-z0-9]+(?:-[a-z0-9]+)*$")

    for field in AR_TEXT_FIELDS:
        if field in record:
            _check_ar_text(errors, field, record[field])

    if "source" in record:
        source = record["source"]
        if not isinstance(source, dict):
            errors.append("source must be an object {title, url, read_date}")
        else:
            for field in sorted(SOURCE_FIELDS - set(source)):
                errors.append(f"source missing field: {field}")
            for field in sorted(set(source) - SOURCE_FIELDS):
                errors.append(f"source unknown field: {field}")
            if "title" in source and not _non_empty_str(source["title"]):
                errors.append("source.title must be a non-empty string")
            if "url" in source and not _valid_url(source["url"]):
                errors.append("source.url must be an http(s) URL with a host")
            if "read_date" in source and not _valid_iso_date(source["read_date"]):
                errors.append("source.read_date must be a valid YYYY-MM-DD date")

    if "steps_ar" in record:
        _check_ar_list(errors, "steps_ar", record["steps_ar"])
    if "pitfalls_ar" in record:
        _check_ar_list(errors, "pitfalls_ar", record["pitfalls_ar"])

    if "tools" in record:
        tools = record["tools"]
        if not isinstance(tools, list):
            errors.append("tools must be a list")
        else:
            for i, entry in enumerate(tools):
                if not isinstance(entry, dict):
                    errors.append(f"tools[{i}] must be an object {{slug, why_ar}}")
                    continue
                for field in sorted(TOOL_ENTRY_FIELDS - set(entry)):
                    errors.append(f"tools[{i}] missing field: {field}")
                for field in sorted(set(entry) - TOOL_ENTRY_FIELDS):
                    errors.append(f"tools[{i}] unknown field: {field}")
                tslugs = entry.get("slug")
                if not _non_empty_str(tslugs):
                    errors.append(f"tools[{i}].slug must be a non-empty string")
                elif tslugs not in tool_slugs:
                    errors.append(f"tools[{i}].slug not in data/tools.json: {tslugs}")
                if "why_ar" in entry:
                    _check_ar_text(errors, f"tools[{i}].why_ar", entry["why_ar"])

    if "related" in record:
        related = record["related"]
        if not isinstance(related, list):
            errors.append("related must be a list of slugs")
        else:
            for i, rel_slug in enumerate(related):
                if not _non_empty_str(rel_slug) or not SLUG_RE.match(rel_slug or ""):
                    errors.append(f"related[{i}] must be a slug string")
                elif rel_slug == slug:
                    errors.append(f"related[{i}] is the record itself")
                elif rel_slug not in all_slugs:
                    errors.append(f"related[{i}] slug not found: {rel_slug}")

    status = record.get("status")
    if "status" in record and status not in STATUSES:
        errors.append(f"status must be one of {STATUSES}")

    if "batch" in record:
        batch = record["batch"]
        ok = (_non_empty_str(batch)
              or (isinstance(batch, int) and not isinstance(batch, bool) and batch >= 1))
        if not ok:
            errors.append("batch must be a non-empty string or a positive integer")

    if "checks" in record:
        checks = record["checks"]
        if not isinstance(checks, dict):
            errors.append("checks must be an object with the five worthiness keys")
        else:
            for key in CHECK_KEYS:
                if key not in checks:
                    errors.append(f"checks missing key: {key}")
            for key in sorted(set(checks) - set(CHECK_KEYS)):
                errors.append(f"checks unknown key: {key}")
            for key in CHECK_KEYS:
                if key in checks and not isinstance(checks[key], bool):
                    errors.append(f"checks.{key} must be a boolean")
            if status in ("draft", "published") and all(
                    isinstance(checks.get(k), bool) for k in CHECK_KEYS):
                false_keys = [k for k in CHECK_KEYS if not checks[k]]
                if false_keys:
                    errors.append(
                        f"all five checks must be true for status {status!r} "
                        f"(false: {', '.join(false_keys)})")

    if "review" in record:
        review = record["review"]
        review_ok = False
        if review is None:
            pass
        elif not isinstance(review, dict):
            errors.append("review must be an object {arabic_signer, signed_date} or null")
        else:
            for field in sorted(REVIEW_FIELDS - set(review)):
                errors.append(f"review missing field: {field}")
            for field in sorted(set(review) - REVIEW_FIELDS):
                errors.append(f"review unknown field: {field}")
            signer_ok = _non_empty_str(review.get("arabic_signer"))
            date_ok = _valid_iso_date(review.get("signed_date"))
            if "arabic_signer" in review and not signer_ok:
                errors.append("review.arabic_signer must be a non-empty string")
            if "signed_date" in review and not date_ok:
                errors.append("review.signed_date must be a valid YYYY-MM-DD date")
            review_ok = signer_ok and date_ok
        if status == "published" and not review_ok:
            errors.append(
                "published record has no native Arabic signature "
                "(review.arabic_signer + review.signed_date required)")
    return errors


def validate_all(records_with_sources, tool_slugs):
    """Return [(record, rel, errors), ...] with duplicate slugs flagged."""
    slugs = [r.get("slug") for r, _rel in records_with_sources
             if isinstance(r, dict) and _non_empty_str(r.get("slug"))]
    counts = Counter(slugs)
    all_slugs = set(slugs)
    results = []
    for record, rel in records_with_sources:
        errors = validate_record(
            record, tool_slugs, all_slugs) if isinstance(record, dict) \
            else ["record is not an object"]
        slug = record.get("slug") if isinstance(record, dict) else None
        if _non_empty_str(slug) and counts.get(slug, 0) > 1:
            errors.append(f"duplicate slug in records (x{counts[slug]})")
        results.append((record, rel, errors))
    return results


def is_publishable(record):
    """True only for signed published records (defense in depth for build)."""
    if not isinstance(record, dict) or record.get("status") != "published":
        return False
    review = record.get("review")
    return (isinstance(review, dict)
            and _non_empty_str(review.get("arabic_signer"))
            and _valid_iso_date(review.get("signed_date")))


def published_records(records):
    return [r for r in records if is_publishable(r)]


# --------------------------------------------------------------------- modes
def _slug_of(record):
    if isinstance(record, dict) and _non_empty_str(record.get("slug")):
        return record["slug"]
    return "<missing slug>"


def cmd_check(root=ROOT):
    file_errors = []
    if not (root / MAIN_REL).is_file():
        file_errors.append(f"{MAIN_REL}: missing")
    try:
        records_with_sources = load_records_with_sources(root)
    except LoadError as exc:
        print(f"FAIL {exc}")
        return 1
    try:
        tool_slugs = load_tool_slugs(root)
    except LoadError as exc:
        print(f"FAIL {exc}")
        return 1

    for rel_error in file_errors:
        print(f"FAIL {rel_error}")
    results = validate_all(records_with_sources, tool_slugs)
    passed = 0
    for record, rel, errors in results:
        if errors:
            print(f"FAIL {_slug_of(record)} ({rel}): {'; '.join(errors)}")
        else:
            passed += 1
            print(f"PASS {_slug_of(record)} ({rel})")
    failed = len(results) - passed + len(file_errors)
    ok = failed == 0 and bool(results)
    if not results and not file_errors:
        print(f"FAIL no use-case records found ({MAIN_REL} + {BATCH_DIR_REL}/*.json)")
    print(f"{'PASS' if ok else 'FAIL'} {len(results)} records: "
          f"{passed} passed, {len(results) - passed} failed")
    return 0 if ok else 1


def cmd_sample(n, root=ROOT):
    if n < 1:
        print(f"FAIL --sample N must be >= 1 (got {n})")
        return 1
    try:
        records = load_records(root)
    except LoadError as exc:
        print(f"FAIL {exc}")
        return 1
    for record in records[:n]:
        slug = record.get("slug", "") if isinstance(record, dict) else ""
        title = record.get("title_ar", "") if isinstance(record, dict) else ""
        print(f"{slug}\t{title}")
    return 0


def _load_build_module(root=ROOT):
    spec = importlib.util.spec_from_file_location(
        "ayar_site_build_render_test", root / "site" / "build.py")
    if spec is None or spec.loader is None:
        raise LoadError("cannot load site/build.py for render test")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def cmd_render_test(root=ROOT):
    try:
        records = load_records(root)
        tools_by_slug = load_tools_by_slug(root)
    except (LoadError, OSError, ValueError, KeyError) as exc:
        print(f"FAIL render-test load: {exc}")
        return 1
    draft = next((r for r in records
                  if isinstance(r, dict) and r.get("status") == "draft"), None)
    if draft is None:
        print("FAIL render-test: no draft record to render")
        return 1
    published_by_slug = {r["slug"]: r for r in published_records(records)
                         if _non_empty_str(r.get("slug"))}
    try:
        build_mod = _load_build_module(root)
        page = build_mod.build_ar_use_case_page(
            draft, tools_by_slug, published_by_slug)
    except Exception as exc:  # renderer failure is a test failure, loudly
        print(f"FAIL render-test {_slug_of(draft)}: renderer raised {exc!r}")
        return 1
    title_ar = draft.get("title_ar", "")
    steps = draft.get("steps_ar") or []
    first_step = steps[0] if steps else ""
    title_ok = bool(title_ar) and (title_ar in page or html.escape(title_ar) in page)
    step_ok = bool(first_step) and (first_step in page or html.escape(first_step) in page)
    if title_ok and step_ok:
        print(f"PASS render-test {_slug_of(draft)}: title and first step present "
              f"(in memory, no dist write)")
        return 0
    print(f"FAIL render-test {_slug_of(draft)}: "
          f"title_present={title_ok} first_step_present={step_ok}")
    return 1


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Ayar L2 use-case records: check, sample, render-test.")
    parser.add_argument("--check", action="store_true",
                        help="validate every record (default when no flag given)")
    parser.add_argument("--sample", type=int, metavar="N", default=None,
                        help="list the first N records chosen for Arabic review")
    parser.add_argument("--render-test", action="store_true",
                        help="render one draft record page in memory (no dist write)")
    args = parser.parse_args(argv)
    if args.sample is not None:
        return cmd_sample(args.sample)
    if args.render_test:
        return cmd_render_test()
    return cmd_check()


if __name__ == "__main__":
    sys.exit(main())
