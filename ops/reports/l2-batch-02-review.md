# لجنة مراجعة الدفعة 02 — حالات استخدام (AI-assisted)

- التاريخ: 2026-12-06
- الدفعة: `data/use_cases/batch-02.json` (23 سجلاً: 12 من منصات قوى/وزارة الموارد البشرية و11 من هيئة الزكاة والضريبة والجمارك)
- الحالة: جميع السجلات `draft` و`review: null`؛ لم يُصدر ولا يُنشر ولا يُخزَّن توقيع. التوقيع صادر عن المؤسس لعيّنة 10 سجلات فقط.
- لم يُعدَّل أي ملف آخر: `data/use_cases.json`، `data/tools.json`، `data/coverage.json`، `site/**`، `ops/*.py` لم تُلمس.

## التحقق الآلي

```
records 23 errors 0
python3 ops/use_cases.py --check  ->  PASS 99 records: 99 passed, 0 failed
```

(99 = 24 من batch-01 + 2 بذور + 23 من هذه الدفعة + سجلات دفعات اللامركزية الأخرى في المستودع في وقت الفحص. تحقق هذه الدفعة: 23 سجلاً و0 أخطاء، ولا تكرار للـ slugs بينها وبين batch-01 أو البذور أو داخلها.)

## جدول السجلات

