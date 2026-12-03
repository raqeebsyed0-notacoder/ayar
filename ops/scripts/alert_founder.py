#!/usr/bin/env python3
"""Send the Founder one alert from Ayar's own bot (@Dialectaiksabot).

Use when a run is blocked on something only he can decide or unblock:
a credential, a refusal that is not ours to bypass, a channel that will not
take a post, spend above the ceiling, or two readings that contradict.

    python3 ops/scripts/alert_founder.py --title "Postiz refused Instagram" \
        --detail "publish returned 400 image required for IG; retried with the card, same answer" \
        --decision "Connect IG media folder or post IG from the phone"

Prints one line: SENT <message_id> or FAILED <reason>.
Exit 0 only when Telegram accepted the message.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

FOUNDER_CHAT_ID = 7264571310
PROFILE_ENV = Path("/home/euphoria/euphoria-v2/.hermes/profiles/dialectai/.env")


def bot_token() -> str:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if token:
        return token
    for line in PROFILE_ENV.read_text().splitlines():
        m = re.match(r"^TELEGRAM_BOT_TOKEN=(.*)$", line.strip())
        if m:
            return m.group(1).strip().strip('"').strip("'")
    raise SystemExit("FAILED no TELEGRAM_BOT_TOKEN in env or profile .env")


def send(text: str) -> int:
    body = json.dumps({"chat_id": FOUNDER_CHAT_ID, "text": text[:3800],
                       "disable_web_page_preview": True}).encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{bot_token()}/sendMessage",
        data=body, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            payload = json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"FAILED telegram HTTP {e.code}: {e.read()[:200].decode(errors='replace')}")
    except urllib.error.URLError as e:
        raise SystemExit(f"FAILED telegram unreachable: {e.reason}")
    if not payload.get("ok"):
        raise SystemExit(f"FAILED telegram refused: {str(payload)[:200]}")
    return payload["result"]["message_id"]


def send_photo(path: Path, caption: str) -> int:
    """Post the rendered artifact, not a description of it."""
    if not path.is_file():
        raise SystemExit(f"FAILED no such file: {path}")
    boundary = uuid.uuid4().hex
    body = bytearray()

    def field(name: str, value: str) -> None:
        body.extend(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())

    field("chat_id", str(FOUNDER_CHAT_ID))
    field("caption", caption[:1000])
    body.extend(
        f'--{boundary}\r\nContent-Disposition: form-data; name="photo"; filename="{path.name}"\r\n'
        "Content-Type: image/png\r\n\r\n".encode()
    )
    body.extend(path.read_bytes())
    body.extend(b"\r\n")
    body.extend(f"--{boundary}--\r\n".encode())

    req = urllib.request.Request(
        f"https://api.telegram.org/bot{bot_token()}/sendPhoto",
        data=bytes(body),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            payload = json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"FAILED telegram HTTP {e.code}: {e.read()[:200].decode(errors='replace')}")
    except urllib.error.URLError as e:
        raise SystemExit(f"FAILED telegram unreachable: {e.reason}")
    if not payload.get("ok"):
        raise SystemExit(f"FAILED telegram refused: {str(payload)[:200]}")
    return payload["result"]["message_id"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--title", required=True, help="what broke, one line")
    ap.add_argument("--detail", default="", help="what was tried and what it returned")
    ap.add_argument("--decision", default="", help="the one thing only the Founder can do")
    ap.add_argument("--photo", default="", help="absolute path to a PNG/JPEG to send as the caption image")
    ap.add_argument("--dry-run", action="store_true", help="print the message, send nothing")
    a = ap.parse_args()

    parts = [f"AYAR: {a.title.strip()}"]
    if a.detail.strip():
        parts.append(f"Tried: {a.detail.strip()}")
    if a.decision.strip():
        parts.append(f"Need: {a.decision.strip()}")
    text = "\n\n".join(parts)

    if a.dry_run:
        print("DRY RUN message:\n" + text)
        return 0
    if a.photo:
        print(f"SENT {send_photo(Path(a.photo), text)}")
        return 0
    print(f"SENT {send(text)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
