"""Gate regression tests: refuse real defects, never refuse good copy.

Each case is (name, text, media, expectation). rc 4 = style refusal, rc 5 =
language refusal, anything else = the gate let it through to the next check.
The false-positive cases come from the independent review findings 3-6, 14.
"""
import subprocess
import sys

AYAR = "/home/euphoria/ayar"
SCRIPT = f"{AYAR}/ops/scripts/postiz_publish.py"
CARD_EN = "ops/brand/social/out/01-paper-cal-day09-en.png"

cases = [
    # true defects: must be refused
    ("spaced dash as punctuation", "Thanks — that is the useful part.", CARD_EN, 4),
    ("spaced hyphen", "The result was high - and stable.", CARD_EN, 4),
    ("placeholder TODO", "Draft: TODO add the source.", CARD_EN, 4),
    # false positives the review named: must pass the style gate
    ("english word None", "None of them appear in any vendor deck.", CARD_EN, None),
    ("range en dash", "Accuracy sat between 48%–93% on the same test.", CARD_EN, None),
    ("markdown bullets", "Three things we refuse:\n- Sell a rank.\n- Publish without a source.", CARD_EN, None),
    ("quoted arabic comma", "«الخليجي» مش لهجة واحدة، نجدي وحجازي يختلفون.", CARD_EN, None),
    # language pair: real pairs must pass
    ("explicit en card", "", CARD_EN, None),
    ("unsuffixed arabic card", "", "ops/brand/social/out/ayar-day-10.png", None),
    ("suffixed en of a pair", "", "ops/brand/social/out/ayar-day-10-en.png", None),
    ("asset with no language sibling", "", "ops/brand/social/out/day-05.png", None),
]

fails = 0
for name, text, media, want in cases:
    cmd = [sys.executable, SCRIPT, "--text", text or "Clean copy, no dash."]
    if media:
        cmd += ["--media", media]
    p = subprocess.run(cmd, cwd=AYAR, capture_output=True, text=True)
    first = (p.stdout.strip().splitlines() or ["(silence)"])[0][:88]
    if want is None:
        ok = p.returncode not in (4, 5)
    else:
        ok = p.returncode == want
    fails += 0 if ok else 1
    print(f"{'PASS' if ok else 'FAIL':4} rc={p.returncode:2} want={str(want):4} {name:34} | {first}")

print(f"\n{fails} failing case(s) of {len(cases)}")
sys.exit(1 if fails else 0)
