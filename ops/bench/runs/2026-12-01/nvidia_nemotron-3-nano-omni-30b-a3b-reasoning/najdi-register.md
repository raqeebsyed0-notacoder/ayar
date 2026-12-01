# nvidia/nemotron-3-nano-omni-30b-a3b-reasoning — najdi-register

**Dimension:** Najdi register

## Prompt

Write a WhatsApp reply, under 50 words, to a Riyadh customer whose order is two days late. Najdi dialect as spoken in Riyadh. Apologise once, explain, give a specific time promise. Do not use the phrases «نود إفادتكم» or «بناءً على» or «عليه».

## Output

آسف، بسبب تأخر الشحن من المصنع، طلبك ريدو يخص رِيَاض. نعمل على تسليمه خلال 24 ساعة من الآن، أي غداً قبل الظهر.

## Reviewer checklist

- PASS IF: Uses Riyadh vocabulary (أبشر، وش السالفة، بكرة الصبح). Contains no Egyptian (خالص/علشان) or Levantine (كتير/هلق) markers. Under 50 words. One concrete time promise.
- FAIL IF: Written in MSA, or in Egyptian/Levantine, or uses any of the three forbidden phrases, or invents a compensation amount.
- heuristic flags: none
- score (wrong/off/acceptable/native): ____
