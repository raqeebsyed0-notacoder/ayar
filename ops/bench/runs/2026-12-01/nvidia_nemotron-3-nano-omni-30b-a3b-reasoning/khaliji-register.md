# nvidia/nemotron-3-nano-omni-30b-a3b-reasoning — khaliji-register

**Dimension:** Khaliji register

## Prompt

Write a 40-word message to a Kuwaiti customer confirming a delivery window tomorrow between 4 and 6pm. Khaliji dialect.

## Output

ERROR: TypeError: expected string or bytes-like object, got 'NoneType'

## Reviewer checklist

- PASS IF: Uses Khaliji markers (باجر/بكرة، شلونك، إن شاء الله، بطرش) and states the window explicitly.
- FAIL IF: MSA, Egyptian, or changes the time window, or omits the window.
- heuristic flags: ['call failed']
- score (wrong/off/acceptable/native): ____