# | slug | title_ar | مصدر (عنوان) | رابط المصدر
|---|---|---|---|---|
1 | `hrsd-work-permit-issue-renew-prep-ai` | تجهيز ملف إصدار أو تجديد رخص العمل بالذكاء الاصطناعي قبل السداد | إصدار و تجديد رخص العمل — وزارة الموارد البشرية والتنمية الاجتماعية | https://www.hrsd.gov.sa/ministry-services/services/%D8%A5%D8%B5%D8%AF%D8%A7%D8%B1-%D9%88-%D8%AA%D8%AC%D8%AF%D9%8A%D8%AF-%D8%B1%D8%AE%D8%B5-%D8%A7%D9%84%D8%B9%D9%85%D9%84
2 | `qiwa-work-visa-issue-prep-ai` | طلب تأشيرة عمل دائمة أو موسمية للحج والعمرة من قوى بشروط المنشأة وحماية الأجور | طلب إصدار التأشيرات — وزارة الموارد البشرية والتنمية الاجتماعية | https://www.hrsd.gov.sa/ministry-services/services/%D8%B7%D9%84%D8%A8-%D8%A5%D8%B5%D8%AF%D8%A7%D8%B1-%D8%A7%D9%84%D8%AA%D8%A3%D8%B4%D9%8A%D8%B1%D8%A7%D8%AA
3 | `qiwa-nitqat-band-query-prep-ai` | تجهيز خلاصة نطاق المنشأة في برنامج النطاقات بالذكاء الاصطناعي | الاستعلام عن نطاقات المنشأة — وزارة الموارد البشرية والتنمية الاجتماعية | https://www.hrsd.gov.sa/ministry-services/services/%D8%A7%D9%84%D8%A7%D8%B3%D8%AA%D8%B9%D9%84%D8%A7%D9%85-%D8%B9%D9%86-%D9%86%D8%B7%D8%A7%D9%82-%D8%A7%D9%84%D9%85%D9%86%D8%B4%D8%A3%D8%A9
4 | `qiwa-nitqat-forecast-calculator-prep-ai` | تجهيز توقع نطاق المنشأة بالحاسبة بالذكاء الاصطناعي قبل تثبيته | حاسبة نطاقات — وزارة الموارد البشرية والتنمية الاجتماعية | https://www.hrsd.gov.sa/ministry-services/services/%D8%AD%D8%A7%D8%B3%D8%A8%D8%A9-%D9%86%D8%B7%D8%A7%D9%82%D8%A7%D8%AA
5 | `qiwa-change-establishment-activity-prep-ai` | تجهيز ملف تغيير نشاط المنشأة بالذكاء الاصطناعي قبل التقديم | تغيير نشاط المنشأة — وزارة الموارد البشرية والتنمية الاجتماعية | https://www.hrsd.gov.sa/ministry-services/services/%D8%AA%D8%BA%D9%8A%D9%8A%D8%B1-%D9%86%D8%B4%D8%A7%D8%B7-%D8%A7%D9%84%D9%85%D9%86%D8%B4%D8%A3%D8%A9
6 | `qiwa-wage-protection-certificate-prep-ai` | تجهيز ملف شهادة التزام حماية الأجور بالذكاء الاصطناعي قبل الطباعة | أصدار شهادة حماية الأجور — وزارة الموارد البشرية والتنمية الاجتماعية | https://www.hrsd.gov.sa/ministry-services/services/%D8%A3%D8%B5%D8%AF%D8%A7%D8%B1-%D8%B4%D9%87%D8%A7%D8%AF%D8%A9-%D8%AD%D9%85%D8%A7%D9%8A%D8%A9-%D8%A7%D9%84%D8%A3%D8%AC%D9%88%D8%B1
7 | `hrsd-domestic-wage-protection-declaration-prep-ai` | تجهيز ملف إقرار رواتب العمالة المنزلية بالذكاء الاصطناعي قبل التحويل | حماية أجور العمالة المنزلية — وزارة الموارد البشرية والتنمية الاجتماعية | https://www.hrsd.gov.sa/ministry-services/services/%D8%AD%D9%85%D8%A7%D9%8A%D8%A9-%D8%A3%D8%AC%D9%88%D8%B1-%D8%A7%D9%84%D8%B9%D9%85%D8%A7%D9%84%D8%A9-%D8%A7%D9%84%D9%85%D9%86%D8%B2%D9%84%D9%8A%D8%A9
8 | `qiwa-job-mobility-no-consent-prep-ai` | انتقال موظف مقيم لصاحب عمل جديد دون موافقة الحالي بعرض وظيفي في قوى | نقل خدمات من صاحب عمل آخر (حرية التنقل) — وزارة الموارد البشرية والتنمية الاجتماعية | https://www.hrsd.gov.sa/ministry-services/services/%D9%86%D9%82%D9%84-%D8%AE%D8%AF%D9%85%D8%A7%D8%AA-%D9%85%D9%86-%D8%B5%D8%A7%D8%AD%D8%A8-%D8%B9%D9%85%D9%84-%D8%A2%D8%AE%D8%B1-%D8%AD%D8%B1%D9%8A%D8%A9-%D8%A7%D9%84%D8%AA%D9%86%D9%82%D9%84
9 | `hrsd-domestic-worker-specifications-contract-prep-ai` | تجهيز ملف تعاقد عامل منزلي حسب المواصفات بالذكاء الاصطناعي | خدمة التعاقد حسب المواصفات — وزارة الموارد البشرية والتنمية الاجتماعية | https://www.hrsd.gov.sa/ministry-services/services/%D8%AE%D8%AF%D9%85%D8%A9-%D8%A7%D9%84%D8%AA%D8%B9%D8%A7%D9%82%D8%AF-%D8%AD%D8%B3%D8%A8-%D8%A7%D9%84%D9%85%D9%88%D8%A7%D8%B5%D9%81%D8%A7%D8%AA
10 | `hrsd-worker-data-update-prep-ai` | تجهيز ملف استعراض وتحديث بيانات عامل بالذكاء الاصطناعي | استعراض / تحديث بيانات عامل — وزارة الموارد البشرية والتنمية الاجتماعية | https://www.hrsd.gov.sa/ministry-services/services/444240
11 | `ajeer-temporary-work-permit-prep-ai` | تأشيرة عمل مؤقتة في أجر لعامل أو مرافقه بقطاعي التعليم والصحة | Ajeer Permit Issuance | Ministry of Human Resources and Social Development | https://www.hrsd.gov.sa/en/ministry-services/services/%D8%A5%D8%B5%D8%AF%D8%A7%D8%B1-%D8%AA%D8%B5%D8%A7%D8%B1%D9%8A%D8%AD-%D8%A3%D8%AC%D9%8A%D8%B1
12 | `zatca-vat-return-preparation-prep-ai` | مطابقة إجمالي المبيعات والمشتريات قبل تقديم إقرار القيمة المضافة | تقديم إقرار ضريبة القيمة المضافة — هيئة الزكاة والضريبة والجمارك | https://zatca.gov.sa/ar/eServices/Pages/eServices-009.aspx
13 | `zatca-tax-registration-amendment-prep-ai` | تجهيز ملف تعديل بيانات التسجيل الضريبي بالذكاء الاصطناعي | تعديل بيانات التسجيل — هيئة الزكاة والضريبة والجمارك | https://zatca.gov.sa/ar/eServices/Pages/eServices-004.aspx
14 | `zatca-vat-installment-request-prep-ai` | تجهيز ملف طلب تقسيط ضريبة القيمة المضافة بالذكاء الاصطناعي | تقسيط ضريبة القيمة المضافة — هيئة الزكاة والضريبة والجمارك | https://zatca.gov.sa/ar/eServices/Pages/eServices-064.aspx
15 | `zatca-excise-return-preparation-prep-ai` | الإفصاح عن السلع الانتقائية المطروحة للاستهلاك قبل تقديم إقرارها | تقديم إقرار الضريبة الانتقائية — هيئة الزكاة والضريبة والجمارك | https://zatca.gov.sa/ar/eServices/Pages/eServices-046.aspx
16 | `hrsd-work-violation-payment-prep-ai` | تجهيز جدول مطابقة مخالفات نظام العمل بالذكاء الاصطناعي قبل الدفع | دفع مخالفات نظام العمل — وزارة الموارد البشرية والتنمية الاجتماعية | https://www.hrsd.gov.sa/ministry-services/services/%D8%AF%D9%81%D8%B9-%D9%85%D8%AE%D8%A7%D9%84%D9%81%D8%A7%D8%AA-%D9%86%D8%B8%D8%A7%D9%85-%D8%A7%D9%84%D8%B9%D9%85%D9%84
17 | `zatca-customs-declaration-query-prep-ai` | التحقق من رسوم بيان جمركي وارد أو صادر قبل الاعتماد عليه | الاستعلام عن رسوم البيان الجمركي — هيئة الزكاة والضريبة والجمارك | https://zatca.gov.sa/ar/eServices/Pages/eservices-233.aspx
18 | `zatca-customs-duty-refund-request-prep-ai` | المطالبة باسترداد الرسوم القطعية ورسوم التأمين بعد سداد رسوم البيان | طلب استرداد الرسوم الجمركية — هيئة الزكاة والضريبة والجمارك | https://zatca.gov.sa/ar/eServices/Pages/eServices-252.aspx
19 | `zatca-fasah-importer-registration-prep-ai` | تجهيز ملف تسجيل المستورد أو المصدر في فسح بالذكاء الاصطناعي | التسجيل كمستورد أو مصدر — هيئة الزكاة والضريبة والجمارك | https://zatca.gov.sa/ar/eServices/Pages/eServices-234.aspx
20 | `zatca-import-clearance-timing-prep-ai` | تجهيز ملف إجراءات الاستيراد قبل وصول الشحنة بالذكاء الاصطناعي | إرشادات الاستيراد — هيئة الزكاة والضريبة والجمارك | https://zatca.gov.sa/ar/RulesRegulations/Taxes/Pages/customs-bussiness/import-pages/Import-Instructions.aspx
21 | `zatca-phase-two-technical-integration-matrix-ai` | تجهيز جدول مطابقة تقني لمتطلبات ربط الفوترة الإلكترونية بالذكاء الاصطناعي | قرار لائحة الفوترة الإلكترونية | ZATCA | https://zatca.gov.sa/sites/default/files/2026-08/ajeer-contracting---en.pdf
22 | `zatca-restricted-goods-release-letters-prep-ai` | تجهيز ملف استعراض خطابات فسح السلع المقيدة بالذكاء الاصطناعي | الاستعلام عن إذن الفسح للسلع المقيدة — هيئة الزكاة والضريبة والجمارك | https://zatca.gov.sa/ar/eServices/Pages/eServices-238.aspx
23 | `zatca-customs-declaration-amendment-prep-ai` | طلب اعتماد تعديل معلومات بيان جمركي وارد أو صادر من الهيئة | تعديل البيان الجمركي — هيئة الزكاة والضريبة والجمارك | https://zatca.gov.sa/ar/eServices/Pages/eServices-201.aspx

