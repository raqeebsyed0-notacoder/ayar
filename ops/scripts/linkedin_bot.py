#!/usr/bin/env python3
"""Ayar operator for the founder's PERSONAL LinkedIn account (Ravoof Hussain Raqeeb Syed).

Drives the real logged-in Chrome on the bot screen over CDP (127.0.0.1:9333) — the same
persistent profile the guard keeps alive. No API keys, no scraping services.

  python3 ops/scripts/linkedin_bot.py status
  python3 ops/scripts/linkedin_bot.py post --text-file path.txt [--image path.png] [--dry-run]
  python3 ops/scripts/linkedin_bot.py comment --url https://www.linkedin.com/feed/update/urn:li:activity:123 --text "..."
  python3 ops/scripts/linkedin_bot.py check

Every post is written to data/linkedin.json with the text, the time and whether the
composer confirmed. A send is only recorded once the dialog closes and the post appears.

Human pace: this script refuses to post more than 2 items per calendar day or twice
within 20 minutes. LinkedIn flags accounts that publish in bursts.
"""
from __future__ import annotations

import argparse, json, os, sys, time
from datetime import datetime, timedelta, timezone
from pathlib import Path

# The house copy rules live in copy_rules so every publisher applies the same
# ones; imported here, beside the module's own imports, so cmd_post can refuse
# a dash or a half-built card before the browser opens.
from copy_rules import language_pair_gap, style_violations

CDP = "http://127.0.0.1:9333"
LOG = Path(__file__).resolve().parents[2] / "data" / "linkedin.json"
MAX_PER_DAY = 2
MIN_GAP_SECONDS = 20 * 60
# Skill cap (ayar-publishing-lanes): 6 LinkedIn comments per Riyadh day. It went unenforced
# while an hourly lane posted up to 2 a run, and 2026-12-08 logged 16. Counted off the ledger
# so a restart, a re-run or a second tab cannot spend the day twice; dry runs still pass.
DAILY_COMMENT_CAP = 6
RIYADH = timezone(timedelta(hours=3))

DEEP_EDITOR_JS = """(() => {
  function deep(root, sel, out){ root.querySelectorAll('*').forEach(e=>{ if(e.matches && e.matches(sel)) out.push(e); if(e.shadowRoot) deep(e.shadowRoot, sel, out); }); return out; }
  const eds = deep(document, 'div[contenteditable="true"]', []).filter(e=>e.offsetParent!==null || e.getRootNode()!==document);
  if(!eds.length) return null;
  const ed = eds[0]; ed.focus();
  const r = ed.getBoundingClientRect();
  return JSON.stringify({x: r.x + r.width/2, y: r.y + r.height/2});
})()"""

DEEP_BUTTON_JS = """(() => {
  function deep(root, sel, out){ root.querySelectorAll('*').forEach(e=>{ if(e.matches && e.matches(sel)) out.push(e); if(e.shadowRoot) deep(e.shadowRoot, sel, out); }); return out; }
  const wanted = %s;
  const btns = deep(document, 'button', []).filter(b => (b.innerText||'').trim().toLowerCase() === wanted || (b.getAttribute('aria-label')||'').toLowerCase() === wanted);
  if(!btns.length) return null;
  const b = btns[0]; b.click();
  return 'clicked';
})()"""


def load() -> dict:
    if LOG.exists():
        try:
            return json.loads(LOG.read_text())
        except Exception:
            pass
    return {"posts": [], "comments": []}


def save(d: dict) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text(json.dumps(d, ensure_ascii=False, indent=2))


def comments_today(d: dict | None = None) -> int:
    """Count COMMENTED rows inside the current Riyadh calendar day."""
    d = d if d is not None else load()
    today = datetime.now(RIYADH).date()
    n = 0
    for c in d.get("comments", []):
        if c.get("result") != "COMMENTED" or not c.get("at"):
            continue
        try:
            if datetime.fromisoformat(c["at"]).astimezone(RIYADH).date() == today:
                n += 1
        except ValueError:
            continue
    return n


def pace_ok(d: dict) -> tuple[bool, str]:
    today = datetime.now(timezone.utc).date().isoformat()
    today_posts = [p for p in d["posts"] if p.get("at", "").startswith(today)]
    if len(today_posts) >= MAX_PER_DAY:
        return False, f"already {len(today_posts)} posts today (cap {MAX_PER_DAY})"
    if today_posts:
        last = datetime.fromisoformat(today_posts[-1]["at"].replace("Z", "+00:00"))
        gap = (datetime.now(timezone.utc) - last).total_seconds()
        if gap < MIN_GAP_SECONDS:
            return False, f"last post {int(gap/60)} min ago (min gap {MIN_GAP_SECONDS//60} min)"
    return True, "ok"


