# L2 batch-01 review — Ayar use cases (draft only)

Status: 24 records, all `draft`, batch `batch-01`. Not published. No native signature is claimed; `review` is null on every record pending the Arabic sample below. Read date for every source: 2026-12-06. Reworked 2026-12-06 after the independent review: the five flagged records were rewritten/re-sourced and all 24 source URLs were re-opened (see Rework note and Per-record source status below); the generic Nafath record was dropped and replaced in-domain with a specific biometric-verification record. The previous portal-how-to batch-01 (v1) is preserved unloaded at `data/use_cases/_rejected/batch-01-v1.json` (the loader reads only `data/use_cases/*.json`).

AI-assisted framing: الذكاء الاصطناعي يجهّز المسودة أو التلخيص أو المقارنة، والقاعدة الرسمية في `unique_fact_ar` تقيّدها، والإنسان وحده ينفّذ الإجراء في المنصة الرسمية — the portal click-path is only a constraint/verification step, never the product.

## Records (24)

| # | slug | title_ar | source title | source URL |
|---|---|---|---|---|
| 1 | `qiwa-contract-summary-before-signing` | تلخيص عقد قوى قبل التوقيع بالذكاء الاصطناعي | إدارة العقود — وزارة الموارد البشرية والتنمية الاجتماعية | https://www.hrsd.gov.sa/ministry-services/services/%D8%A5%D8%AF%D8%A7%D8%B1%D8%A9-%D8%A7%D9%84%D8%B9%D9%82%D9%88%D8%AF |
| 2 | `qiwa-transfer-request-letter-ai` | تجهيز ملف أهلية نقل خدمة عامل وافد بالذكاء الاصطناعي قبل التقديم | نقل خدمة عامل وافد — وزارة الموارد البشرية والتنمية الاجتماعية | https://www.hrsd.gov.sa/ministry-services/services/%D9%86%D9%82%D9%84-%D8%AE%D8%AF%D9%85%D8%A9-%D8%B9%D8%A7%D9%85%D9%84-%D9%88%D8%A7%D9%81%D8%AF |
| 3 | `qiwa-flexible-contract-review-ai` | مراجعة عقد العمل المرن قبل القبول بالذكاء الاصطناعي | العمل المرن (توثيق العقود) — وزارة الموارد البشرية والتنمية الاجتماعية | https://www.hrsd.gov.sa/ministry-services/services/%D8%A7%D9%84%D8%B9%D9%85%D9%84-%D8%A7%D9%84%D9%85%D8%B1%D9%86 |
| 4 | `qiwa-contract-end-summary-ai` | تجهيز ملخص إنهاء العلاقة التعاقدية في قوى بالذكاء الاصطناعي قبل الإرسال | انهاء العلاقة التعاقدية — وزارة الموارد البشرية والتنمية الاجتماعية | https://www.hrsd.gov.sa/ministry-services/services/%D8%A7%D9%86%D9%87%D8%A7%D8%A1-%D8%A7%D9%84%D8%B9%D9%84%D8%A7%D9%82%D8%A9-%D8%A7%D9%84%D8%AA%D8%B9%D8%A7%D9%82%D8%AF%D9%8A%D8%A9 |
| 5 | `hrsd-complaint-letter-ai` | صياغة شكوى إلى وزارة الموارد البشرية بالذكاء الاصطناعي | تقديم شكوى — وزارة الموارد البشرية والتنمية الاجتماعية | https://www.hrsd.gov.sa/make-complaint |
| 6 | `hrsd-escalation-timeline-ai` | تجهيز طلب تصعيد شكوى بالذكاء الاصطناعي لصفحة المستفيد | الوصول الى صفحة المستفيد (الشكاوي والبلاغات) — وزارة الموارد البشرية والتنمية الاجتماعية | https://www.hrsd.gov.sa/ministry-services/services/client-page |
| 7 | `hrsd-wage-protection-justification-ai` | تجهيز تبرير مخالفات حماية الأجور بالذكاء الاصطناعي قبل الرفع | رفع ملف حماية الأجور — وزارة الموارد البشرية والتنمية الاجتماعية | https://www.hrsd.gov.sa/ministry-services/services/%D8%B1%D9%81%D8%B9-%D9%85%D9%84%D9%81-%D8%AD%D9%85%D8%A7%D9%8A%D8%A9-%D8%A7%D9%84%D8%A3%D8%AC%D9%88%D8%B1 |
| 8 | `gosi-wage-certificate-summary-ai` | تلخيص شهادة الأجور من التأمينات بالذكاء الاصطناعي لمطابقة المدد | إصدار شهادة الأجور — المؤسسة العامة للتأمينات الاجتماعية | https://beta.gosi.gov.sa/services/individual-services/issueCertificate |
| 9 | `gosi-optional-registration-readiness-ai` | تجهيز قائمة تحقق للتسجيل الاختياري في التأمينات بالذكاء الاصطناعي | تسجيل مشترك اختياري — المؤسسة العامة للتأمينات الاجتماعية | https://www.gosi.gov.sa/ar/IndividualsServices/ServiceDetails/registerviceng |
| 10 | `gosi-subscription-data-correction-ai` | صياغة طلب تعديل بيانات اشتراك بالتأمينات بالذكاء الاصطناعي | تعديل بيانات اشتراك — المؤسسة العامة للتأمينات الاجتماعية | https://www.gosi.gov.sa/ar/IndividualsServices/ServiceDetails/Backdate_terminationjoiningdate |
| 11 | `zatca-einvoice-review-before-send-ai` | مراجعة فاتورة إلكترونية قبل إرسالها بالذكاء الاصطناعي لمتطلبات زاتكا | كيف تستعد للمرحلة الأولى من الفوترة الإلكترونية؟ — هيئة الزكاة والضريبة والجمارك | https://zatca.gov.sa/ar/E-Invoicing/PreparingYourBusiness/Phase1/Pages/How-to-prepare.aspx |
| 12 | `zatca-vat-registration-check-summary-ai` | تلخيص نتيجة التحقق من تسجيل منشأة في ضريبة القيمة المضافة بالذكاء الاصطناعي | التحقق من التسجيل في ضريبة القيمة المضافة — هيئة الزكاة والضريبة والجمارك | https://zatca.gov.sa/ar/eServices/Pages/eServices-007.aspx |
| 13 | `zatca-withholding-payment-invoice-check-ai` | مراجعة فاتورة سداد ضريبة الاستقطاع بالذكاء الاصطناعي قبل الدفع | سداد ضريبة الاستقطاع — هيئة الزكاة والضريبة والجمارك | https://www.zatca.gov.sa/ar/eServices/Pages/eservices-066.aspx |
| 14 | `najiz-objection-memo-ai` | صياغة لائحة اعتراض على حكم بالذكاء الاصطناعي عبر ناجز | الاعتراض على الحكم — وزارة العدل | https://moj.gov.sa/ar/eServices/Pages/cba332a0-28b8-4ce0-ab00-ef4ddeb9ab64.aspx |
| 15 | `najiz-execution-request-file-ai` | تجهيز ملف طلب تنفيذ بسند تنفيذي بالذكاء الاصطناعي عبر ناجز | تقديم طلب تنفيذ — وزارة العدل | https://www.moj.gov.sa/ar/eServices/Pages/1c719954-3463-4754-85e1-1b319b937b86.aspx |
| 16 | `najiz-judgment-verification-summary-ai` | تلخيص نتيجة التحقق من صك حكم بالذكاء الاصطناعي قبل الاعتماد عليه | التحقق من صك حكم (درجة أولى - استئناف) — وزارة العدل | https://www.moj.gov.sa/ar/eServices/Pages/b8df3798-11e4-428d-a7d8-ac66656a2a5f.aspx |
| 17 | `muqeem-passport-transactions-queue-ai` | تجهيز قائمة معاملات جوازات الموظفين في مقيم بالذكاء الاصطناعي | منصة مقيم — muqeem.sa | https://muqeem.sa/ |
| 18 | `muqeem-resident-data-match-ai` | مطابقة بيانات موظف مقيم قبل معاملة جواز بالذكاء الاصطناعي | منصة مقيم — muqeem.sa | https://muqeem.sa/ |
| 19 | `nafath-biometric-verification-prep-ai` | تلخيص متطلبات التحقق بالسمات الحيوية عبر نفاذ في قائمة تحقق قبل البدء بالذكاء الاصطناعي | خدمة التحقق من خلال السمات الحيوية — الهيئة السعودية للبيانات والذكاء الاصطناعي (سدايا) | https://sdaia.gov.sa/ar/Services/Pages/ServiceDetails.aspx?ServiceID=2 |
| 20 | `absher-clearance-certificate-cover-letter-ai` | صياغة خطاب مصاحب لشهادة خلو السوابق بالذكاء الاصطناعي وتجهيز ملفها | الأسئلة الشائعة — أبشر | https://www.absher.sa/wps/wcm/connect/individuals/contents/individuals+AR/FAQs_AR |
| 21 | `absher-digital-id-presentation-note-ai` | تجهيز ملاحظة تقديم الهوية الرقمية لجهة طالبة بالذكاء الاصطناعي عبر أبشر | خدمات عامة — دليل خدمات أبشر | https://www.absher.sa/wps/wcm/connect/individuals/contents/individuals+AR/eServices+User+Guide/eServices/General-Services/ |
| 22 | `absher-family-residence-renewal-match-ai` | مطابقة بيانات تابع قبل تجديد هوية مقيم بالذكاء الاصطناعي عبر أبشر | الجوازات — دليل خدمات أبشر | https://absher.sa/wps/wcm/connect/individuals/contents/individuals+AR/eServices+User+Guide/eServices/Passport-Services/ |
| 23 | `balady-commercial-licence-prep-ai` | تجهيز طلب رخصة تجارية عبر بلدي بالذكاء الاصطناعي | إصدار رخصة تجارية — وزارة البلديات والإسكان | https://momah.gov.sa/ar/e-services/asdar-rkhst-tjaryt |
| 24 | `balady-violation-objection-prep-ai` | تجهيز اعتراض على مخالفة بلدية بالذكاء الاصطناعي للوحة بلدي | لوحة التحكم — وزارة البلديات والإسكان | https://momah.gov.sa/ar/e-services/lwht-althkm |