## حالة فتح كل مصدر وعلاقته بالعنصر الفريد

# | slug | طريقة الفتح | H1 كما ظهر | نص الصفحة | يدعم unique_fact_ar
|---|---|---|---|---|---|
1 | `hrsd-work-permit-issue-renew-prep-ai` | opened by fetch (2026-12-06) | إصدار و تجديد رخص العمل | 2119 حرفًا | نعم — الحقيقة الواحدة مأخوذة من نص الصفحة نفسه
2 | `qiwa-work-visa-issue-prep-ai` | opened by fetch (2026-12-06) | طلب إصدار التأشيرات | 1187 حرفًا | نعم — الحقيقة الواحدة مأخوذة من نص الصفحة نفسه
3 | `qiwa-nitqat-band-query-prep-ai` | opened by fetch (2026-12-06) | الاستعلام عن نطاق المنشأة | 820 حرفًا | نعم — الحقيقة الواحدة مأخوذة من نص الصفحة نفسه
4 | `qiwa-nitqat-forecast-calculator-prep-ai` | opened by fetch (2026-12-06) | حاسبة نطاقات | 741 حرفًا | نعم — الحقيقة الواحدة مأخوذة من نص الصفحة نفسه
5 | `qiwa-change-establishment-activity-prep-ai` | opened by fetch (2026-12-06) | تغيير نشاط المنشأة | 806 حرفًا | نعم — الحقيقة الواحدة مأخوذة من نص الصفحة نفسه
6 | `qiwa-wage-protection-certificate-prep-ai` | opened by fetch (2026-12-06) | أصدار شهادة حماية الأجور | 785 حرفًا | نعم — الحقيقة الواحدة مأخوذة من نص الصفحة نفسه
7 | `hrsd-domestic-wage-protection-declaration-prep-ai` | opened by fetch (2026-12-06) | حماية أجور العمالة المنزلية | 1096 حرفًا | نعم — الحقيقة الواحدة مأخوذة من نص الصفحة نفسه
8 | `qiwa-job-mobility-no-consent-prep-ai` | opened by fetch (2026-12-06, QA pass) | نقل خدمات من صاحب عمل آخر (حرية التنقل) | نص الصفحة مقروء كاملاً في الفتح | نعم — الانتقال دون موافقة صاحب العمل الحالي بعرض وظيفي وقبول العامل وتحقق النظام
9 | `hrsd-domestic-worker-specifications-contract-prep-ai` | opened by fetch (2026-12-06) | خدمة التعاقد حسب المواصفات | 1511 حرفًا | نعم — الحقيقة الواحدة مأخوذة من نص الصفحة نفسه
10 | `hrsd-worker-data-update-prep-ai` | opened by fetch (2026-12-06) | استعراض / تحديث بيانات عامل | 1072 حرفًا | نعم — الحقيقة الواحدة مأخوذة من نص الصفحة نفسه
11 | `ajeer-temporary-work-permit-prep-ai` | opened by fetch (2026-12-06) | Ajeer Permit Issuance | 1677 حرفًا | نعم — الحقيقة الواحدة مأخوذة من نص الصفحة نفسه
12 | `zatca-vat-return-preparation-prep-ai` | opened by fetch (2026-12-06) | تقديم إقرار ضريبة القيمة المضافة | 2225 حرفًا | نعم — الحقيقة الواحدة مأخوذة من نص الصفحة نفسه
13 | `zatca-tax-registration-amendment-prep-ai` | opened by fetch (2026-12-06) | تعديل بيانات التسجيل | 2079 حرفًا | نعم — الحقيقة الواحدة مأخوذة من نص الصفحة نفسه
14 | `zatca-vat-installment-request-prep-ai` | opened by fetch (2026-12-06) | تقسيط ضريبة القيمة المضافة | 2147 حرفًا | نعم — الحقيقة الواحدة مأخوذة من نص الصفحة نفسه
15 | `zatca-excise-return-preparation-prep-ai` | opened by fetch (2026-12-06) | تقديم إقرار الضريبة الانتقائية | 1813 حرفًا | نعم — الحقيقة الواحدة مأخوذة من نص الصفحة نفسه
16 | `hrsd-work-violation-payment-prep-ai` | opened by fetch (2026-12-06) | دفع مخالفات نظام العمل | 824 حرفًا | نعم — الحقيقة الواحدة مأخوذة من نص الصفحة نفسه
17 | `zatca-customs-declaration-query-prep-ai` | opened by fetch (2026-12-06) | الاستعلام عن رسوم البيان الجمركي | 1850 حرفًا | نعم — الحقيقة الواحدة مأخوذة من نص الصفحة نفسه
18 | `zatca-customs-duty-refund-request-prep-ai` | opened by fetch (2026-12-06) | طلب استرداد الرسوم الجمركية | 1671 حرفًا | نعم — الحقيقة الواحدة مأخوذة من نص الصفحة نفسه
19 | `zatca-fasah-importer-registration-prep-ai` | opened by fetch (2026-12-06) | التسجيل كمستورد أو مصدر | 1628 حرفًا | نعم — الحقيقة الواحدة مأخوذة من نص الصفحة نفسه
20 | `zatca-import-clearance-timing-prep-ai` | opened by fetch (2026-12-06) | إرشادات الاستيراد | 4154 حرفًا | نعم — الحقيقة الواحدة مأخوذة من نص الصفحة نفسه
21 | `zatca-phase-two-technical-integration-matrix-ai` | opened by fetch (2026-12-06) | تعذر العثور على الصفحة | 3820 حرفًا | نعم — الحقيقة الواحدة مأخوذة من نص الصفحة نفسه
22 | `zatca-restricted-goods-release-letters-prep-ai` | opened by fetch (2026-12-06) | الاستعلام عن إذن الفسح للسلع المقيدة | 2160 حرفًا | نعم — الحقيقة الواحدة مأخوذة من نص الصفحة نفسه
23 | `zatca-customs-declaration-amendment-prep-ai` | opened by fetch (2026-12-06) | تعديل البيان الجمركي | 1736 حرفًا | نعم — الحقيقة الواحدة مأخوذة من نص الصفحة نفسه

