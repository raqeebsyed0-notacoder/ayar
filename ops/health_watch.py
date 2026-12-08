#!/usr/bin/env python3
"""Ayar live health watch (plan v7 L0).

Stdlib urllib only, 10s timeout. Checks key URLs on the live site and
prints PASS/FAIL per URL with status (or error). Exit 0 if all 200, else 1.
"""
import sys
import urllib.error
import urllib.request

BASE = "https://ayar-orpin.vercel.app"
PATHS = ["/", "/ar/", "/tools/", "/llms.txt", "/sitemap.xml", "/api/tools.json"]
TIMEOUT = 10


def main():
    all_ok = True
    for path in PATHS:
        url = BASE + path
        req = urllib.request.Request(url, headers={"User-Agent": "ayar-health-watch/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                status = resp.status
            if status == 200:
                print(f"PASS {url} {status}")
            else:
                all_ok = False
                print(f"FAIL {url} {status}")
        except urllib.error.HTTPError as e:
            all_ok = False
            print(f"FAIL {url} HTTP {e.code} {e.reason}")
        except Exception as e:
            all_ok = False
            print(f"FAIL {url} error: {type(e).__name__}: {e}")
    print(f"{'PASS' if all_ok else 'FAIL'} health watch {'all 200' if all_ok else 'one or more checks failed'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