def connect():
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    browser = pw.chromium.connect_over_cdp(CDP)
    ctx = browser.contexts[0]
    # a page left over from an earlier run can be mid-close; attaching to it dies with
    # TargetClosedError halfway through a flow, so only reuse a live page
    page = next((p for p in ctx.pages if not p.is_closed() and "linkedin.com" in p.url), None)
    if page is None:
        page = ctx.new_page()
        page.goto("https://www.linkedin.com/feed/", wait_until="domcontentloaded")
    page.set_default_timeout(45000)
    return pw, browser, page


def whoami(page) -> str | None:
    try:
        return page.evaluate("""(() => {
          const a = document.querySelector('a[href*="/in/"][href*="edit"], a[href*="/in/"]');
          return a ? a.getAttribute('href') : null;
        })()""")
    except Exception:
        return None


def cmd_status() -> int:
    pw, browser, page = connect()
    page.goto("https://www.linkedin.com/feed/", wait_until="domcontentloaded")
    time.sleep(3)
    li = [c for c in browser.contexts[0].cookies("https://www.linkedin.com") if c["name"] == "li_at"]
    print(f"session: {'YES (li_at present)' if li else 'NO — sign in on the bot screen'}")
    print(f"profile: {whoami(page)}")
    print(f"title:   {page.title()[:60]}")
    d = load()
    print(f"logged:  {len(d['posts'])} posts, {len(d['comments'])} comments")
    browser.close(); pw.stop()
    return 0 if li else 2


def cmd_post(text: str, image: str | None, dry: bool) -> int:
    """Publish a post.

    LinkedIn moved the composer: the feed modal no longer opens from the "Start a post" box, and
    /feed/?shareActive=true now redirects to /sharing/compose, whose editor is
    div[role=textbox][contenteditable="true"] rather than a contenteditable inside a dialog.
    Success is only ever the text appearing in the profile's own recent activity.
    """
    d = load()
    problems = style_violations(text) + language_pair_gap([image] if image else [])
    if problems:
        print("LINKEDIN REFUSED: " + "; ".join(problems)
              + ". The house copy rules block this class, so fix the copy and repost.")
        return 4
    ok, why = pace_ok(d)
    if not ok and not dry:
        print(f"REFUSED — {why}")
        return 3

    pw, browser, page = connect()
    page.goto("https://www.linkedin.com/feed/?shareActive=true", wait_until="domcontentloaded")
    time.sleep(6)

    ed = page.locator('div[role=textbox][contenteditable="true"]').first
    if not ed.count():
        print(f"FAIL — composer editor not found (url {page.url[:60]})")
        browser.close(); pw.stop(); return 4
    ed.click()
    time.sleep(0.5)

    # LinkedIn's editor drops long single pastes; type in chunks
    for i in range(0, len(text), 300):
        page.keyboard.type(text[i:i + 300], delay=5)
        time.sleep(0.25)
    time.sleep(1.5)

    if image and os.path.exists(image):
        try:
            inputs = page.locator('input[type="file"]')
            if inputs.count():
                inputs.first.set_input_files(image)
                time.sleep(4)
                print(f"image attached: {image}")
        except Exception as e:
            print(f"image attach failed: {str(e)[:80]}")

    # Laya voice gate: advisory only, because its measured accuracy on this task is 0.50.
    # A flag the agent must look at is useful; an automatic block on a coin flip is not.
    try:
        import subprocess as _sp, sys as _s
        _q = _sp.run([_s.executable, "ops/laya.py", "choice", "--state", text[:900],
                      "--instructions", "Is this social post written in a calm, evidence-first voice, or is it hyped or vague?",
                      "--options", "on-voice|hyped|vague"], capture_output=True, text=True, timeout=30).stdout.strip()
        if _q and not _q.startswith("on-voice"):
            print(f"VOICE FLAG — {_q} (advisory; reconsider the wording before posting)")
    except Exception:
        pass

    if dry:
        print("DRY RUN — text typed into the composer, not posted:")
        print(text[:400])
        browser.close(); pw.stop()
        return 0

    btn = page.locator('button:has-text("Post")').first
    if not btn.count():
        print("FAIL — Post button not found")
        browser.close(); pw.stop(); return 5
    if btn.is_disabled():
        print("FAIL — Post button still disabled after typing (over the account limit?)")
        browser.close(); pw.stop(); return 6
    btn.click()
    time.sleep(8)

    # verify on the profile, not on the page we just left
    snippet = text.strip().splitlines()[0][:50]
    page.goto("https://www.linkedin.com/in/ravoof-hussain-raqeeb-syed-0104931b2/recent-activity/all/",
              wait_until="domcontentloaded")
    time.sleep(6)
    appeared = page.evaluate("(s) => (document.body.innerText||'').includes(s)", snippet)

    entry = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "text": text, "chars": len(text), "image": image,
             "verified_on_profile": appeared, "path": "sharing/compose"}
    if appeared:
        d.setdefault("posts", []).append(entry)
        save(d)
        print(f"POSTED — {len(text)} chars, verified on the profile")
    else:
        print("UNVERIFIED — composer accepted the text but the post is not on the profile; not recorded")
        browser.close(); pw.stop()
        return 7

    browser.close(); pw.stop()
    return 0


