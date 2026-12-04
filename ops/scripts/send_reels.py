#!/usr/bin/env python3
"""Send the reel set to the Founder's Telegram DM from Ayar's own bot.

Uses the same credential path as alert_founder.py (profile .env -> TELEGRAM_BOT_TOKEN,
which is @Dialectaiksabot). Sends one header note, then each video as a real video
attachment with its own caption, and prints one SENT <message_id> <file> line per item.

    python3 ops/scripts/send_reels.py
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

FOUNDER_CHAT_ID = 7264571310
PROFILE_ENV = Path("/home/euphoria/euphoria-v2/.hermes/profiles/dialectai/.env")
HERE = Path(__file__).resolve().parents[1]          # .../ayar/ops
REEL_DIR = HERE / "brand" / "reels" / "out"

HEADER = (
    "AYAR — Day 1 reels for approval\n\n"
    "One content, three directions. Arabic voice, English subtitles, 1080x1920, 21.7s each.\n\n"
    "1 / cinema — documentary still\n"
    "2 / instrument — measurement readout\n"
    "3 / kinetic — type and ground flip\n\n"
    "Which direction runs on Day 1?"
)

ITEMS = [
    ("ayar-reel-01-cinema.mp4", "01 — CINEMA · الفيلم"),
    ("ayar-reel-02-instrument.mp4", "02 — INSTRUMENT · الجهاز"),
    ("ayar-reel-03-kinetic.mp4", "03 — KINETIC · الانقسام"),
]


def bot_token() -> str:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if token:
        return token
    for line in PROFILE_ENV.read_text().splitlines():
        m = re.match(r"^TELEGRAM_BOT_TOKEN=(.*)$", line.strip())
        if m:
            return m.group(1).strip().strip('"').strip("'")
    raise SystemExit("FAILED no TELEGRAM_BOT_TOKEN in env or profile .env")


def api(method: str, payload: dict | None = None, files: dict | None = None,
        timeout: int = 180) -> dict:
    token = bot_token()
    if files is None:
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{token}/{method}",
            data=json.dumps(payload or {}).encode(),
            headers={"Content-Type": "application/json"})
    else:
        boundary = uuid.uuid4().hex
        body = bytearray()
        for k, v in (payload or {}).items():
            body.extend(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
        for k, (name, data, mime) in files.items():
            body.extend(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"; '
                        f'filename="{name}"\r\nContent-Type: {mime}\r\n\r\n'.encode())
            body.extend(data)
            body.extend(b"\r\n")
        body.extend(f"--{boundary}--\r\n".encode())
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{token}/{method}", data=bytes(body),
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"FAILED {method} HTTP {e.code}: {e.read()[:300].decode(errors='replace')}")
    except urllib.error.URLError as e:
        raise SystemExit(f"FAILED {method} unreachable: {e.reason}")


def send_video(path: Path, caption: str, tries: int = 3) -> int:
    """One file, retried on connection reset -- never re-sends a file that already
    returned a message id."""
    last = None
    for attempt in range(1, tries + 1):
        try:
            r = api("sendVideo",
                    {"chat_id": FOUNDER_CHAT_ID, "caption": caption, "supports_streaming": "true"},
                    files={"video": (path.name, path.read_bytes(), "video/mp4")})
            if r.get("ok"):
                return r["result"]["message_id"]
            last = str(r)[:300]
        except SystemExit as e:                      # api() raises on transport failure
            last = str(e)
        print(f"  retry {attempt}/{tries} for {path.name}: {last}")
        time.sleep(6)
    raise SystemExit(f"FAILED {path.name} after {tries} tries: {last}")


def send_samples() -> int:
    """Audition the free female voices on the real Day-1 lines."""
    json_path = REEL_DIR / "voice-samples" / "samples.json"
    rows = json.loads(json_path.read_text(encoding="utf-8"))
    note = api("sendMessage", {"chat_id": FOUNDER_CHAT_ID, "disable_web_page_preview": True,
        "text": "AYAR — voice test, female\n\nSame two lines from the Day 1 reel, five free Arabic "
                "female voices. The reels are now built on 1 (Saudi); say a number and I rebuild "
                "all three on that voice.\n\n1 Saudi / 2 Emirati / 3 Kuwaiti / 4 Qatari / 5 Bahraini"})
    if not note.get("ok"):
        raise SystemExit(f"FAILED header: {note}")
    print(f"SENT {note['result']['message_id']} (voice header)")
    for i, row in enumerate(rows, start=1):
        path = Path(row["file"])
        if not path.is_file():
            raise SystemExit(f"FAILED missing {path}")
        r = api("sendAudio",
                {"chat_id": FOUNDER_CHAT_ID, "caption": f"{i}. {row['label']}", "title": row["label"]},
                files={"audio": (path.name, path.read_bytes(), "audio/mpeg")})
        if not r.get("ok"):
            raise SystemExit(f"FAILED {path.name}: {str(r)[:300]}")
        print(f"SENT {r['result']['message_id']} {row['label']}")
        time.sleep(2)
    return 0


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--samples":
        return send_samples()
    only = [int(x) for x in (sys.argv[1].split(",") if len(sys.argv) > 1 else [])]
    me = api("getMe")
    if not me.get("ok"):
        raise SystemExit(f"FAILED getMe: {me}")
    bot = me["result"].get("username")
    chat = api("getChat", {"chat_id": FOUNDER_CHAT_ID})
    if not chat.get("ok"):
        raise SystemExit(f"FAILED getChat: {chat}")
    print(f"BOT @{bot}  CHAT {chat['result'].get('type')} {chat['result'].get('first_name','')}"
          f" id={chat['result'].get('id')}")

    if not only:
        note = api("sendMessage", {"chat_id": FOUNDER_CHAT_ID, "text": HEADER,
                                   "disable_web_page_preview": True})
        if not note.get("ok"):
            raise SystemExit(f"FAILED header: {note}")
        print(f"SENT {note['result']['message_id']} (header)")

    for idx, (name, caption) in enumerate(ITEMS, start=1):
        if only and idx not in only:
            continue
        path = REEL_DIR / name
        if not path.is_file():
            raise SystemExit(f"FAILED missing {path}")
        mid = send_video(path, caption)
        print(f"SENT {mid} {name} {path.stat().st_size} bytes")
        time.sleep(3)
    return 0


if __name__ == "__main__":
    sys.exit(main())
