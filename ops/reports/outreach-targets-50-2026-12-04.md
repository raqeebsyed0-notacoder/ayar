# Outreach targets, Founder 50-list, 4 Dec 2026

Recorded from the Founder's list. 50 names, of which 15 were already in `ops/reports/sponsors.csv`,
33 were added tonight, one is a duplicate brand, and two have unconfirmed domains.

## What is already in the sheet (not re-added)

Mawj, Nateq, Wittify, Arabic.AI, Sawt, Dello AI, Hams.ai, Arabot, Lucidya, Unifonic, CNTXT, Salla,
Tabby, Tamara, Qeen.ai.

## Added tonight, by tier

Tier A, Arabic AI and voice agents (8):

- Grow50X.ai, Dayl, Voysera, Labiba, Loopz AI, ReachMore, DRING, Elbi.

Tier B, e-commerce platforms and enablers (5):

- Zid, YouCan, Matajer, ExpandCart, EasyOrders.

Tier C, fintech and payments (12):

- Lean Technologies, HyperPay, PayTabs, Telr, Ziina, Sav, Lendo, Raqamyah, Hakbah, Tarabut, Alaan, CredibleX.

Tier D, vertical and supporting (8):

- Foodics, Huspy, Stake, XEBO.ai, 009, Nanovate, Skipr Technologies, Gulf Infotech.

## Held back on purpose

- Munsit is CNTXT's speech product, and CNTXT already has a row. One company, one outreach.
- Elbi and Matajer have no domain that renders: elbi.sa is empty, elbi.ai is a generic page, and
  both matajer.sa and matajer.com fail. Research before a credit is spent.
- Voysera's site is voysera.si while the Founder places it in Bahrain. The page says Gulf AI
  engineering for banks and telecom, so the company is right; confirm the entity on the page.
- Local CX agencies and MSPs in Riyadh, Dubai, Doha and Manama are not a company list. They get
  found by the MSP pass, not by name.

## Live domain checks, 4 Dec 2026

Every added domain returned a page whose title matches the Founder's description. Exceptions:
elbi.ai (generic title), matajer (no render), voysera.si (right page, unusual TLD), and
gulfinfotech.com (a Zoho, Microsoft and Google partner MSP, base country unconfirmed).

## Where the engine reads this

`data/sponsor-domains.json` carries the tiered domain lists. The 07:00 sponsor pass searches tier A,
then B, then C, then D, and spends its 15 daily enrichments in the same order.
