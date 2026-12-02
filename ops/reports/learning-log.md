# Marqab learning log

One entry per pass: date, operator, source URL, the tactic, what changed, the metric.

---

## 2026-12-03 — Peter Yang (@petergyang)

Source: https://agihunt.info/en/p/1a22ec21ef5800ae474dff9706e — X post dated 2026-12-01:
"agents will soon consume more content than people... making your content good for agents is
fundamentally different from making it good for humans. As a writer, you have to think about
both types of customers."

What he actually does: every asset is doubled — a tutorial for the human and a numbered
takeaways block an assistant can lift whole. The takeaways block is what gets quoted and
screenshotted upstream, while the video carries the sponsor read. Revenue evidence in his own
posts: named sponsor slots (Riverside, Granola on the Snowflake episode) and his own paid
products (Principles of Product Management, Odyssey). The asset is the same one; the
machine-readable layer is what makes it citable.

**Tactic taken:** make Marqab's measurements machine-readable, not just readable. Every tool
page's JSON-LD now carries what Marqab actually measured: each published score as a
`PropertyValue` (MSA, Gulf dialect, Saudi context) with its unit, `dateModified` set to the
date the tool was checked, `citation` listing the evidence source URLs, and the vendor's own
price wording as text. Removed the `offers {"price": "0", "priceCurrency": "SAR"}` node that
told every crawler ChatGPT and Claude were free in Saudi riyals.

Files: `site/build.py` — new `marqab_measurement_schema()` helper, wired into the English and
Arabic tool page builders. Rebuilt and gated:
`python3 site/build.py` → 106 routes, 18 tools; `python3 ops/verify.py` → pages=107,
links_checked=2451, errors=0.

**Metric:** coverage first — tool pages whose structured data carries score + date + source.
Measured today: 8 of 8 scored tool pages (4 tools × EN/AR); the 13 unscored tools emit date and
citations only, and stay without a score by design. Then weekly: AI-assistant referral sessions
in Vercel Web Analytics (ChatGPT, Perplexity, Gemini, Copilot referrers) and `llms.txt` fetches.

**Skipped, and why:**
- Alex Finn's sponsor-in-a-payment-link play (first sponsor $500 via a Stripe link on the site,
  Oct 2026): the cleanest revenue tactic of the three, but it is a payment gateway change and
  therefore a Founder decision, not mine.
- Greg Isenberg's open-source-alternative thesis and "remove the subscription" ideas (1–2 Dec):
  a new product line, not a this-week, zero-spend move.
- Alex Finn's "Grok Bot autonomous microbusiness" loop: needs a paid agent subscription.

Operators read this pass: Alex Finn (@AlexFinnX), Greg Isenberg (@gregisenberg), Peter Yang
(@petergyang).