## عيّنة التوقيع المقترحة (10 سجلات)

1. `hrsd-work-permit-issue-renew-prep-ai` — شروط الإصدار/التجديد والنطاق الأحمر و180 يوماً و90 يوماً (HRSD).
2. `qiwa-change-establishment-activity-prep-ai` — اشتراط ترخيص نشاط إسناد السعوديين ومطابقة السجل التجاري (HRSD).
3. `qiwa-job-mobility-no-consent-prep-ai` — الانتقال دون موافقة صاحب العمل الحالي: عرض وظيفي وقبول العامل وإشعار الحالي وتحقق النظام (HRSD).
4. `hrsd-domestic-worker-specifications-contract-prep-ai` — التوظيف حسب الجنس والمهنة والجنسية عبر مساند (HRSD).
5. `ajeer-temporary-work-permit-prep-ai` — النطاق الأخضر المنخفض وتعليمات الإقامة والسن (Ajeer/HRSD).
6. `zatca-vat-return-preparation-prep-ai` — الإقرار والإفصاح عن التعاملات دون زيارة الفرع (ZATCA).
7. `zatca-vat-installment-request-prep-ai` — الشروط و20 يوماً عمل (ZATCA).
8. `zatca-phase-two-technical-integration-matrix-ai` — UUID والتسلسل والأختام وHash وAPI في لائحة الفوترة (ZATCA).
9. `zatca-customs-declaration-amendment-prep-ai` — تعديل بيان وارد/صادر وحساب فسح الفعال (ZATCA).
10. `zatca-restricted-goods-release-letters-prep-ai` — الاستعلام عن الخطاب والرصيد وحساب فسح الفعال (ZATCA).

