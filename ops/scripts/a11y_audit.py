#!/usr/bin/env python3
"""Ayar accessibility audit (axe-core, WCAG 2.x A/AA + 2.2 AA) against a dist snapshot.

Serves a *copy* of dist over http.server bound to 127.0.0.1 on an ephemeral
port, injects axe-core, and runs the WCAG tag set on the hub routes plus
record (detail) pages. Missing routes are recorded as missing, not crashes.
Findings only: this script never edits site files.

Snapshot first (another lane may be rebuilding dist concurrently):
    cp -a dist /opt/data/cache/scratch/dist-a11y-snapshot
Run:
    PLAYWRIGHT_BROWSERS_PATH=/opt/data/.cache/ms-playwright \
      /opt/data/venvs/ayar-pw/bin/python ops/scripts/a11y_audit.py

Exit: 0 = no violations, 1 = at least one A/AA violation, 2 = audit could
not run (missing serve dir / browser / axe unavailable).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT_DIR = Path("/opt/data/cache/scratch/dist-a11y-snapshot")
DEFAULT_JSON = REPO_ROOT / "ops" / "reports" / "a11y-2026-12-06.json"
AXE_CDN = "https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.10.2/axe.min.js"
AXE_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]

REQUIRED_HUBS = ["/", "/tools/", "/use-cases/", "/guides/", "/careers/", "/local/"]
EXTRA_HUBS = [
    "/about/", "/benchmark/", "/methodology/", "/prompts/", "/context/",
    "/newsletter/", "/sponsor/", "/submit/", "/corrections/",
    "/ar/", "/ar/tools/", "/ar/prompts/", "/en/",
]
RECORD_PREFIXES = ("tools", "prompts", "context", "decide")
RECORDS_PER_PREFIX = 2
MIN_AUDITED = 12


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):  # noqa: A002 - stdlib signature
        pass


def default_serve_dir() -> Path:
    return REPO_ROOT / "dist"


def page_url_path(html_rel: str) -> str:
    """dist-relative html path -> canonical URL path."""
    if html_rel == "index.html":
        return "/"
    if html_rel.endswith("/index.html"):
        return "/" + html_rel[: -len("index.html")]
    return "/" + html_rel


def fs_path_for_url(serve_dir: Path, url_path: str) -> Path:
    if url_path.endswith("/"):
        return serve_dir / url_path.lstrip("/") / "index.html"
    return serve_dir / url_path.lstrip("/")


def discover_pages(serve_dir: Path) -> list[str]:
    pages = []
    for html in sorted(serve_dir.rglob("*.html")):
        rel = html.relative_to(serve_dir).as_posix()
        pages.append(page_url_path(rel))
    return pages


def select_pages(serve_dir: Path, only: list[str] | None) -> list[str]:
    if only:
        return list(dict.fromkeys(p if p.startswith("/") else "/" + p for p in only))
    discovered = discover_pages(serve_dir)
    selected: list[str] = list(REQUIRED_HUBS) + list(EXTRA_HUBS)
    # Record pages: first RECORDS_PER_PREFIX (sorted) under each record prefix.
    for prefix in RECORD_PREFIXES:
        records = [p for p in discovered
                   if p.startswith(f"/{prefix}/") and p.count("/") == 3]
        selected += sorted(records)[:RECORDS_PER_PREFIX]
    selected += ["/newsletter/issue-001/", "/sponsor/one-pager/"]
    selected = list(dict.fromkeys(selected))
    # Top up with discovered pages until at least MIN_AUDITED present pages.
    present = sum(1 for p in selected if fs_path_for_url(serve_dir, p).is_file())
    for p in discovered:
        if present >= MIN_AUDITED:
            break
        if p not in selected:
            selected.append(p)
            present += 1
    return selected


def find_local_axe(explicit: str | None) -> Path | None:
    candidates = []
    if explicit:
        candidates.append(Path(explicit))
    if os.environ.get("AXE_CORE_PATH"):
        candidates.append(Path(os.environ["AXE_CORE_PATH"]))
    candidates += [
        Path(__file__).resolve().parent / "axe.min.js",
        REPO_ROOT / "ops" / "scripts" / "axe.min.js",
        REPO_ROOT / "node_modules" / "axe-core" / "axe.min.js",
    ]
    for c in candidates:
        if c.is_file():
            return c
    return None


def inject_axe(page, cdn_url: str, local_axe: Path | None) -> str:
    """Inject axe-core; return how ('cdn' | 'cdn-download' | 'local'). Raise on failure."""
    try:
        page.add_script_tag(url=cdn_url)
        if page.evaluate("() => typeof window.axe !== 'undefined'"):
            return "cdn"
    except Exception:
        pass
    try:
        req = urllib.request.Request(cdn_url, headers={"User-Agent": "ayar-a11y-audit"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            content = resp.read().decode("utf-8", "replace")
        if "axe" in content:
            page.add_script_tag(content=content)
            if page.evaluate("() => typeof window.axe !== 'undefined'"):
                return "cdn-download"
    except Exception:
        pass
    if local_axe is not None:
        page.add_script_tag(path=str(local_axe))
        if page.evaluate("() => typeof window.axe !== 'undefined'"):
            return "local"
    raise RuntimeError("axe-core unavailable via CDN and no local copy")


def slim_violations(violations: list[dict]) -> list[dict]:
    out = []
    for v in violations:
        nodes = []
        for n in v.get("nodes", []):
            nodes.append({
                "html": (n.get("html") or "")[:500],
                "target": n.get("target"),
                "failureSummary": (n.get("failureSummary") or "")[:500],
            })
        out.append({
            "id": v.get("id"),
            "impact": v.get("impact"),
            "help": v.get("help"),
            "description": v.get("description"),
            "wcagTags": v.get("tags", []),
            "nodeCount": len(nodes),
            "nodes": nodes,
        })
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "Ayar a11y audit").splitlines()[0])
    ap.add_argument("--dist", "--serve-dir", dest="serve_dir", default=None,
                    help="directory to serve (default: repo dist; pass a snapshot copy explicitly)")
    ap.add_argument("--json-out", default=str(DEFAULT_JSON))
    ap.add_argument("--cdn-url", default=AXE_CDN)
    ap.add_argument("--axe-path", default=None, help="local axe.min.js fallback")
    ap.add_argument("--page", action="append", default=None,
                    help="audit only this URL path (repeatable); default: hubs + records")
    args = ap.parse_args(argv)

    serve_dir = Path(args.serve_dir) if args.serve_dir else default_serve_dir()
    if not serve_dir.is_dir():
        print(f"error: serve dir not found: {serve_dir}", file=sys.stderr)
        return 2

    os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/opt/data/.cache/ms-playwright")
    from playwright.sync_api import sync_playwright  # deferred: clear error if absent

    local_axe = find_local_axe(args.axe_path)
    selected = select_pages(serve_dir, args.page)

    handler = partial(QuietHandler, directory=str(serve_dir))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{port}"

    results: list[dict] = []
    missing: list[str] = []
    axe_sources: Counter[str] = Counter()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True, args=["--no-sandbox"])
            page = browser.new_page()
            for url_path in selected:
                if not fs_path_for_url(serve_dir, url_path).is_file():
                    missing.append(url_path)
                    results.append({"path": url_path, "status": "missing",
                                    "violations": [], "violationNodes": 0})
                    print(f"MISSING {url_path}")
                    continue
                entry = {"path": url_path, "status": "error", "violations": [], "violationNodes": 0}
                try:
                    resp = page.goto(base_url + url_path, wait_until="load", timeout=30000)
                    entry["httpStatus"] = resp.status if resp else None
                    if resp is not None and resp.status >= 400:
                        entry["status"] = "missing"
                        missing.append(url_path)
                        results.append(entry)
                        print(f"MISSING {url_path} (http {resp.status})")
                        continue
                    try:
                        source = inject_axe(page, args.cdn_url, local_axe)
                        axe_sources[source] += 1
                        entry["axeSource"] = source
                    except Exception as exc:
                        entry["error"] = f"axe unavailable: {exc}"
                        results.append(entry)
                        print(f"ERROR {url_path}: axe unavailable")
                        continue
                    raw = page.evaluate("""async (tags) => {
                        return await axe.run(document, {runOnly: {type: 'tag', values: tags}});
                    }""", AXE_TAGS)
                    violations = slim_violations(raw.get("violations", []))
                    entry["status"] = "audited"
                    entry["violations"] = violations
                    entry["violationNodes"] = sum(v["nodeCount"] for v in violations)
                    entry["passes"] = len(raw.get("passes", []))
                    entry["incomplete"] = len(raw.get("incomplete", []))
                    entry["incompleteRules"] = [
                        {"id": i.get("id"), "impact": i.get("impact"),
                         "nodeCount": len(i.get("nodes", []))}
                        for i in raw.get("incomplete", [])
                    ]
                    print(f"AUDITED {url_path}: {len(violations)} rule(s), "
                          f"{entry['violationNodes']} node(s)")
                except Exception as exc:  # per-page isolation: record, don't crash the run
                    entry["error"] = str(exc)[:500]
                    print(f"ERROR {url_path}: {exc}")
                results.append(entry)
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

    audited = [r for r in results if r["status"] == "audited"]
    if selected and not audited and not missing:
        print("error: no pages audited and none missing (axe/browser failure?)", file=sys.stderr)
        return 2
    if audited == [] and any(r["status"] == "error" for r in results):
        print("error: axe unavailable on every present page", file=sys.stderr)
        return 2

    by_impact: Counter[str] = Counter()
    by_rule: dict[str, dict] = {}
    total_nodes = 0
    rule_hits = 0
    for r in audited:
        total_nodes += r["violationNodes"]
        for v in r["violations"]:
            rule_hits += 1
            impact = v["impact"] or "unknown"
            by_impact[impact] += v["nodeCount"]
            slot = by_rule.setdefault(v["id"], {"impact": impact, "nodes": 0, "pages": 0})
            slot["nodes"] += v["nodeCount"]
            slot["pages"] += 1

    report = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "serveDir": str(serve_dir),
        "baseUrl": base_url,
        "axeCdn": args.cdn_url,
        "axeSources": dict(axe_sources),
        "tags": AXE_TAGS,
        "pagesAttempted": len(selected),
        "pagesAudited": len(audited),
        "pagesMissing": missing,
        "totalViolationNodes": total_nodes,
        "totalViolationRuleHits": rule_hits,
        "byImpact": dict(by_impact),
        "byRule": by_rule,
        "results": results,
    }
    json_out = Path(args.json_out)
    json_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"\nSummary: attempted={len(selected)} audited={len(audited)} missing={len(missing)} "
          f"violationNodes={total_nodes} violationRuleHits={rule_hits}")
    print("By impact (nodes): " + (", ".join(f"{k}={by_impact[k]}" for k in sorted(by_impact)) or "(none)"))
    if by_rule:
        print("By rule (nodes across pages):")
        for rule in sorted(by_rule, key=lambda r: (-by_rule[r]["nodes"], r)):
            s = by_rule[rule]
            print(f"  {rule} [{s['impact']}]: {s['nodes']} node(s) on {s['pages']} page(s)")
    if missing:
        print("Missing routes: " + ", ".join(missing))
    print(f"JSON written: {json_out}")
    return 1 if total_nodes > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