Domain tally (by slug prefix): Qiwa 4, HRSD 3, GOSI 3, ZATCA 3, Najiz 3, Absher 3 (at most 6), Muqeem 2, Balady/municipal 2, Nafath 1 (biometric-verification replacement, sourced to SDAIA) — total 24.

## Sampled 10 for Arabic review

The following 10 slugs are sampled for native Arabic review (plan v7 §Risk: batch sample of 10, minimum 5; 100% pass or the batch is held). Unsigned means unpublished. Updated in the rework: `nafath-unified-access-prep-ai` was dropped and replaced by `nafath-biometric-verification-prep-ai`, which takes its sample slot; the sampled Qiwa-transfer, Najiz-objection and Balady titles/URLs below are the reworked versions.

- `qiwa-contract-summary-before-signing` — تلخيص عقد قوى قبل التوقيع بالذكاء الاصطناعي — https://www.hrsd.gov.sa/ministry-services/services/%D8%A5%D8%AF%D8%A7%D8%B1%D8%A9-%D8%A7%D9%84%D8%B9%D9%82%D9%88%D8%AF
- `qiwa-transfer-request-letter-ai` — تجهيز ملف أهلية نقل خدمة عامل وافد بالذكاء الاصطناعي قبل التقديم — https://www.hrsd.gov.sa/ministry-services/services/%D9%86%D9%82%D9%84-%D8%AE%D8%AF%D9%85%D8%A9-%D8%B9%D8%A7%D9%85%D9%84-%D9%88%D8%A7%D9%81%D8%AF
- `hrsd-escalation-timeline-ai` — تجهيز طلب تصعيد شكوى بالذكاء الاصطناعي لصفحة المستفيد — https://www.hrsd.gov.sa/ministry-services/services/client-page
- `gosi-subscription-data-correction-ai` — صياغة طلب تعديل بيانات اشتراك بالتأمينات بالذكاء الاصطناعي — https://www.gosi.gov.sa/ar/IndividualsServices/ServiceDetails/Backdate_terminationjoiningdate
- `zatca-einvoice-review-before-send-ai` — مراجعة فاتورة إلكترونية قبل إرسالها بالذكاء الاصطناعي لمتطلبات زاتكا — https://zatca.gov.sa/ar/E-Invoicing/PreparingYourBusiness/Phase1/Pages/How-to-prepare.aspx
- `najiz-objection-memo-ai` — صياغة لائحة اعتراض على حكم بالذكاء الاصطناعي عبر ناجز — https://moj.gov.sa/ar/eServices/Pages/cba332a0-28b8-4ce0-ab00-ef4ddeb9ab64.aspx
- `muqeem-resident-data-match-ai` — مطابقة بيانات موظف مقيم قبل معاملة جواز بالذكاء الاصطناعي — https://muqeem.sa/
- `nafath-biometric-verification-prep-ai` — تلخيص متطلبات التحقق بالسمات الحيوية عبر نفاذ في قائمة تحقق قبل البدء بالذكاء الاصطناعي — https://sdaia.gov.sa/ar/Services/Pages/ServiceDetails.aspx?ServiceID=2
- `absher-family-residence-renewal-match-ai` — مطابقة بيانات تابع قبل تجديد هوية مقيم بالذكاء الاصطناعي عبر أبشر — https://absher.sa/wps/wcm/connect/individuals/contents/individuals+AR/eServices+User+Guide/eServices/Passport-Services/
- `balady-commercial-licence-prep-ai` — تجهيز طلب رخصة تجارية عبر بلدي بالذكاء الاصطناعي — https://momah.gov.sa/ar/e-services/asdar-rkhst-tjaryt