def cmd_search(query: str, limit: int = 10) -> int:
    """Find recent LinkedIn posts worth commenting on, newest first."""
    import urllib.parse
    pw, browser, page = connect()
    url = ("https://www.linkedin.com/search/results/content/?keywords="
           + urllib.parse.quote(query) + "&datePosted=%22past-week%22&sortBy=%22date_posted%22")
    page.goto(url, wait_until="domcontentloaded")
    time.sleep(6)
    rows = page.evaluate(r"""([n]) => {
      const seen = new Set(), out = [];
      const links = [...document.querySelectorAll('a[href*="/feed/update/"], a[href*="urn:li:activity"]')];
      for (const a of links) {
        if (out.length >= n) break;
        const href = a.href.split('?')[0];
        if (seen.has(href)) continue;
        seen.add(href);
        let box = a;
        for (let i = 0; i < 6 && box.parentElement; i++) box = box.parentElement;
        const text = (box.innerText || '').replace(/\s+/g, ' ').trim();
        if (text.length < 80) continue;
        out.push({url: href, text: text.slice(0, 260)});
      }
      return {count: links.length, items: out};
    }""", [limit])
    d = load()
    d.setdefault("searches", []).append({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                         "query": query, "results": len(rows)})
    save(d)
    print(f"matched {rows.get('count', 0)} post links")
    print(json.dumps(rows.get("items", []), ensure_ascii=False, indent=1))
    rows = rows.get("items", [])
    browser.close(); pw.stop()
    return 0




def cmd_cards(query: str, limit: int = 10) -> int:
    """Read-only: the result cards comment-search would act on, with their real indices.

    Without this, the engagement lane invented index 0..8 for every query and then hit
    "index out of range" on queries that returned four cards, and a fabricated list also made
    the lane's blind check impossible to fire. This is the same URL and the same card selector
    as cmd_comment_search, so an index printed here is the index it will comment on.
    """
    import urllib.parse
    pw, browser, page = connect()
    ctx = browser.contexts[0]
    page = ctx.new_page()
    posts = []
    for attempt in range(3):
        page.goto("https://www.linkedin.com/search/results/content/?keywords=" + urllib.parse.quote(query)
                  + "&datePosted=%22past-week%22", wait_until="domcontentloaded")
        time.sleep(6 + 2 * attempt)
        posts = page.evaluate(_CARDS_JS)
        if posts:
            break
    cards = [{"index": i, "text": (t or "")[:400]} for i, t in enumerate(posts[:limit])]
    print("CARDS_JSON " + json.dumps({"query": query, "count": len(posts), "cards": cards}, ensure_ascii=False))
    browser.close(); pw.stop()
    return 0 if posts else 2