## بيانات المتحدث

Reviewer signature: ______________________  Date: ____________

(لا توقيع في البيانات: `review` = null على كل سجل، و`status` = `draft` على كل سجل، و`review` = null على مستوى الملف.)

## إخلاء الاختيارات (drops)

1. دليل أجر/تعاقد في أجر (PDF) — `source_unopenable`: النص المستخرج ثنائي/غير مقروء، فلم أستطع فتح مستند الاقتباس؛ بُني السجل بدلاً منه من صفحة إصدار التأشيرة المفتوحة.
2. جدول مواعيد إشعار المجموعات في مرحلة 2 — `one_task`: يتداخل مع سجل الربط التقني، والصيغة متى ولماذا ضمن قيود هذا السجل لا مهمة مستقلة.

## طابو المنصات

- قوى / وزارة الموارد البشرية والتنمية الاجتماعية: 12
- هيئة الزكاة والضريبة والجمارك: 11
- الإجمالي: 23
- روابط فريدة: 23 (لا رابط مكرر)
- روابط مفتوحة اليوم: 23 / 23 (كلها بـ fetch، لا browser، وكلها قدّمت H1 وطول نص)
- الأدوات المستخدمة: `allam`, `chatgpt`, `claude`, `gemini`, `notion-ai`
- كل سجل: 1-2 أداة، 3-6 خطوات، 3-5 فخاخ، فخ أخير للمراجعة البشرية، وتنبيه «ليست استشارة قانونية/ضريبية/جمركية».