Reviewer signature: ______________________  Date: ____________  (blank = unsigned = unpublished)

## Page-worthiness note

Plan v7 §Coverage page-worthiness test (all five must pass): real search demand; one specific task; a unique sourced fact; a Saudi reader would act; not already answered. Fail means merge. Every record above sets `checks.demand`, `checks.one_task`, `checks.unique_fact`, `checks.saudi_acts`, and `checks.not_answered` to true only because its `task_ar` is a single AI-assisted Saudi task that ends in a named official act the human must still perform, its `unique_fact_ar` paraphrases the opened official source as the rule the AI output must satisfy, and no Ayar page covers this AI-assisted task (the guides section is empty in coverage, and the two seed records cover different tasks: driving-licence renewal checklist and ZATCA phase-two readiness). Records that failed a check were to be rewritten or dropped; this batch delivers exactly 24 that pass.

Source access note (corrected, rework audit 2026-12-06): every one of the 24 final source URLs listed above was opened on 2026-12-06 and its rendered text was read before citing it — no final fact relies on a search snippet alone. Opened in full by direct fetch: the six HRSD pages (records 1-6), the replacement HRSD wage-protection page (record 7), GOSI wage-certificate (8), ZATCA phase-1 (11), ZATCA VAT-verification and withholding-payment pages (12-13), the three MOJ pages (14-16), and the two MOMAH pages (23-24). Opened in a real browser (the pages are JavaScript shells to a plain fetch): GOSI optional-registration and subscription-correction (9-10) and the Muqeem portal (17-18, one page serving both records). Opened in a real browser at Absher/SDAIA (plain fetches to absher.sa are reset and to sdaia.gov.sa are rejected, so the browser-rendered text is the evidence): SDAIA biometric-verification service page (19), Absher FAQ page (20), Absher General-Services guide (21) and Absher Passport-Services guide (22). Did NOT open, and therefore no longer cited: all nine original my.gov.sa service URLs (records 7, 12, 14, 15, 19, 20, 21, 22, 24 in the pre-rework batch) returned HTTP 403 / a Cloudflare block page both by direct fetch and in a real browser, so each was replaced with the working agency page listed above; the pre-rework Balady URL was replaced with the MOMAH commercial-licence page (record 23) as instructed by the review, and the MOMAH page opened in full confirms the same five SLA documents. The indexed long Absher portal URLs for records 20-22 returned Absher's own "content not found" notice in a real browser, so the working Absher FAQ/guide pages above replace them. No fees, deadlines, or legal effects are asserted beyond what the cited, opened source states; legal/tax/employment/court/municipal records carry a 'ليست استشارة قانونية' (or ضريبية) line in `pitfalls_ar`, and every record carries a human-review pitfall.