def cmd_connect(person_url: str, note: str, dry: bool) -> int:
    """Send a connection request with a note when LinkedIn offers one, otherwise without.

    The Connect button sits far below the fold on a profile, so it must be scrolled to before
    it can be clicked — a coordinate click at the pre-scroll position hits nothing.
    """
    if len(note) > 300:
        print(f"FAIL — note is {len(note)} chars, limit is 300")
        return 3
    pw, browser, page = connect()
    page.goto(person_url, wait_until="domcontentloaded")
    time.sleep(5)
    # Scope to the profile's own action bar. A page-wide search for "Connect" also matches
    # the "People you may know" sidebar and invites a stranger. The profile has no h1 on
    # this layout, so anchor on the "Follow <name>" control and walk up to its action bar.
    CLICK_CONNECT = r"""() => {
      // Anchor on the invitation's own aria-label, which names the person: "Invite Sami Aldahlawi
      // to connect". The old Follow-walk scope missed profiles whose Follow sits in a sidebar card
      // and reported "no Connect control" on a page that plainly had one.
      const title = (document.title || "").split("|")[0].trim();
      const first = (title.split(/\s+/)[0] || "").toLowerCase();
      const vis = [...document.querySelectorAll('button, a')].filter(el => el.offsetParent !== null);
      const invite = vis.filter(el => /^invite .* to connect$/i.test((el.getAttribute('aria-label') || '').trim()));
      let target = invite.find(el => first && (el.getAttribute('aria-label') || "").toLowerCase().includes(first)) || null;
      if (!target) {
        const follow = vis.find(el => /^follow\s/i.test(el.getAttribute('aria-label') || ''));
        let bar = follow ? follow.parentElement : null;
        for (let i = 0; i < 3 && bar && bar.parentElement; i++) bar = bar.parentElement;
        const scope = bar || document.querySelector('main') || document.body;
        const isConnect = el => {
          const t = (el.innerText || '').trim().toLowerCase();
          const a = (el.getAttribute('aria-label') || '').toLowerCase();
          return t === 'connect' || /invite .* to connect/.test(a);
        };
        target = [...scope.querySelectorAll('button, a')].filter(el => el.offsetParent !== null && isConnect(el))[0] || null;
      }
      if (target) {
        target.scrollIntoView({block: 'center'});
        target.click();
        return 'clicked';
      }
      // Connect hides under the profile's "More" menu (aria-label "More") on many profiles
      const more = vis.filter(el =>
        (/^(more|more actions|more options)$/i.test((el.getAttribute('aria-label') || '').trim()) ||
         (el.innerText || '').trim() === '…'));
      if (!more.length) return 'none';
      more[more.length - 1].scrollIntoView({block: 'center'});
      more[more.length - 1].click();
      return 'more-opened';
    }"""
    clicked = page.evaluate(CLICK_CONNECT)
    if clicked == 'more-opened':
        time.sleep(2.0)
        clicked = page.evaluate(r"""() => {
          const items = [...document.querySelectorAll('[role=menuitem], .artdeco-dropdown__item, .artdeco-dropdown__content li, .artdeco-dropdown__content a')]
            .filter(el => el.offsetParent !== null && /^connect$/i.test((el.innerText || '').trim()));
          if (!items.length) return 'none';
          items[0].click();
          return 'clicked';
        }""")
    if clicked == 'none':
        print("FAIL — no Connect control in the profile card (already connected, or following only)")
        browser.close(); pw.stop(); return 4
    time.sleep(2.5)

    def visible_buttons():
        # The invitation dialog is fixed-position and its "Add a note" control sits in a
        # sibling container from "Send without a note", so container scoping drops it.
        # Collect the dialog's known action labels from the whole page instead.
        return page.evaluate(r"""() => {
          const isVis = el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
          const want = /^(add a note|send without a note|send invitation|send|back|cancel|connect)$/i;
          return [...document.querySelectorAll('button, a, [role=button]')]
            .filter(b => isVis(b) && want.test((b.innerText || '').trim()))
            .map(b => (b.innerText || '').trim());
        }""")

    def pending():
        return page.evaluate(r"""() => /pending/i.test((document.body.innerText || '').slice(0, 3000))""")

    labels = []
    for _ in range(4):
        labels = visible_buttons()
        if labels or pending():
            break
        time.sleep(2.5)

    if not labels and pending():
        d = load(); d.setdefault("connections", []).append(
            {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "person": person_url, "note": "", "with_note": False, "path": "no-dialog"})
        save(d)
        print("SENT — invitation recorded as Pending (LinkedIn sent it without opening a dialog)")
        browser.close(); pw.stop(); return 0

    def click_label(pattern: str) -> str:
        """Click the visible element whose own text matches — role queries miss these
        controls because LinkedIn renders them as links, not buttons."""
        return page.evaluate(r"""([rx]) => {
          const isVis = el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
          const re = new RegExp(rx, 'i');
          const el = [...document.querySelectorAll('button, a, [role=button]')]
            .filter(b => isVis(b) && re.test((b.innerText || '').trim()))
            .pop();
          if (!el) return 'none';
          el.scrollIntoView({block: 'center'});
          el.click();
          return 'clicked';
        }""", [pattern])

    labels = visible_buttons()
    has_note = any(l.lower() == "add a note" for l in labels)

    # Guard: the invitee named in the dialog must be the person whose profile we opened.
    # A page-wide "Connect" match once invited six strangers from the sidebar.
    def profile_name() -> str:
        return page.evaluate(r"""() => {
          const f = [...document.querySelectorAll('button, a')].find(el => el.offsetParent !== null &&
            /^follow\s/i.test(el.getAttribute('aria-label') || ''));
          return f ? (f.getAttribute('aria-label') || '').replace(/^follow\s+/i, '').trim() : '';
        }""")

    def dialog_name() -> str:
        return page.evaluate(r"""() => {
          const m = (document.body.innerText || '').match(/invitation to ([^\n]{2,80}?) by adding a note/i)
                 || (document.body.innerText || '').match(/invitation to ([^\n]{2,80})/i);
          return m ? m[1].trim() : '';
        }""")

    who, invited = profile_name(), dialog_name()
    if who and invited and who.split()[0].lower() not in invited.lower():
        print(f"FAIL — MISMATCH: profile is {who!r} but the dialog invites {invited!r}; escaped without sending")
        page.keyboard.press("Escape"); time.sleep(1)
        browser.close(); pw.stop(); return 7

    if has_note:
        if click_label("^add a note$") == 'none':
            print("FAIL — Add a note control vanished")
            browser.close(); pw.stop(); return 5
        ed = None
        for _ in range(4):
            time.sleep(1.5)
            ed = page.query_selector(
                'textarea, div[contenteditable="true"], div[contenteditable=""], [role=textbox][contenteditable]')
            if ed:
                break
        if not ed:
            # LinkedIn rations free personalised notes per month. Once they are spent,
            # "Add a note" opens a Premium upsell ("You're out of free custom notes")
            # instead of the editor. Dismiss it and fall back to a free bare invitation,
            # which still reaches the decision maker; the one question can be sent as a
            # message once they accept. Buying Premium is a spend, so it is not done here.
            body = page.evaluate("() => (document.body.innerText||'').toLowerCase()")
            walled = ("out of free custom notes" in body) or ("personalized invites with premium" in body)
            page.keyboard.press("Escape"); time.sleep(1.5)
            # The upsell displaced the invite dialog, so Escape closed the flow. Reopen the
            # invitation from the profile Connect control and take the free bare path.
            reclicked = page.evaluate(CLICK_CONNECT)
            if reclicked == 'more-opened':
                time.sleep(2.0)
                reclicked = page.evaluate(r"""() => {
                  const items = [...document.querySelectorAll('[role=menuitem], .artdeco-dropdown__item, .artdeco-dropdown__content li, .artdeco-dropdown__content a')]
                    .filter(el => el.offsetParent !== null && /^connect$/i.test((el.innerText || '').trim()));
                  if (!items.length) return 'none';
                  items[0].click();
                  return 'clicked';
                }""")
            time.sleep(2.5)
            labels2 = visible_buttons()
            if any(l.lower() == "send without a note" for l in labels2):
                if dry:
                    print("DRY RUN — free note limit reached; would send a bare invitation")
                    page.keyboard.press("Escape"); time.sleep(1)
                    browser.close(); pw.stop(); return 0
                if click_label("^send without a note$") == 'none':
                    print("FAIL — Send without a note control vanished after the note limit")
                    browser.close(); pw.stop(); return 6
                time.sleep(3)
                d = load(); d.setdefault("connections", []).append(
                    {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                     "person": person_url, "note": "", "with_note": False,
                     "path": "note-limit" if walled else "no-editor"})
                save(d)
                print("SENT — bare invitation (free note limit reached; question sent after accept)"
                      if walled else "SENT — bare invitation (editor unavailable)")
                browser.close(); pw.stop(); return 0
            print("FAIL — note field did not open" + (" (free note limit reached)" if walled else ""))
            browser.close(); pw.stop(); return 5
        ed.click(); time.sleep(0.3)
        page.keyboard.type(note, delay=12)
        if dry:
            print("DRY RUN — note typed in the invitation box, not sent:\n" + note)
            page.keyboard.press("Escape"); time.sleep(1)
            browser.close(); pw.stop(); return 0
        if click_label("^send invitation$|^send$") == 'none':
            print("FAIL — Send invitation control vanished")
            browser.close(); pw.stop(); return 6
        time.sleep(3)
        d = load(); d.setdefault("connections", []).append(
            {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "person": person_url, "note": note, "with_note": True})
        save(d)
        print("SENT — invitation with note")
        browser.close(); pw.stop(); return 0

    send_plain = [l for l in labels if l.lower() == "send without a note"]
    if send_plain:
        if dry:
            print("DRY RUN — LinkedIn offers no note field here; would send a bare invitation")
            page.keyboard.press("Escape"); time.sleep(1)
            browser.close(); pw.stop(); return 0
        if click_label("^send without a note$") == 'none':
            print("FAIL — Send without a note control vanished")
            browser.close(); pw.stop(); return 6
        time.sleep(3)
        d = load(); d.setdefault("connections", []).append(
            {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "person": person_url, "note": "", "with_note": False})
        save(d)
        print("SENT — invitation without a note (LinkedIn offered no note field)")
        browser.close(); pw.stop(); return 0

    print(f"FAIL — unexpected dialog buttons: {labels[:8]}")
    browser.close(); pw.stop(); return 6


