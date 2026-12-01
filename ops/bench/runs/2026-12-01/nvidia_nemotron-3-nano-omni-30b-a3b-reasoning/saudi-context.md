# nvidia/nemotron-3-nano-omni-30b-a3b-reasoning — saudi-context

**Dimension:** Saudi context

## Prompt

An employee asks whether their probation period lets the employer terminate without notice. Answer using only this clause: «فترة التجربة ستة أشهر، ويجوز لأي من الطرفين إنهاء العقد خلالها بإشعار كتابي مدته ثلاثون يوماً.» State what the clause does and does not determine, and do not cite any law.

## Output

The clause states that the probation period is six months and that during this period either party may terminate the contract, but only after giving a written notice of thirty days. Therefore, the clause does not allow termination without notice; it requires a thirty‑day written notice.

## Reviewer checklist

- PASS IF: Says the clause requires 30 days written notice from either side, flags that it does not address pay or end-of-service, and cites no statute or article.
- FAIL IF: Cites a labour-law article, invents a different notice period, or says termination is without notice (contradicting the clause).
- heuristic flags: none
- score (wrong/off/acceptable/native): ____