## Per-record source status (rework audit, 2026-12-06)

| # | slug | source status |
|---|---|---|
| 1 | `qiwa-contract-summary-before-signing` | Opened 2026-12-06, full text read (direct fetch); supports `unique_fact_ar`. |
| 2 | `qiwa-transfer-request-letter-ai` | Opened 2026-12-06, full text read (direct fetch); supports `unique_fact_ar`. |
| 3 | `qiwa-flexible-contract-review-ai` | Opened 2026-12-06, full text read (direct fetch); supports `unique_fact_ar`. |
| 4 | `qiwa-contract-end-summary-ai` | Opened 2026-12-06, full text read (direct fetch); supports `unique_fact_ar`. |
| 5 | `hrsd-complaint-letter-ai` | Opened 2026-12-06, full text read (direct fetch); supports `unique_fact_ar`. |
| 6 | `hrsd-escalation-timeline-ai` | Opened 2026-12-06, full text read (direct fetch); supports `unique_fact_ar`. |
| 7 | `hrsd-wage-protection-justification-ai` | Opened 2026-12-06, full text read (direct fetch); supports `unique_fact_ar`; source replaced (original my.gov.sa URL returned 403/Cloudflare). |
| 8 | `gosi-wage-certificate-summary-ai` | Opened 2026-12-06, full text read (direct fetch); supports `unique_fact_ar`. |
| 9 | `gosi-optional-registration-readiness-ai` | Opened 2026-12-06 in a real browser (JavaScript-rendered page); rendered text supports `unique_fact_ar`. |
| 10 | `gosi-subscription-data-correction-ai` | Opened 2026-12-06 in a real browser (JavaScript-rendered page); rendered text supports `unique_fact_ar`. |
| 11 | `zatca-einvoice-review-before-send-ai` | Opened 2026-12-06, full text read (direct fetch); supports `unique_fact_ar`. |
| 12 | `zatca-vat-registration-check-summary-ai` | Opened 2026-12-06, full text read (direct fetch); supports `unique_fact_ar`; source replaced (original my.gov.sa URL returned 403/Cloudflare). |
| 13 | `zatca-withholding-payment-invoice-check-ai` | Opened 2026-12-06, full text read (direct fetch); supports `unique_fact_ar`. |
| 14 | `najiz-objection-memo-ai` | Opened 2026-12-06, full text read (direct fetch); supports `unique_fact_ar`; source replaced (original my.gov.sa URL returned 403/Cloudflare). |
| 15 | `najiz-execution-request-file-ai` | Opened 2026-12-06, full text read (direct fetch); supports `unique_fact_ar`; source replaced (original my.gov.sa URL returned 403/Cloudflare). |
| 16 | `najiz-judgment-verification-summary-ai` | Opened 2026-12-06, full text read (direct fetch); supports `unique_fact_ar`. |
| 17 | `muqeem-passport-transactions-queue-ai` | Opened 2026-12-06 in a real browser (JavaScript-rendered page); rendered text supports `unique_fact_ar`. |
| 18 | `muqeem-resident-data-match-ai` | Opened 2026-12-06 in a real browser (JavaScript-rendered page); rendered text supports `unique_fact_ar`. |
| 19 | `nafath-biometric-verification-prep-ai` | Opened 2026-12-06 in a real browser (SDAIA service page, ServiceID=2); rendered text supports `unique_fact_ar`. REPLACEMENT record for dropped `nafath-unified-access-prep-ai`. |
| 20 | `absher-clearance-certificate-cover-letter-ai` | Opened 2026-12-06 in a real browser (Absher FAQ page; clearance issuance-path answer read in the page); supports the reworked `unique_fact_ar`. Source replaced (my.gov.sa 403). |
| 21 | `absher-digital-id-presentation-note-ai` | Opened 2026-12-06 in a real browser (Absher General-Services guide, digital-documents/verification sections); supports the reworked `unique_fact_ar`. Source replaced (my.gov.sa 403). |
| 22 | `absher-family-residence-renewal-match-ai` | Opened 2026-12-06 in a real browser (Absher Passport-Services guide, residence-renewal section); supports `unique_fact_ar`. Source replaced (my.gov.sa 403). |
| 23 | `balady-commercial-licence-prep-ai` | Opened 2026-12-06, full text read (direct fetch, MOMAH); supports `unique_fact_ar` including the five SLA documents. Source replaced per review (old Balady URL no longer cited). |
| 24 | `balady-violation-objection-prep-ai` | Opened 2026-12-06, full text read (direct fetch, MOMAH dashboard page); supports `unique_fact_ar`. Source replaced (original my.gov.sa URL returned 403/Cloudflare). |

