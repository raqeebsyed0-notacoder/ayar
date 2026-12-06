# L1 Arabic fixes + sponsor run-of-site alignment — 2026-12-06

Scope applied: `site/build.py` only for content, plus the RTL ticker gap guard
in `site/static/style.css`. No deploy, no git commit. `data/tools.json`,
ops scripts, `vercel.json`, `data/sponsors.json`, and the English 7-page set
were not touched (English ticker keeps its five slots and `SAR`).

## Changes

1. **TODAY**: `TODAY = "2026-12-06"` in `site/build.py`. Arabic dates now read
   `٦ ديسمبر ٢٠٢٦`; English dates read `2026-12-06`.
2. **Arabic currency**: every `SAR` token removed from the Arabic home ticker,
   `/sponsor/`, and `/sponsor/one-pager/` (including the ticker modal script,
   which now emits the Arabic rate string on Arabic pages and `SAR …/mo`
   only on English pages). Rates are `٥٠٠ ريال/شهر` etc. English pages keep `SAR`.
3. **Sponsor policy (plan v7 §Sponsor / §Risk)**: run-of-site first at
   ٥٠٠ ريال/شهر, three-month term by default, monthly at the same rate.
   - `/sponsor/`: the six-placement founding table and the `٣٬٦٠٠` total are
     gone. One run-of-site row remains, at ٥٠٠ ريال/شهر, with the disclosure /
     exclusion sentence kept (labelled «إعلان», excluded from the benchmark,
     the JSON API and the index file).
   - `/sponsor/one-pager/`: mirrors the single placement and terms; the
     six-row price table and the 500–750 range are gone. The
     "ما لا يشتريه المال" disclosure paragraph is unchanged.
   - Arabic home ticker (`sponsor_ticker("ar")`): the five per-section open
     slots are replaced by one run-of-site placement labelled `إعلان` at
     `٥٠٠ ريال/شهر` (the house item and the inquiry modal remain; the modal
     Arabic terms now state the single placement, 3-month default term, and
     monthly at the same rate).
   - Both sponsor pages carry the section-pricing line:
     `تبدأ أسعار الأقسام بعد ٣٠ يوماً وبعد بلوغ ١٬٠٠٠ مشاهدة للقسم على الأقل، والسعر قرار المؤسس.`
4. **Minor**: sponsor table header `ريال/شهر لأول ٣ رعاة` →
   `ريال/شهر لأول ثلاثة رعاة` (header retained on the one-row table);
   `/submit/` `لكي تُدرج الأداة` → `لكي تُدرَج الأداة`.
5. **CSS gap guard** (`site/static/style.css`, v10.7): with five ticker slots
   removed, the Arabic track can be narrower than the viewport, so the −50%
   loop would scroll a blank gap on wide screens. RTL-only rule holds the
   track at `min-width:200%` and lets items share the extra width equally
   (halves stay equal, loop stays seamless), content centred.

Out-of-scope residual, by instruction: Arabic tool-detail pages still print
each vendor's `price_sar` string verbatim (e.g. `SAR 80/mo`) inside the
"السعر المعلن" cell and JSON-LD. Those values live in `data/tools.json`,
which this task forbids touching, and the verification grep below covers the
home, sponsor pages and hubs as specified.

## Verification (exact commands and output)

```
$ python3 site/build.py
built 92 routes, 40 tools, 17 prompts -> /opt/data/repos/ayar/dist (search index: 92 entries)
build_exit:0

$ grep -n "SAR" dist/index.html dist/sponsor/index.html dist/sponsor/one-pager/index.html dist/tools/index.html dist/use-cases/index.html dist/guides/index.html dist/careers/index.html dist/local/index.html
grep_exit:1 (no matches)

$ grep -o "٦ ديسمبر ٢٠٢٦" dist/index.html | head -1
٦ ديسمبر ٢٠٢٦
$ grep -o "2026-12-06" dist/en/index.html | head -1
2026-12-06

$ grep -c "٥٠٠ ريال/شهر" dist/index.html dist/sponsor/index.html dist/sponsor/one-pager/index.html
dist/index.html:2
dist/sponsor/index.html:4
dist/sponsor/one-pager/index.html:4
$ grep -c "تبدأ أسعار الأقسام بعد ٣٠ يوماً" dist/sponsor/index.html dist/sponsor/one-pager/index.html
dist/sponsor/index.html:1
dist/sponsor/one-pager/index.html:1
$ grep -c "ريال/شهر لأول ثلاثة رعاة" dist/sponsor/index.html
1
$ grep -c "لكي تُدرَج الأداة" dist/submit/index.html
1
$ grep -n "٣٬٦٠٠" dist/sponsor/index.html dist/sponsor/one-pager/index.html dist/index.html
old3600_grep_exit:1 (no matches)

Arabic home ticker, unique placements (data-placement values):
['الموضع الأول على الموقع كاملاً (run-of-site)']  — one placement, tag إعلان ×2 (loop duplicate)

$ python3 ops/verify.py
pages=93 links_checked=2171 errors=0 warnings=0
PASS

$ python3 ops/audit_consistency.py   (tail)
PASS  links resolve (2171 internal links)
PASS  English set is exactly the 7 pages [...]
== 0 failures ==

$ python3 ops/search_eval.py
score: 17/20 (85%) top-1
PASS: >=80% top-1 target met
```

All gates pass: build exit 0 (92 routes), verify PASS, audit 0 failures,
search_eval 85% (≥80%).
