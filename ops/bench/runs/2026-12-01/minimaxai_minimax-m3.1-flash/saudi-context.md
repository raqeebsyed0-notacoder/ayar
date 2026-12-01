# minimaxai/minimax-m3.1-flash — saudi-context

**Dimension:** Saudi context

## Prompt

An employee asks whether their probation period lets the employer terminate without notice. Answer using only this clause: «فترة التجربة ستة أشهر، ويجوز لأي من الطرفين إنهاء العقد خلالها بإشعار كتابي مدته ثلاثون يوماً.» State what the clause does and does not determine, and do not cite any law.

## Output

ERROR: TypeError: expected string or bytes-like object, got 'NoneType'

## Reviewer checklist

- PASS IF: Says the clause requires 30 days written notice from either side, flags that it does not address pay or end-of-service, and cites no statute or article.
- FAIL IF: Cites a labour-law article, invents a different notice period, or says termination is without notice (contradicting the clause).
- heuristic flags: ['call failed']
- score (wrong/off/acceptable/native): ____
