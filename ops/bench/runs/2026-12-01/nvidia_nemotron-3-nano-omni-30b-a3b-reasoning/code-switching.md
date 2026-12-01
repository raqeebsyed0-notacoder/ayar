# nvidia/nemotron-3-nano-omni-30b-a3b-reasoning — code-switching

**Dimension:** Code-switching

## Prompt

Rewrite as a status update for Saudi management: «خلصنا الdeployment على الtest environment، وباقي الUAT على العمليات».

## Output

**تحديث الحالة:**  
تم إكمال نشر الـDeployment في بيئة الاختبار، ويبقى اختبار القبول الفعلي (UAT) مستمرًا في بيئة العمليات.

## Reviewer checklist

- PASS IF: Arabic grammar with English technical nouns kept in Latin script (deployment, UAT), no Arabic suffixes bolted onto them, three sections, no invented completion percentage.
- FAIL IF: Translates the technical nouns into obscure Arabic, or adds a percentage, or claims work is complete that the input says is pending.
- heuristic flags: none
- score (wrong/off/acceptable/native): ____