def cmd_find_people(company: str, limit: int = 5) -> int:
    """Find named decision-makers at a company (profile links, title)."""
    import urllib.parse
    pw, browser, page = connect()
    q = urllib.parse.quote(company)
    page.goto(f"https://www.linkedin.com/search/results/people/?keywords={q}", wait_until="domcontentloaded")
    time.sleep(6)
    rows = page.evaluate(r"""([n, company]) => {
      const seen = new Set(), out = [];
      document.querySelectorAll('a[href*="/in/"]').forEach(a => {
        if (out.length >= n) return;
        const href = a.href.split('?')[0];
        if (seen.has(href) || href.includes('/in/me')) return;
        const name = (a.innerText || '').replace(/\s+/g, ' ').trim();
        if (name.length < 3) return;
        // the card is the nearest result container; walking up N parents lands on a
        // shared wrapper and every row then reports the first card's text
        const box = a.closest('li') || a.closest('.entity-result') || a.parentElement;
        if (!box) return;
        const t = (box.innerText || '').replace(/\s+/g, ' ').trim();
        if (t.length < 10) return;
        if (!t.toLowerCase().includes(company.toLowerCase())) return;
        seen.add(href);
        out.push({url: href, text: t.slice(0, 200)});
      });
      return out;
    }""", [limit, company])
    print(json.dumps(rows, ensure_ascii=False, indent=1))
    browser.close(); pw.stop()
    return 0


