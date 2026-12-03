# Naming decision — 2026-12-03

Founder chose **Ayar / عيار**. This file is the record of what was checked before and after the call.

## Decision

- **Name:** Ayar (English wordmark), عيار (Arabic wordmark).
- **Meaning:** caliber, karat — the purity mark. The bench is the mark a model has to pass.
- **Selected over:** Basma (highest memory score, no domain available at any level), Qabban
  (free domains, but q/k spelling breaks recall), Kashf (one syllable, perfect fit, all domains
  taken), Isnad (best story, all clean domains taken), Kilter (English, meaningless in Arabic,
  collides with a climbing product and an agri-robot), Marqab (Arabic term owned in search by an
  unrelated Saudi security platform).

## Why it scores on the literature

Scorecard used (sources: Lowrey & Shrum 2003, Journal of Advertising; Gontijo & Zhang on real-word
names; Luna 2013 on spelling and dual coding; Isaacson/Macworld on the Apple precedent):

| Test | Ayar |
|---|---|
| One or two syllables | two |
| Initial plosive (recall driver) | ع — pharyngeal, acceptable for a native ear |
| One Latin spelling | ayar (no q/k or h/kh split) |
| Fits the promise | the purity mark / caliber — yes |
| Second meaning | gold karat in daily speech — high recall hook |

## Measurements, 2026-12-03

**Registry (RDAP + SaudiNIC whois):**

- Free: `ayar.com.sa`, `ayar.net.sa`, `ayar.org.sa`, `ayar.pub.sa`, `ayar.io`, `ayar.co`,
  `ayar.tools`, `ayar.tech`, `ayar.ae`, `ayarbench.com`
- Taken: `ayar.sa`, `ayar.com`, `ayar.ai`, `ayar.net`, `ayar.org`, `ayar.app`, `ayar.dev`,
  `ayar.news`, `ayar.info`, `getayar.com`, `ayarlabs.com`

**Search collision:**

- English bare "ayar" is held by `ayar.chat` (live video chat) and `ayarlabs.com` (co-packaged
  optics for AI). Not the same market, but the bare English term is not ours.
- Arabic bare عيار returns daily gold-price results. The qualified phrase "عيار ذكاء اصطناعي"
  returned no owner — only generic results — so the qualified Arabic phrase is available to claim.

**Consequence for copy:** never use the bare word alone in either language.
Arabic: عيار for Arabic AI testing. English: Ayar, the Arabic AI bench.

## Address

Recommendation: **ayar.com.sa** — Saudi commercial second level, exact brand, free today. It reads
as the company, not a placeholder. Fallback: `ayar.io`.

## Open items — do not claim these as done

- **Trademark (SAIP):** not checked. No spend on brand assets before a record exists.
- **Purchase:** SaudiNIC registration needs the Founder's account and payment.

## Rename surface

428 mentions of `Marqab|مرقب` across 109 files, including `site/build.py` (80), `content/pages.py`
(21), `data/tools.json` (6), the footers, the mail templates, `ops/reports/sponsors.csv` and the
SOW documents.

## Sequencing

1. Founder buys `ayar.com.sa`.
2. One-pass rename with `SITE_URL=ayar.com.sa`, then rebuild, verify and audit.
3. 301 from the Vercel host; Search Console change of address.
4. One line to the six vendors already emailed as Marqab: same bench, new name, nothing else changed.