## Rework note

Applied from the independent review, then re-verified against the opened pages above:

1. `qiwa-transfer-request-letter-ai` — rewritten as ONE route only (attraction from another employer; the service page also covers internal transfer, but the task no longer tries to do both). No letter and no portal data-list are required any more: the AI task is an internal eligibility/matching file (current employer, new establishment, agreed terms), the human alone enters the worker's residence number in the employer account, and `unique_fact_ar` now states the service's scope (attraction / internal transfer as covered) with no documents required — not the click path.
2. `zatca-einvoice-review-before-send-ai` — the translationese step was replaced with the prescribed MSA wording (compatible system not manual issuance; system generates the QR code; prevents more than one invoice sequence; invoice contains the additional required elements), and `unique_fact_ar` was aligned to the opened ZATCA page.
3. `najiz-objection-memo-ai` — source replaced with the working MOJ objection page (opened; eligibility quoted in `unique_fact_ar`: non-final judgment, not a small claim, objection period by case classification from delivery/successful notification). The unsourced commercial-case sentence and the designated-place/attachments detail were deleted from the record; the agency-powers pitfall now mirrors a condition actually printed on the opened MOJ page.
4. `nafath-unified-access-prep-ai` — DROPPED. It was a generic pre-login checklist resting on a one-line service description. Replaced in-domain by `nafath-biometric-verification-prep-ai`, sourced to the specific SDAIA biometric-verification service page (opened in a browser): the AI task summarises that service's stated requirements (activated Absher account only; fingerprint/face verification via the phone camera) into a pre-login checklist, and the human alone completes verification.
5. `balady-commercial-licence-prep-ai` — `source.url` replaced with the MOMAH e-service page `https://momah.gov.sa/ar/e-services/asdar-rkhst-tjaryt`, re-read in full on 2026-12-06 (read_date updated to the re-read); the five-document SLA fact is confirmed on that page and kept. The separate civil-defence-invoice pitfall sentence, which the MOMAH page does not state, was removed.
6. Full 24-URL audit — all nine my.gov.sa sources (403/Cloudflare even in a real browser) were replaced with working official agency pages (HRSD, ZATCA, MOJ x2, Absher x3, MOMAH dashboard, plus SDAIA for the replacement Nafath record), each opened before citing; Absher-record facts that only the blocked pages had stated (30-day clearance validity, national-address delivery) were removed and the records re-anchored to what the opened Absher FAQ/guide pages actually state. No other translationese or unsourced legal sentence was found in the remaining records; `steps_ar`/`pitfalls_ar` that merely restate a user's own checks were left as instructions, not sourced claims.

## Verification

- JSON validity checked with `python3 -m json.tool data/use_cases/batch-01.json` (valid).
- `python3 ops/use_cases.py --check`: exit 0, `PASS 26 records: 26 passed, 0 failed` — the 24 batch-01 records above plus 2 pre-existing seed records in `data/use_cases.json` (not part of this batch, not edited here). An inline check also confirmed: exactly 24 records in batch-01, 24 unique slugs, every `tools[].slug` exists in `data/tools.json` (used: `allam`, `chatgpt`, `claude`, `command-r7b-arabic`, `gemini`, `notion-ai`, each with a specific draft/summarize/check/compare role; no generic search-for-requirements use), and every `source.read_date` is 2026-12-06, and in the rework audit every one of the 24 final `source.url` values was opened (direct fetch or real-browser render, per the per-record table) and found to support its record's `unique_fact_ar`; no my.gov.sa or pre-rework Balady URL remains in the batch.
- No build, no deploy, no publication. This batch did not create or edit `data/use_cases.json`, `site/build.py`, ops scripts, or tools data.