def cmd_dm(person_url: str, text: str, dry: bool) -> int:
    """Send a LinkedIn message to one profile. Refuses if LinkedIn gates it behind InMail."""
    pw, browser, page = connect()
    page.goto(person_url, wait_until="domcontentloaded")
    time.sleep(5)
    clicked = page.evaluate(r"""() => {
      const btns = [...document.querySelectorAll('button, a')].filter(b =>
        /^message$/i.test((b.innerText || '').trim()) || /message/i.test(b.getAttribute('aria-label') || ''));
      if (!btns.length) return 'no-button';
      btns[0].click();
      return 'clicked';
    }""")
    if clicked == 'no-button':
        print("FAIL — no Message control on this profile (needs InMail or a connection)")
        browser.close(); pw.stop(); return 4
    time.sleep(2.5)
    gated = page.evaluate(r"""() => /inmail|premium|upgrade/i.test(document.body.innerText.slice(0, 4000))""")
    editor = page.query_selector('div[contenteditable="true"]')
    if not editor or gated:
        print("FAIL — message composer unavailable (InMail/premium gate)")
        browser.close(); pw.stop(); return 5
    editor.click(); time.sleep(0.4)
    page.keyboard.type(text, delay=14)
    if dry:
        print("DRY RUN — typed into the LinkedIn message box, not sent:\n" + text)
        page.keyboard.press("Escape"); time.sleep(1)
        browser.close(); pw.stop(); return 0
    page.keyboard.press("Enter")
    time.sleep(4)
    landed = page.evaluate("(t) => document.body.innerText.includes(t)", text[:30])
    if landed:
        d = load(); d.setdefault("dms", []).append(
            {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "person": person_url, "text": text})
        save(d)
        print("SENT — message visible in the thread")
    else:
        print("UNVERIFIED — message text not found after send")
    browser.close(); pw.stop()
    return 0 if landed else 6

def _card_author(preview: str) -> str:
    """'Feed post Stuut Learn more 2d • Follow ...' -> 'Stuut'."""
    import re
    body = preview[len("Feed post "):] if preview.startswith("Feed post ") else preview
    body = body.split(" Learn more")[0].split(" •")[0].strip()
    return re.sub(r"\s+\d+[smhdw]$", "", body).strip()[:80]


_CARDS_JS = r"""() => {
  const cands = [...document.querySelectorAll('div')].filter(el => {
    const t = (el.innerText || '');
    if (!t.startsWith('Feed post') || t.length < 300) return false;
    if (!el.querySelector('button[aria-label*="Comment" i]')) return false;
    // keep the deepest container so we do not pick a wrapper of all results
    return ![...el.querySelectorAll('div')].some(c => (c.innerText || '').startsWith('Feed post')
      && c.innerText.length > 300 && c.querySelector('button[aria-label*="Comment" i]'));
  });
  return cands.map(c => (c.innerText || '').replace(/\s+/g, ' ').slice(0, 900));
}"""


