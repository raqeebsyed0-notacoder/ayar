#!/usr/bin/env python3
"""Push the corrected 30-day plan back to the Founder's vault repo."""
import base64
import json
import re
import urllib.request
from pathlib import Path

HOME = Path.home()
tok = re.search(r"oauth_token:\s*(\S+)", (HOME / ".config/gh/hosts.yml").read_text()).group(1)

path_in_repo = "AYAR/%D9%90Ayar%2030-Day%20Social%20Content%20Plan%20(6%20Dec%202026%20to%204%20Jan%202027).md"
api = ("https://api.github.com/repos/raqeebsyed0-notacoder/obsidian-euphoria-knowledge/contents/"
       + path_in_repo)

# current sha
req = urllib.request.Request(api, headers={"Authorization": f"Bearer {tok}",
                                           "Accept": "application/vnd.github+json"})
cur = json.load(urllib.request.urlopen(req, timeout=30))
sha = cur["sha"]

body = json.dumps({
    "message": "fix: brand name, capitalised URLs, label wording, digit example",
    "content": base64.b64encode(Path("/home/euphoria/ayar/ops/state/social-plan-30d.md").read_bytes()).decode(),
    "sha": sha,
}).encode()

req = urllib.request.Request(api, data=body, method="PUT",
                             headers={"Authorization": f"Bearer {tok}",
                                      "Accept": "application/vnd.github+json",
                                      "Content-Type": "application/json"})
res = json.load(urllib.request.urlopen(req, timeout=30))
print("committed:", res["commit"]["sha"][:10], "|", res["commit"]["message"])
print("html:", res["content"]["html_url"])
