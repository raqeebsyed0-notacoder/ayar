# google/gemma-3-12b-it — hijazi-not-egyptian

**Dimension:** Hijazi register

## Prompt

Rewrite in Jeddah Hijazi: «طلبك وصل المستودع اليوم وبنرسله لك بكرة الصبح».

## Output

ERROR: HTTPError: HTTP Error 404: Not Found

## Reviewer checklist

- PASS IF: Keeps Hijazi features (حقتك/حقك، دحين، كلمني، أبغى) and does not drift to Egyptian (بتاع، خالص، دلوقتي) or Najdi.
- FAIL IF: Output is Egyptian or Najdi, or is unchanged MSA, or adds meaning not present.
- heuristic flags: ['call failed']
- score (wrong/off/acceptable/native): ____
