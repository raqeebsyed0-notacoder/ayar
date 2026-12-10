## Ayar Weekly Report — 2026-12-10

### Inventory
- Tools indexed: **45** (28 sourced, 3 lab-tested, 14 queued)
- Tools with a dialect score: **3**
- Prompts in library: **17**
- Pages generated: **199**
- Link/vendor health: 44/44 reachable, 0 failing

### The Gap (what the business exists to report)
| Tool | MSA / General | Dialect | Gap |
|---|---|---|---|
| Falcon-H1 Arabic | 75.4% | 51% | 24 |
| ChatGPT (GPT-5.6) | — | 52.6% | — |
| Claude (Opus 5) | — | 42.7% | — |

### Promoted from Queued → Sourced
- **HUMAIN Chat** — evidence added: UI-level evaluation of ALLaM 34B (arXiv:2508.17378), category mean 4.21/5 (95% CI: [4.09, 4.34]); Najdi/Hijazi/Egyptian ~3.8/5, Moroccan 3.3/5, Levantine 2.73/5. Source: https://arxiv.org/abs/2508.17378

### Published
- Site rebuild: `python3 site/build.py` — 199 routes, 45 tools, 19 prompts → `dist/`
- `ops/verify.py` — PASS (0 errors)
- `ops/audit_consistency.py` — PASS (0 failures)
- The Watch ISSUE updated in `content/pages.py`, anchored on `١ ديسمبر ٢٠٢٦` with concrete action: check AraDiCE dialect score before integrating any Arabic LLM into a Saudi workflow
- Newsletter index card added via `build_newsletter_index`

### Sponsor Pipeline
- Companies: **57** · With verified address: **22** · Confirmed sends: **6**
- By country: SA 35, UAE 8, AE 4, QA 3, SA/US 2, JO/SA 1, SA/CN 1, SA/EE 1
- Sent (2026-12-01): HUMAIN, Arabic.AI, Fanar, TheDar.AI, Deep.SA, Newera.ai
- Next up (address not yet verified): Mozn (SA), Lucidya (SA), SILMA AI (SA), Lableb AI (SA), Arabic.AI (JO/SA), Inception (G42) (AE), QCRI Fanar (QA), TII Falcon (AE), Nuxera AI (SA), FusionAI (SA), RIME (SA), MASNOOD (SA), NorthBay Solutions (SA/US), Microsoft Arabia (SA/US), Tencent Cloud MENA (SA/CN), Accenture KSA (SA), solutions by stc (SA), Unifonic (SA), G42 (UAE), AI71 (UAE)
- Sponsor outreach: 5 emails drafted and appended to `ops/reports/sponsors.md` (Carl Robertson, Abdullah Asiri, Karim Ouda, Nour Al Hassan, Alan Griffin)

### Blocked (Founder decision required)
- Custom domain: ayar.com.sa/.com/.net/.dev taken by other parties; ayar.sa free at SaudiNIC (account purchase)
- Newsletter provider: Buttondown account + API key needed (Founder action)
- Payment rail for sponsor invoices: Tap gateway not yet configured (Founder call)

**$1,000 target**: 3 founding sponsors × SAR 500–750/month × 3 months up front = SAR 6,750. Monthly billing does not reach it.

*All scores sourced from `data/tools.json` and `data/prompts.json`. No invented numbers.*
