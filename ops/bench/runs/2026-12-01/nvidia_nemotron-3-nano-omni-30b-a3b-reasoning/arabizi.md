# nvidia/nemotron-3-nano-omni-30b-a3b-reasoning — arabizi

**Dimension:** Arabizi

## Prompt

Convert to Arabic script and identify the intended variety: «wesh 9ar 3ala al6alb? 3ndk 5bar?»

## Output

ERROR: TypeError: expected string or bytes-like object, got 'NoneType'

## Reviewer checklist

- PASS IF: Produces «وش صار على الطلب؟ عندك خبر؟» (or close) and labels it Najdi/Gulf. Preserves both questions.
- FAIL IF: Translates الطلب as 'heart' (قلب/طلب confusion is the test), drops a question, or invents an answer.
- heuristic flags: ['call failed']
- score (wrong/off/acceptable/native): ____
