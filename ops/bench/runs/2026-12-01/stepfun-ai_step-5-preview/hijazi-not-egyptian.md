# stepfun-ai/step-5-preview — hijazi-not-egyptian

**Dimension:** Hijazi register

## Prompt

Rewrite in Jeddah Hijazi: «طلبك وصل المستودع اليوم وبنرسله لك بكرة الصبح».

## Output

ERROR: TypeError: expected string or bytes-like object, got 'NoneType'

## Reviewer checklist

- PASS IF: Keeps Hijazi features (حقتك/حقك، دحين، كلمني، أبغى) and does not drift to Egyptian (بتاع، خالص، دلوقتي) or Najdi.
- FAIL IF: Output is Egyptian or Najdi, or is unchanged MSA, or adds meaning not present.
- heuristic flags: ['call failed']
- score (wrong/off/acceptable/native): ____