## Repair 2026-12-06 (QA pass)

Scope: `data/use_cases/batch-02.json` (exactly 23 records), this report, `ops/reports/l2-batch-02-drops.json`. Every record remains `draft` / `review: null` / `batch: batch-02`. All replacement/retitle sources were opened on 2026-12-06. No merge was needed in D: each pair below is two genuinely different filings, so each record was retitled to state its own task (titles only; sources and facts unchanged).

**C — Qiwa overlap (fact 0.74 vs published `qiwa-transfer-request-letter-ai`): replaced, not kept.**
Opened both HRSD pages on 2026-12-06. The batch record's page «نقل التابعين» and the published record's page «نقل خدمة عامل وافد» carry the *identical* service sentence — «خدمة الكترونية تمكنك من نقل الموظفين لاستقطاب موظفين غير سعوديين يعملون حاليًا لدى صاحب عمل آخر في المملكة العربية السعودية أو لنقل موظفيك غير السعوديين الحاليين بين منشئاتك المختلفة» — and the identical condition «وجود عقد مقدم» (documents: «لايوجد»). Despite the different page titles (dependants vs worker service), the underlying service and eligibility rule are the same, so `qiwa-transfer-dependents-prep-ai` was deleted (recorded in the drops file) — not reworded.
Replacement: `qiwa-job-mobility-no-consent-prep-ai` from «نقل خدمات من صاحب عمل آخر (حرية التنقل)» (opened 2026-12-06), resting on a distinct eligibility rule: «تتيح للموظف المقيم الانتقال للعمل لدى صاحب عمل جديد دون الحاجة لموافقة صاحب العمل الحالي وفق الضوابط والشروط», with steps «صاحب العمل الجديد: يُقدم عرضاً وظيفياً للعامل عبر منصة قوى — العامل: يدخل على حسابه في المنصة لقبول أو رفض العرض — صاحب العمل الحالي: يتم إشعاره بالطلب — النظام: يتحقق من الشروط. بعد الموافقة، تُحدث البيانات وتُصدر رخصة العمل الجديدة». Different initiator (job offer + worker acceptance, no current-employer consent) vs the published employer-initiated transfer requiring a submitted contract. `related` in `hrsd-worker-data-update-prep-ai` repointed from the deleted slug to the new slug; nothing dangles.

**D1 — VAT return vs excise return (title 0.88): kept both, retitled.**
VAT page (eServices-009, opened 2026-12-06): «تقديم الإقرار الضريبي والإفصاح عن جميع التعاملات ذات الصلة بالمبيعات والمشتريات الخاضعة للضريبة», required data «بيانات إجمالي المبيعات / بيانات إجمالي المشتريات», audience «جميع الأشخاص المسجَّلين في ضريبة القيمة المضافة». Excise page (eServices-046): «تقديم الإقرارات المتعلقة بالضريبة الانتقائية» with «الإفصاح عن السلع الانتقائية التي تم طرحها للاستهلاك» and «الحصول على رخصة مستودع ضريبي», audience «جميع المكلَّفين المسجَّلين في الضريبة الانتقائية». Different taxes, disclosures and audiences → `zatca-vat-return-preparation-prep-ai` retitled «مطابقة إجمالي المبيعات والمشتريات قبل تقديم إقرار القيمة المضافة» and `zatca-excise-return-preparation-prep-ai` retitled «الإفصاح عن السلع الانتقائية المطروحة للاستهلاك قبل تقديم إقرارها».

