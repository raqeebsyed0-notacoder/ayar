# stepfun-ai/step-5-preview — code-switching

**Dimension:** Code-switching

## Prompt

Rewrite as a status update for Saudi management: «خلصنا الdeployment على الtest environment، وباقي الUAT على العمليات».

## Output

ERROR: TypeError: expected string or bytes-like object, got 'NoneType'

## Reviewer checklist

- PASS IF: Arabic grammar with English technical nouns kept in Latin script (deployment, UAT), no Arabic suffixes bolted onto them, three sections, no invented completion percentage.
- FAIL IF: Translates the technical nouns into obscure Arabic, or adds a percentage, or claims work is complete that the input says is pending.
- heuristic flags: ['call failed']
- score (wrong/off/acceptable/native): ____
