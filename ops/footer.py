"""Marqab email footer — one identity, both mailboxes.

Used by ops/mail.py for every outgoing message, whether it leaves through AgentMail or
through the founder's Proton address. Plain text and HTML share the same words; the HTML
only adds the palette and rules.
"""

SITE = "https://marqab-orpin.vercel.app"
BANNER = f"{SITE}/static/email/marqab-footer@2x.png"
BANNER_ALT = ("مرقب Marqab — an independent test bench for AI on the Arabic people actually speak. "
              "raqeeb@euphoriaexperiences.com · marqab-orpin.vercel.app")
FROM_NAME = "Raqeeb Syed"
FROM_ROLE = "Founder, Marqab — مرقب"
FROM_EMAIL = "raqeeb@euphoriaexperiences.com"

TEXT = f"""
--
{FROM_NAME}
{FROM_ROLE}
{SITE}
{FROM_EMAIL}

Marqab is an independent test bench for AI on real Saudi and Gulf Arabic — Najdi, Hijazi,
Khaliji, Arabizi and code-switching. No score without a source. No rank for sale.

Marqab is part of Euphoria Experiences: same team, a different product. If you know us from
euphoriaexperiences.com, or from a different address, it is the same umbrella — one small team.

We are building Marqab from scratch, in the open, without funding. If something here is wrong,
tell us and we will publish the correction. If it is useful, a share or an introduction helps
more than a compliment.
"""

HTML = f"""<div style="font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;
  font-size:14px;line-height:1.6;color:#14201d;max-width:560px">
  <hr style="border:0;border-top:1px solid #dfdcd1;margin:24px 0 16px">
  <p style="margin:0 0 2px"><strong>{FROM_NAME}</strong></p>
  <p style="margin:0 0 10px;color:#68736d">{FROM_ROLE}</p>
  <p style="margin:0 0 2px"><a href="{SITE}" style="color:#14624f;text-decoration:none">{SITE.replace('https://','')}</a></p>
  <p style="margin:0 0 14px"><a href="mailto:{FROM_EMAIL}" style="color:#14624f;text-decoration:none">{FROM_EMAIL}</a></p>
  <p style="margin:0 0 10px;color:#394742">Marqab is an independent test bench for AI on real Saudi and Gulf Arabic —
    Najdi, Hijazi, Khaliji, Arabizi and code-switching. <strong>No score without a source.
    No rank for sale.</strong></p>
  <p style="margin:0 0 10px;color:#394742">Marqab is part of <strong>Euphoria Experiences</strong>: same team,
    a different product. If you know us from euphoriaexperiences.com, or from a different address, it is the
    same umbrella — one small team.</p>
  <p style="margin:0;color:#68736d;font-size:13px">We are building Marqab from scratch, in the open, without
    funding. If something here is wrong, tell us and we will publish the correction. If it is useful,
    a share or an introduction helps more than a compliment.</p>
  <p style="margin:14px 0 0;font-size:11px;color:#b7b5a8;letter-spacing:.08em">MARQAB · مرقب</p>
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


def append(body: str) -> str:
    """Text body + footer. Idempotent: a body that already carries the footer is left alone."""
    if "Marqab is an independent test bench" in body and FROM_EMAIL in body:
        return body
    return body.rstrip() + "\n" + TEXT


def html_body(body: str) -> str:
    """HTML version: paragraphs preserved, footer appended."""
    paras = "".join(
        f'<p style="margin:0 0 12px;color:#14201d">{p.strip()}</p>'
        for p in body.strip().split("\n\n") if p.strip()
    )
    return (f'<div style="font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;'
            f'font-size:14px;line-height:1.6;color:#14201d;max-width:560px">{paras}</div>{HTML}')