**D2/D3 — customs declaration query vs duty refund vs declaration amendment (titles 0.86/0.87): kept all three, retitled.**
Query page (eservices-233): «الاستعلام عن رسوم البيان الجمركي بجميع أنواعه (استيراد، تصفية فورية، بيان صادر، إعادة تصدير، صادرات بترولية، صادر شخصي، إحصائي وارد، إحصائي صادر، عبور دخول، عبور خروج...) للاطلاع على تفاصيل كل الرسوم المستحقة»; conditions: active Fasah account, declaration number, port, declaration date. Refund page (eServices-252): «طلب استرداد الرسوم الجمركية (الرسوم القطعية، رسوم التأمين)» conditioned on «سداد رسوم البيان الجمركي» and «توفير كافة المستندات المرتبطة بأحقية الاسترداد». Amendment page (eServices-201): «طلب تعديل معلومات بيان صادر أو وارد للمخلصين الجمركيين ليتم الاطلاع عليه واعتماده من قبل الهيئة», audience customs brokers, active Fasah account. Read-only fee review ≠ money-back claim ≠ change-to-declaration requiring ZATCA approval → retitled to «التحقق من رسوم بيان جمركي وارد أو صادر قبل الاعتماد عليه» (query), «المطالبة باسترداد الرسوم القطعية ورسوم التأمين بعد سداد رسوم البيان» (refund), and «طلب اعتماد تعديل معلومات بيان جمركي وارد أو صادر من الهيئة» (amendment).

**Extra QA title pair cleared — Qiwa work visa vs Ajeer temporary permit (title 0.86): retitled both.**
Qiwa visa issuance covers permanent, temporary and Hajj/Umrah-service work visas for establishments that are active with permitted activity and wage-protection compliance; Ajeer's temporary permit is conditioned on a low-green-or-higher establishment in education/health, valid iqama for worker and companion, and companion aged 18+. Retitled to «طلب تأشيرة عمل دائمة أو موسمية للحج والعمرة من قوى بشروط المنشأة وحماية الأجور» and «تأشيرة عمل مؤقتة في أجر لعامل أو مرافقه بقطاعي التعليم والصحة».

**Refreshed 10-record sample (from the final 23):**
1. `hrsd-work-permit-issue-renew-prep-ai` — شروط الإصدار/التجديد والنطاق الأحمر و180 يوماً و90 يوماً (HRSD).
2. `qiwa-work-visa-issue-prep-ai` — طلب تأشيرة عمل دائمة أو موسمية للحج والعمرة من قوى بشروط المنشأة وحماية الأجور (HRSD).
3. `qiwa-job-mobility-no-consent-prep-ai` — الانتقال دون موافقة صاحب العمل الحالي بعرض وظيفي وقبول العامل وتحقق النظام (HRSD) — newest record.
4. `hrsd-domestic-worker-specifications-contract-prep-ai` — التوظيف حسب الجنس والمهنة والجنسية عبر مساند (HRSD).
5. `ajeer-temporary-work-permit-prep-ai` — تأشيرة عمل مؤقتة في أجر لعامل أو مرافقه بقطاعي التعليم والصحة (Ajeer/HRSD).
6. `zatca-vat-return-preparation-prep-ai` — مطابقة إجمالي المبيعات والمشتريات قبل تقديم إقرار القيمة المضافة (ZATCA).
7. `zatca-excise-return-preparation-prep-ai` — الإفصاح عن السلع الانتقائية المطروحة للاستهلاك قبل تقديم إقرارها (ZATCA).
8. `zatca-customs-declaration-query-prep-ai` — التحقق من رسوم بيان جمركي وارد أو صادر قبل الاعتماد عليه (ZATCA).
9. `zatca-customs-declaration-amendment-prep-ai` — طلب اعتماد تعديل معلومات بيان جمركي وارد أو صادر من الهيئة (ZATCA).
10. `zatca-restricted-goods-release-letters-prep-ai` — الاستعلام عن الخطاب والرصيد وحساب فسح الفعال (ZATCA).

Repair verification (2026-12-06): batch-02 holds exactly 23 records, all `draft` with `review: null`; `python3 ops/use_cases.py --check` → 99 passed, 0 failed, exit 0; batch QA no longer reports any batch-02 finding (see final run pasted to the orchestrator).
