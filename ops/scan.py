#!/usr/bin/env python3
"""Ayar daily scan: is every listed tool still alive, and has its page changed?

Writes ops/reports/scan-<date>.json and .md. Change detection is a content hash, so a
vendor quietly editing a price or a licence shows up as a diff prompt for the agent.

Run: python3 ops/scan.py [--limit N]
"""
import argparse
import hashlib
import json
import ssl
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "ops" / "state" / "hashes.json"
REPORTS = ROOT / "ops" / "reports"
UA = "Mozilla/5.0 (compatible; AyarBot/1.0; +https://ayar-orpin.vercel.app/methodology/)"


def hf_fingerprint(url: str) -> str | None:
    """Fingerprint a Hugging Face model by its card metadata, not its rendered HTML.

    A model page's HTML carries download counters, badges and "spaces" lists that change
    daily, so hashing it reported a false CHANGED on every run. The fields that actually
    matter for a listing — licence, last card edit, pipeline — come from the API.
    """
    path = url.split("huggingface.co/", 1)[-1].split("?", 1)[0].strip("/")
    if path.count("/") < 1 or not path:
        return None
    api = "https://huggingface.co/api/models/" + path
    req = urllib.request.Request(api, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25) as r:
        d = json.loads(r.read().decode())
    card = d.get("cardData") or {}
    parts = [str(card.get("license")), str(d.get("lastModified")), str(d.get("pipeline_tag")),
             str((d.get("safetensors") or {}).get("total"))]
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:16]


def fetch(url: str) -> tuple[int, str, bytes]:
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "ar,en;q=0.8",
    })
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=25, context=ctx) as r:
        body = r.read(400_000)
        return r.status, r.geturl(), body


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    tools = json.loads((ROOT / "data" / "tools.json").read_text(encoding="utf-8"))["tools"]
    if args.limit:
        tools = tools[: args.limit]
    state = json.loads(STATE.read_text()) if STATE.exists() else {}

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    results = []
    for t in tools:
        url = t["url"]
        mode = t.get("scan", "content")  # content | hf | status
        rec = {"slug": t["slug"], "name": t["name"], "url": url, "scan": mode}
        try:
            status, final, body = fetch(url)
            rec.update(status=status, final_url=final, bytes=len(body), ok=200 <= status < 400)
            digest = None
            if mode == "status":
                # A JS app or a code host redraws its HTML constantly; the only honest
                # signal there is liveness, so we do not claim to detect content change.
                rec["changed"] = False
                rec["note"] = "liveness only (scan: status)"
            elif mode == "hf":
                try:
                    digest = hf_fingerprint(url)
                except Exception as e:  # noqa: BLE001 - API hiccup must not read as a change
                    rec["fingerprint_error"] = type(e).__name__
            if mode == "content":
                digest = hashlib.sha256(body).hexdigest()[:16]
            if digest:
                rec["hash"] = digest
                prev = state.get(t["slug"], {}).get("hash")
                rec["changed"] = bool(prev and prev != digest)
                rec["first_seen"] = not prev
                state[t["slug"]] = {"hash": digest, "checked": today, "url": final, "mode": mode}

        except urllib.error.HTTPError as e:
            # 403/429 from a vendor site is bot protection, not a dead link.
            blocked = e.code in (401, 403, 429)
            rec.update(ok=blocked, blocked=blocked, status=e.code,
                       error=f"HTTP {e.code}" + (" (bot wall — verify manually)" if blocked else ""))
            if mode == "status":
                # Liveness-only tools (JS apps) must not report a content change from a bot wall.
                rec["changed"] = False
                rec["note"] = "liveness only (scan: status)"
            elif blocked:
                # Escalate to a real browser and record that the page is alive.
                try:
                    r = subprocess.run(
                        [sys.executable, str(ROOT / "ops" / "fetch_blocked.py"), url, "--text"],
                        capture_output=True, text=True, timeout=120)
                    if r.returncode == 0 and len(r.stdout) > 1500:
                        rec.update(escalated="playwright", bytes=len(r.stdout))
                        digest = hashlib.sha256(r.stdout.encode()).hexdigest()[:16]
                        rec["hash"] = digest
                        prev = state.get(t["slug"], {}).get("hash")
                        rec["changed"] = bool(prev and prev != digest)
                        state[t["slug"]] = {"hash": digest, "checked": today, "url": url}
                        rec["error"] = f"HTTP {e.code} — cleared via browser"
                    else:
                        rec["error"] += " | challenge page: needs camoufox or a live browser session"
                except Exception as e2:  # noqa: BLE001
                    rec["escalation_error"] = type(e2).__name__
        except Exception as e:  # noqa: BLE001 - network variety
            rec.update(ok=False, status=None, error=type(e).__name__ + ": " + str(e)[:120])
        results.append(rec)
        flag = "OK " if rec.get("ok") else "FAIL"
        chg = " CHANGED" if rec.get("changed") else ""
        print(f"{flag} {rec['name'][:34]:34} {rec.get('status')}{chg}")

    REPORTS.mkdir(parents=True, exist_ok=True)
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=2), encoding="utf-8")

    ok = [r for r in results if r.get("ok")]
    down = [r for r in results if not r.get("ok")]
    changed = [r for r in results if r.get("changed")]

    payload = {"date": today, "checked": len(results), "up": len(ok), "down": len(down),
               "changed": len(changed), "results": results}
    (REPORTS / f"scan-{today}.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    lines = [f"# Scan {today}", "",
             f"- checked: {len(results)}", f"- reachable: {len(ok)}",
             f"- failing: {len(down)}", f"- changed since last scan: {len(changed)}", ""]
    if down:
        lines += ["## Failing (needs a look)", ""]
        lines += [f"- **{r['name']}** — {r.get('error') or r.get('status')} — {r['url']}" for r in down]
        lines.append("")
    if changed:
        lines += ["## Pages that changed (re-verify price, licence, access)", ""]
        lines += [f"- **{r['name']}** — {r['url']}" for r in changed]
        lines.append("")
    (REPORTS / f"scan-{today}.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"\n{len(ok)}/{len(results)} reachable, {len(changed)} changed -> {REPORTS}/scan-{today}.md")
    return 0 if not down else 1


if __name__ == "__main__":
    sys.exit(main())
