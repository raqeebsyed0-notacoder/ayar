#!/usr/bin/env python3
"""Send the Founder the exact copy under approval, as a file, from Ayar's own bot.

The approval gate is keyed to the sha256 of the copy, so the file he receives must be
byte for byte the file that `ops/approve_post.py` will hash. A Telegram text message
truncates near 4,000 characters and reflows paragraphs, so copy that long travels as a
document instead.

    python3 ops/scripts/send_founder_copy.py --file ops/state/article_2026-12-04.md \
        --caption "Article copy for approval: The blank cell in an Arabic AI evaluation"

Prints SENT <message_id> or FAILED <reason>. Exit 0 only when Telegram accepted it.
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from alert_founder import FOUNDER_CHAT_ID, bot_token  # noqa: E402


def send_document(path: Path, caption: str) -> int:
    if not path.is_file():
        raise SystemExit(f"FAILED no such file: {path}")
    boundary = uuid.uuid4().hex
    body = bytearray()

    def field(name: str, value: str) -> None:
        body.extend(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
        )

    field("chat_id", str(FOUNDER_CHAT_ID))
    field("caption", caption[:1000])
    body.extend(
        f'--{boundary}\r\nContent-Disposition: form-data; name="document"; filename="{path.name}"\r\n'
        "Content-Type: text/markdown; charset=utf-8\r\n\r\n".encode()
    )
    body.extend(path.read_bytes())
    body.extend(b"\r\n")
    body.extend(f"--{boundary}--\r\n".encode())

    req = urllib.request.Request(
        f"https://api.telegram.org/bot{bot_token()}/sendDocument",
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
    ap.add_argument("--file", required=True, help="path to the exact copy under approval")
    ap.add_argument("--caption", default="", help="one or two lines shown above the file")
    ap.add_argument("--dry-run", action="store_true", help="print what would be sent")
    a = ap.parse_args()
    path = Path(a.file)
    if a.dry_run:
        print(f"DRY RUN document {path} ({path.stat().st_size} bytes)\ncaption: {a.caption}")
        return 0
    print(f"SENT {send_document(path, a.caption)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