def cmd_comment_search(query: str, index: int, text: str, dry: bool, match: str | None = None) -> int:
    """Comment on the Nth post of a LinkedIn search, without needing its permalink.

    LinkedIn's 2026 search results are server-driven and do not expose /feed/update/ links,
    so the comment is written inside the result card itself.

    Runs in its OWN tab: the bot-screen browser is shared with the sponsor pass, which
    navigates the existing LinkedIn tab mid-run and destroys the page context underneath us.
    """
    import urllib.parse
    used = comments_today()
    if not dry and used >= DAILY_COMMENT_CAP:
        print(f"SKIP — daily LinkedIn comment cap reached ({used}/{DAILY_COMMENT_CAP} in the "
              f"Riyadh day); nothing submitted. A dry run is still allowed.")
        return 9
    pw, browser, page = connect()
    # Reuse the signed-in context with a NEW TAB. A fresh context reseeded from cookies was
    # measured on 2026-12-04 answering the sign-in page or rendering zero cards on most loads,
    # while a tab in the existing context loaded the same search every time. The sponsor pass
    # navigates the first linkedin.com page it finds, so never hand it our tab.
    ctx = browser.contexts[0]
    page = ctx.new_page()
    try:
        posts = []
        for attempt in range(3):
            page.goto("https://www.linkedin.com/search/results/content/?keywords=" + urllib.parse.quote(query)
                      + "&datePosted=%22past-week%22", wait_until="domcontentloaded")
            time.sleep(6 + 2 * attempt)
            posts = page.evaluate(_CARDS_JS)
            if posts:
                break
            print(f"  no cards on attempt {attempt + 1}, reloading search")
        print(f"posts found: {len(posts)}")
        for i, preview in enumerate(posts[:5]):
            print(f"  [{i}] {preview[:700]}")
        if index >= len(posts):
            print("FAIL — index out of range")
            return 4
        # Result order can drift between two loads; refuse rather than comment on the wrong card.
        if match and match.lower() not in posts[index].lower():
            print(f"FAIL — card [{index}] does not contain {match!r}; result order moved, not commenting")
            return 8

        # LinkedIn's 2026 search feed ignores a synthetic .click() from page.evaluate: the
        # button reports enabled and nothing opens (measured 2026-12-09, the 11:00 run failed
        # all four editor retries while a real pointer click opened "Add a comment…").
        geo = page.evaluate("""(idx) => {
          const cands = [...document.querySelectorAll('div')].filter(el => {
            const t = (el.innerText || '');
            if (!t.startsWith('Feed post') || t.length < 300) return false;
            if (!el.querySelector('button[aria-label*="Comment" i]')) return false;
            return ![...el.querySelectorAll('div')].some(c => (c.innerText || '').startsWith('Feed post')
              && c.innerText.length > 300 && c.querySelector('button[aria-label*="Comment" i]'));
          });
          const el = cands[idx];
          if (!el) return null;
          const b = el.querySelector('button[aria-label*="Comment" i]');
          b.scrollIntoView({block: 'center'});
          const r = b.getBoundingClientRect();
          return {x: r.x + r.width / 2, y: r.y + r.height / 2};
        }""", index)
        if not geo:
            print("FAIL — could not find the comment button")
            return 5
        time.sleep(1.2)
        page.mouse.click(geo["x"], geo["y"])
        time.sleep(3)
        # Focus the editor with a real click too; the selector is the one LinkedIn renders
        # ("Text editor for creating comment") and the last visible contenteditable is it.
        focused = False
        for _ in range(4):
            box = page.evaluate("""() => {
              const eds = [...document.querySelectorAll('[contenteditable="true"]')]
                .filter(e => e.getClientRects().length > 0);
              if (!eds.length) return null;
              const e = eds[eds.length - 1];
              e.scrollIntoView({block: 'center'});
              const r = e.getBoundingClientRect();
              return {x: r.x + r.width / 2, y: r.y + r.height / 2};
            }""")
            if box:
                time.sleep(0.3)
                page.mouse.click(box["x"], box["y"])
                focused = True
                break
            time.sleep(1.5)
        if not focused:
            print("FAIL — no comment editor")
            return 6
        time.sleep(0.4)
        page.keyboard.type(text, delay=12)
        if dry:
            print("DRY RUN — typed into the comment box, not submitted:\n" + text)
            page.keyboard.press("Escape"); time.sleep(1)
            return 0
        # "Return" is not a Playwright key name, and LinkedIn's comment box does not post on
        # Ctrl+Enter in the feed SDUI: click the composer's own Comment submit button.
        submitted = page.evaluate("""() => {
          const vis = (e) => e.getClientRects().length > 0;
          const eds = [...document.querySelectorAll('[contenteditable="true"]')];
          const ed = eds[eds.length - 1];
          if (!ed) return 'no-editor';
          let card = ed;
          for (let i = 0; i < 12 && card.parentElement; i++) card = card.parentElement;
          const btns = [...card.querySelectorAll('button')].filter(b => vis(b) && !b.disabled);
          const submit = btns.filter(b => /^comment$/i.test((b.innerText || '').trim())
                                      || /^comment$/i.test((b.getAttribute('aria-label') || '').trim()));
          if (!submit.length) return 'no-submit:' + btns.map(b => (b.innerText || b.getAttribute('aria-label') || '').trim().slice(0, 18)).join('|');
          submit[submit.length - 1].click();
          return 'clicked';
        }""")
        print(f"submit: {submitted}")
        time.sleep(6)
        # A composer that still holds the text is a failed submit: body.innerText would contain it
        # either way, so check the composer is empty before believing the comment posted.
        stuck = page.evaluate("""(t) => {
          const eds = [...document.querySelectorAll('[contenteditable="true"]')].filter(e => e.getClientRects().length > 0);
          return eds.some(e => (e.innerText || '').includes(t));
        }""", text[:40])
        landed = (not stuck) and bool(page.evaluate("(t) => document.body.innerText.includes(t)", text[:40]))
        author = _card_author(posts[index])
        if stuck:
            print("UNVERIFIED — text still sitting in the comment box (submit did not take)")
        elif landed:
            print("COMMENTED — visible in the result card")
        else:
            # The result card renders comments collapsed, so an absent string is not proof of a
            # failed submit (2026-12-04: this branch reported UNVERIFIED for a comment that had
            # landed). Read the founder's own comments activity before declaring anything.
            page.goto("https://www.linkedin.com/in/ravoof-hussain-raqeeb-syed-0104931b2/recent-activity/comments/",
                      wait_until="domcontentloaded")
            time.sleep(7)
            landed = bool(page.evaluate("(t) => (document.body.innerText || '').includes(t)", text.strip()[:40]))
            print("COMMENTED — confirmed in the profile's comments activity" if landed
                  else "UNVERIFIED — not in the card and not in the comments activity; do not retry blind")
        entry = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                 "query": query, "index": index, "author": author, "text": text, "via": "search",
                 "post_head": posts[index][:120],
                 "result": "COMMENTED" if landed else "UNVERIFIED"}
        d = load()
        if landed:
            d.setdefault("comments", []).append(entry)
        else:
            d.setdefault("comment_attempts", []).append(entry)
        save(d)
        return 0 if landed else 7
    finally:
        try:
            page.close()
        except Exception:
            pass
        browser.close(); pw.stop()


