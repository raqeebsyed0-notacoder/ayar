#!/usr/bin/env python3
"""Print the GitHub OAuth token from ~/.config/gh/hosts.yml, nothing else.

Used by the release path: the token is passed to git through an inline
credential helper so it never appears in argv, a log, or a committed file.
"""
import os
import re

p = os.path.expanduser("~/.config/gh/hosts.yml")
txt = open(p, encoding="utf-8").read()
m = re.search(r"oauth_token:\s*([A-Za-z0-9_\-]+)", txt)
if not m:
    raise SystemExit("no oauth_token in hosts.yml")
print(m.group(1))
