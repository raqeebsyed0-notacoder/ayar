"""Gate regression tests: refuse real defects, never refuse good copy.

Each case is (name, text, media, expectation). rc 4 = style refusal, rc 5 =
language refusal, anything else = the gate let it through to the next check.
The false-positive cases come from the independent review findings 3-6, 14.
"""
import contextlib
import io
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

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

# --------------------------------------------------------------------------
# The two call sites wired after the first round: LinkedIn bot and Reddit.
# --------------------------------------------------------------------------

    ("spaced dash x_bot post", "Thanks — that is the useful part.", CARD_EN, 4),
    ("spaced dash x_bot reply", "Thanks — that is the useful part.", CARD_EN, 4),
    ("spaced dash reddit comment", "Thanks — that is the useful part.", CARD_EN, 4),
    ("spaced dash reddit post", "Thanks — that is the useful part.", CARD_EN, 4),
    ("spaced dash x_queue", "Thanks — that is the useful part.", CARD_EN, 4),
    ("spaced dash linkedin_outreach", "Thanks — that is the useful part.", CARD_EN, 4),
class _Stop(Exception):
    """Raised by the connect() stub: the copy got past the gate."""


def linkedin_gate(text):
    """Run cmd_post only as far as the copy gate. Opens no browser.

    A refused copy returns 4 before anything else runs. A copy that passes goes
    on to the pace check and then connect(), which this replaces with a stub, so
    'gate passed' is observable without a browser and without a post.
    """
    sys.path.insert(0, f"{AYAR}/ops/scripts")
    import linkedin_bot as lb

    orig = lb.connect
    lb.connect = lambda *a, **k: (_ for _ in ()).throw(_Stop())
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            try:
                rc = lb.cmd_post(text, None, False)
            except _Stop:
                rc = "gate-passed"
    finally:
        lb.connect = orig
    return rc, buf.getvalue()


def reddit_sandbox(dash=False):
    """A throwaway tree holding only what ayar_reddit.py touches.

    data/ is 5.7G in the repo, so the sandbox copies the drafter, the rule
    module and the 60K ledger, never the asset tree.
    """
    tmp = tempfile.mkdtemp(prefix="ayar-reddit-")
    scripts = Path(tmp) / "ops" / "scripts"
    scripts.mkdir(parents=True)
    for f in ("ayar_reddit.py", "copy_rules.py"):
        shutil.copy2(Path(AYAR) / "ops" / "scripts" / f, scripts / f)
    (Path(tmp) / "data").mkdir()
    ledger = Path(AYAR) / "data" / "reddit.json"
    if ledger.exists():
        shutil.copy2(ledger, Path(tmp) / "data" / "reddit.json")
    src = scripts / "ayar_reddit.py"
    if dash:
        s = src.read_text(encoding="utf-8")
        for topic in ("tools", "prompts", "benchmark", "context", "newsletter", "llm_review"):
            s = s.replace(f'/{topic}/"}}', f'/{topic}/ and more - here"}}')
        src.write_text(s, encoding="utf-8")
    before = (Path(tmp) / "data" / "reddit.json").read_bytes() if ledger.exists() else b""
    p = subprocess.run([sys.executable, "ops/scripts/ayar_reddit.py", "post"],
                       cwd=tmp, capture_output=True, text=True)
    after = (Path(tmp) / "data" / "reddit.json").read_bytes() if ledger.exists() else b""
    shutil.rmtree(tmp, ignore_errors=True)
    return p, before == after


extra = []

linkedin_rc, linkedin_out = linkedin_gate("Thanks — that is the useful part.")
first = linkedin_out.strip().splitlines()[0][:80] if linkedin_out.strip() else "(silence)"
extra.append(("linkedin refused: spaced dash",
              linkedin_rc == 4 and "LINKEDIN REFUSED" in linkedin_out,
              f"rc={linkedin_rc} {first}"))

linkedin_rc, linkedin_out = linkedin_gate("The lab run cut manual checks by 40 percent across 12 stores.")
extra.append(("linkedin passes clean copy", linkedin_rc != 4,
              f"rc={linkedin_rc} (4 would mean the gate refused good copy)"))

reddit_runs, ledger_clean = reddit_sandbox(dash=True)
first = (reddit_runs.stdout.strip().splitlines() or ["(silence)"])[0][:70]
extra.append(("reddit refused: spaced hyphen",
              reddit_runs.returncode == 4 and "REDDIT REFUSED" in reddit_runs.stdout and ledger_clean,
              f"rc={reddit_runs.returncode} ledger_untouched={ledger_clean} {first}"))

reddit_runs, ledger_clean = reddit_sandbox(dash=False)
first = (reddit_runs.stdout.strip().splitlines() or ["(silence)"])[0][:70]
extra.append(("reddit passes clean draft",
              reddit_runs.returncode == 0 and "TITLE:" in reddit_runs.stdout
              and "COMMENT:" in reddit_runs.stdout,
              f"rc={reddit_runs.returncode} {first}"))

for name, ok, detail in extra:
    fails += 0 if ok else 1
    print(f"{'PASS' if ok else 'FAIL':4} {'':11} {'':4} {name:34} | {detail}")

print(f"\n{fails} failing case(s) of {len(cases) + len(extra)}")
sys.exit(1 if fails else 0)