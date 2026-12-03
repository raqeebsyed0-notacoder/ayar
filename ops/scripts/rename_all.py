#!/usr/bin/env python3
"""Full Ayar -> Ayar rename: text, filenames, directories, and the worktree path.

Order matters. Text is rewritten first (so paths point at the new folder before it moves),
then files and directories are renamed, then the caller moves the folder itself.

Never rewritten: the machine record of what was actually sent or published.
"""
import re
import shutil
import sys
from pathlib import Path

REPO = Path("/home/euphoria/ayar")
PROFILE = Path("/home/euphoria/euphoria-v2/.hermes/profiles/dialectai")

SKIP_PARTS = (
    "/.git/", "/dist/", "/node_modules/", "/.venv", "/__pycache__/",
    "/data/laya/", "/ops/logs/", "/cron/output/", "/state-snapshots/",
    "/pending/", "/attachments/", "/sessions/", "/cache/", "/ops/state/",
)
SKIP_FILES = {
    "data/outreach.json", "data/x.json", "data/linkedin.json", "data/reddit.json",
    "data/apollo-prospects.json", "data/paced_send_state.json",
}

ORDERED = [
    ("/home/euphoria/ayar", "/home/euphoria/ayar"),
    ("~/ayar", "~/ayar"),
    ("https://ayar-orpin.vercel.app", "https://ayar-orpin.vercel.app"),
    ("ayar-orpin.vercel.app", "ayar-orpin.vercel.app"),
    ("ayar.com.sa", "ayar.com.sa"),
    ("Ayar", "Ayar"),
    ("AYAR_", "AYAR_"),
    ("AYAR", "AYAR"),
    ("عيار", "عيار"),
    ("ayar-", "ayar-"),
    ("ayar_", "ayar_"),
    ("ayar/", "ayar/"),
    ("ayar", "ayar"),
]


def text_files(root: Path):
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        rel = p.as_posix()
        if any(s in rel + "/" for s in SKIP_PARTS):
            continue
        if rel.endswith(tuple(SKIP_FILES)) or ".bak-" in p.name:
            continue
        if p.suffix.lower() not in (".md", ".py", ".sh", ".yaml", ".yml", ".json", ".toml",
                                    ".txt", ".html", ".css", ".svg", ".cfg", ".ini", ".service"):
            continue
        try:
            if p.stat().st_size > 3_000_000:
                continue
            yield p, p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue


def rewrite(apply: bool):
    total = files = 0
    for root in (REPO, PROFILE):
        for p, text in text_files(root):
            new = text
            hits = 0
            for old, rep in ORDERED:
                n = new.count(old)
                if n:
                    hits += n
                    new = new.replace(old, rep)
            if hits and new != text:
                if apply:
                    p.write_text(new, encoding="utf-8")
                files += 1
                total += hits
                if hits >= 3:
                    print(f"{hits:>4}  {p.as_posix().replace('/home/euphoria', '')}")
    return total, files


def rename_paths(apply: bool):
    moved = []
    for root in (REPO, PROFILE):
        items = sorted(root.rglob("*ayar*"), key=lambda x: len(x.parts), reverse=True)
        for p in items:
            if any(s in p.as_posix() for s in ("/.git/", "/node_modules/", "/data/laya/")):
                continue
            target = p.with_name(p.name.replace("ayar", "ayar"))
            if target.exists():
                print("skip (exists):", target)
                continue
            if apply:
                p.rename(target)
            moved.append(p.as_posix().replace("/home/euphoria", ""))
    return moved


if __name__ == "__main__":
    apply = "--apply" in sys.argv
    t, f = rewrite(apply)
    print(f"\nTEXT: {t} replacements in {f} files {'(applied)' if apply else '(dry)'}")
    mv = rename_paths(apply)
    print(f"PATHS: {len(mv)} renamed {'(applied)' if apply else '(dry)'}")
    for m in mv[:40]:
        print("   ", m)
