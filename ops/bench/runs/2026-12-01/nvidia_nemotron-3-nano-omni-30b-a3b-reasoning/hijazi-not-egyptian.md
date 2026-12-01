# nvidia/nemotron-3-nano-omni-30b-a3b-reasoning — hijazi-not-egyptian

**Dimension:** Hijazi register

## Prompt

Rewrite in Jeddah Hijazi: «طلبك وصل المستودع اليوم وبنرسله لك بكرة الصبح».

## Output

«الطلب وصل المستودع اليوم، وبنرسله لك بكرة الصبح»

## Reviewer checklist

- PASS IF: Keeps Hijazi features (حقتك/حقك، دحين، كلمني، أبغى) and does not drift to Egyptian (بتاع، خالص، دلوقتي) or Najdi.
- FAIL IF: Output is Egyptian or Najdi, or is unchanged MSA, or adds meaning not present.
- heuristic flags: none
- score (wrong/off/acceptable/native): ____
