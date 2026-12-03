#!/usr/bin/env python3
"""Upload a binary file to the Euphoria knowledge vault (GitHub is the only store).

The vault client (ek-vault.py) moves text only; PNGs need base64 in the same call.

Usage: python3 ops/scripts/vault_put_bin.py <local-file> <vault-path> [--message "..."]
"""
from __future__ import annotations

import base64
import json
import os
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request

import yaml

REPO = os.environ.get("EK_REPO", "raqeebsyed0-notacoder/obsidian-euphoria-knowledge")
BRANCH = os.environ.get("EK_BRANCH", "main")
API = "https://api.github.com"


def token() -> str:
    t = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if t:
        return t.strip()
    cfg = pathlib.Path(os.path.expanduser("~/.config/gh/hosts.yml"))
    return yaml.safe_load(cfg.read_text())["github.com"]["oauth_token"]


def call(method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(f"{API}{path}", data=data, method=method)
    req.add_header("Authorization", f"Bearer {token()}")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    req.add_header("User-Agent", "ayar-vault-put")
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode()[:300]}


def sha_of(path: str) -> str | None:
    code, body = call("GET", f"/repos/{REPO}/contents/{urllib.parse.quote(path)}?ref={BRANCH}")
    return body.get("sha") if code == 200 else None


def put(local: pathlib.Path, vpath: str, message: str) -> None:
    existing = sha_of(vpath)
    payload = {
        "message": message,
        "content": base64.b64encode(local.read_bytes()).decode(),
        "branch": BRANCH,
    }
    if existing:
        payload["sha"] = existing
    code, body = call("PUT", f"/repos/{REPO}/contents/{urllib.parse.quote(vpath)}", payload)
    if code in (200, 201):
        size = body.get("content", {}).get("size")
        print(f"OK   {vpath}  {size} bytes  {'updated' if existing else 'created'}")
    else:
        print(f"FAIL {vpath}  {code} {body}")
        raise SystemExit(1)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    msg = "AYAR: brand designs"
    if "--message" in sys.argv:
        msg = sys.argv[sys.argv.index("--message") + 1]
    put(pathlib.Path(args[0]), args[1], msg)
