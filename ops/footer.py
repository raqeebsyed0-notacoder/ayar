"""Marqab email footer — one identity, both mailboxes.

Used by ops/mail.py for every outgoing message. Plain text and HTML share the same words.
Two standing rules (Founder rulings, 2026-12-03):

  * Arabic is ALWAYS right-to-left — in mail, posts, articles, everywhere. The HTML builder
    detects Arabic in a paragraph and gives it dir="rtl" lang="ar" with right alignment, so a
    mixed bilingual mail never renders Arabic as a left-aligned wall.
  * Brand names are never translated: Euphoria Experiences stays Latin and appears in Arabic
    as يوفوريا إكسبيرينسز. A translated brand name is a different brand.
  * Below the signature and above the footer there is at most ONE sentence, and the identity
    line is fifteen words or fewer. A signature is a signature, not a manifesto.
"""

SITE = "https://marqab-orpin.vercel.app"
BANNER = f"{SITE}/static/email/marqab-footer@2x.png"
BANNER_ALT = ("مرقب Marqab — an independent test bench for AI on the Arabic people actually speak. "
              "raqeeb@euphoriaexperiences.com · marqab-orpin.vercel.app")
FROM_NAME = "Raqeeb Syed"
FROM_ROLE = "Founder, Marqab — مرقب"
FROM_EMAIL = "raqeeb@euphoriaexperiences.com"

# One sentence, fifteen words. The old three-paragraph block is gone.
IDENTITY = ("Marqab: independent Arabic dialect test bench. No score without a source. "
            "Part of Euphoria Experiences.")
IDENTITY_AR = ("مرقب — منصة اختبار مستقلة للعربية. لا درجة بلا مصدر. "
               "جزء من يوفوريا إكسبيرينسز.")

TEXT = f"""
--
{FROM_NAME}
{FROM_ROLE}
{SITE}
{FROM_EMAIL}

{IDENTITY}
"""

HTML = f"""<div style="font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;
  font-size:14px;line-height:1.6;color:#14201d;max-width:560px">
  <hr style="border:0;border-top:1px solid #dfdcd1;margin:24px 0 16px">
  <p style="margin:0 0 2px"><strong>{FROM_NAME}</strong></p>
  <p style="margin:0 0 10px;color:#68736d">{FROM_ROLE}</p>
  <p style="margin:0 0 2px"><a href="{SITE}" style="color:#14624f;text-decoration:none">{SITE.replace('https://','')}</a></p>
  <p style="margin:0 0 14px"><a href="mailto:{FROM_EMAIL}" style="color:#14624f;text-decoration:none">{FROM_EMAIL}</a></p>
  <p dir="rtl" lang="ar" style="margin:0 0 6px;color:#394742;text-align:right">{IDENTITY_AR}</p>
  <p style="margin:0 0 10px;color:#394742">{IDENTITY}</p>
  <p style="margin:14px 0 0;font-size:11px;color:#b7b5a8;letter-spacing:.08em">MARQAB ·
    <span dir="rtl" lang="ar">مرقب</span></p>
</div>
<table role="presentation" cellpadding="0" cellspacing="0" border="0" width="560"
       style="width:100%;max-width:560px;border-collapse:collapse;margin:18px 0 0 0">
  <tr><td style="padding:0">
    <a href="{SITE}" style="text-decoration:none;border:0">
      <img src="{BANNER}" width="560" height="207" alt="{BANNER_ALT}"
           style="display:block;width:100%;max-width:560px;height:auto;border:0;outline:none">
    </a>
  </td></tr>
</table>"""

ARABIC = set("ابتثجحخدذرزسشصضطظعغفقكلمنهويىةءآأإؤئ٠١٢٣٤٥٦٧٨٩")


def is_arabic(text: str) -> bool:
    """True when the paragraph is mainly Arabic — used to set direction, never to translate."""
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return False
    arabic = sum(1 for c in letters if c in ARABIC)
    return arabic / len(letters) >= 0.4


def para_html(p: str) -> str:
    if is_arabic(p):
        return (f'<p dir="rtl" lang="ar" style="margin:0 0 12px;color:#14201d;text-align:right">'
                f'{p.strip()}</p>')
    return f'<p style="margin:0 0 12px;color:#14201d">{p.strip()}</p>'


def append(body: str) -> str:
    """Text body + footer. Idempotent: a body that already carries the footer is left alone."""
    if IDENTITY in body and FROM_EMAIL in body:
        return body
    return body.rstrip() + "\n" + TEXT


def html_body(body: str) -> str:
    """HTML version: paragraphs preserved, Arabic paragraphs right-to-left, footer appended."""
    paras = "".join(para_html(p) for p in body.strip().split("\n\n") if p.strip())
    return (f'<div style="font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;'
            f'font-size:14px;line-height:1.6;color:#14201d;max-width:560px">{paras}</div>{HTML}')