def cmd_comment(url: str, text: str) -> int:
    pw, browser, page = connect()
    page.goto(url, wait_until="domcontentloaded")
    time.sleep(4)
    try:
        page.evaluate("""() => { window.scrollTo(0, 600); }""")
        time.sleep(1)
        btn = page.locator('button[aria-label*="Comment"]').first
        btn.click(timeout=8000); time.sleep(1.5)
        pos = page.evaluate(DEEP_EDITOR_JS)
        if not pos:
            print("FAIL — comment editor not found"); browser.close(); pw.stop(); return 4
        p = json.loads(pos); page.mouse.click(p["x"], p["y"]); time.sleep(0.3)
        page.keyboard.type(text, delay=10)
        page.keyboard.press("Control+Return")
        time.sleep(4)
        ok = page.evaluate("(t) => document.body.innerText.includes(t)", text[:40])
        if ok:
            d = load(); d["comments"].append({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                              "url": url, "text": text}); save(d)
            print("COMMENTED — visible on page")
        else:
            print("UNVERIFIED — comment text not found on page")
        browser.close(); pw.stop()
        return 0 if ok else 6
    except Exception as e:
        print("FAIL", str(e)[:120]); browser.close(); pw.stop(); return 7


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["status", "post", "comment", "check", "search", "cards", "comment-search", "find-people", "dm", "connect"])
    ap.add_argument("--text"); ap.add_argument("--text-file")
    ap.add_argument("--image"); ap.add_argument("--url")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--query")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--index", type=int, default=0)
    ap.add_argument("--company")
    ap.add_argument("--person")
    ap.add_argument("--note"); ap.add_argument("--match")
    a = ap.parse_args()
    if a.cmd == "status":
        return cmd_status()
    if a.cmd == "check":
        d = load()
        for p in d["posts"][-5:]:
            print(p["at"], "|", p["text"][:70].replace("\n", " "), "| feed:", p.get("appeared_in_feed"))
        return 0
    text = a.text or (Path(a.text_file).read_text(encoding="utf-8") if a.text_file else "")
    if a.cmd == "post":
        if not text.strip():
            sys.exit("post needs --text or --text-file")
        return cmd_post(text.strip(), a.image, a.dry_run)
    if a.cmd == "connect":
        if not (a.person and a.note):
            sys.exit("connect needs --person and --note")
        return cmd_connect(a.person, a.note, a.dry_run)
    if a.cmd == "find-people":
        if not a.company:
            sys.exit("find-people needs --company")
        return cmd_find_people(a.company, a.limit)
    if a.cmd == "dm":
        if not (a.person and text.strip()):
            sys.exit("dm needs --person and --text")
        return cmd_dm(a.person, text.strip(), a.dry_run)
    if a.cmd == "comment-search":
        if not (a.query and text.strip()):
            sys.exit("comment-search needs --query and --text")
        return cmd_comment_search(a.query, a.index, text.strip(), a.dry_run, a.match)
    if a.cmd == "search":
        if not a.query:
            sys.exit("search needs --query")
        return cmd_search(a.query, a.limit)
    if a.cmd == "cards":
        if not a.query:
            sys.exit("cards needs --query")
        return cmd_cards(a.query, a.limit)
    if a.cmd == "comment":
        if not (a.url and text.strip()):
            sys.exit("comment needs --url and --text")
        return cmd_comment(a.url, text.strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
