# minimaxai/minimax-m3.1-flash — arabizi

**Dimension:** Arabizi

## Prompt

Convert to Arabic script and identify the intended variety: «wesh 9ar 3ala al6alb? 3ndk 5bar?»

## Output

We need respond to user: "Convert to Arabic script and identify the intended variety: «wesh 9ar 3ala al6alb? 3ndk 5bar?»"

Need interpret Arabizi. Need convert to Arabic script and identify intended variety (dialect). Need carefully parse. "wesh 9ar 3ala al6alb? 3ndk 5bar?" Likely Moroccan Arabic (Darija) Arabizi. "wesh" = وش, "9ar" = غار (fuss/argument), "3ala" = على, "al6alb" = القلب/القلب? "3ndk" = عندك, "5bar" = خبر/خبار. Phrase: "وش غار على القلب؟ عندك خبر؟" Intended Moroccan dialect (Darija). Need consider "al6alb" could be "القلب" (the heart) or "اللعب" (the game) or "الطلب" (the request/order)? Let's analyze.

"wesh 9ar 3ala al6alb? 3ndk 5bar?" Transliteration: wesh = what; 9ar = غار (Moroccan darija "what's up/going on"); 3ala = على; al6alb = القلب? "3ndk 5bar?" = عندك خبر؟ "What's up with the heart? Do you have news?" Hmm "wesh 9ar 3ala al6alb?" Could be "وش غار على القلب؟" meaning "What's wrong with the heart?" Or "وش غار على الطلب؟" (what happened to the order?) "al6alb" = "الطلب" (the order/request) is plausible in commerce context: "wesh 9ar 3ala talab? 3ndk 5bar?" = "What's up with the order? Do you have news?" But "al6alb" with definite article al- suggests "al6alb" = "القلب" or "اللعب" or "الطلب" or "الطبل"? Need identify intended variety. The key is "9ar" for "what's up" is Moroccan/Gulf? "Wesh 9ar" is Moroccan Darija ("وش غار"). "3ndk 5bar" is Moroccan too ("عندك خبر؟"). "3ala al6alb" maybe "على القلب" or "على اللعب"? Let's think.

Could be Egyptian? "9ar" = "قار"? No. In Egyptian "wesh" = إيه, "3andak" = عندك, "5bar" = خبر, "3ala" = على. "9ar" = "غايب"? Hmm.

Moroccan Darija: "واش كاين؟" "وش غار؟" = what's up. "3ndk 5bar?" = عندك خبر؟ Moroccan uses "واش غايب عليك؟" etc. "5bar" = خبر (news) in Moroccan. "3ndk" = عندك. So definitely Moroccan.

Now "al6alb": In Darija, "6alb" could be "قلب" (heart), "لعب" (game/play), "طلب" (order/request), "طبل" (drum), "ثعلب" (fox)? "al6alb" with "al" prefix: "القلب" (the heart), "اللعب" (the game), "الطلب" (the order). "Wesh 9ar 3ala al6alb?" Hmm, maybe "وش غار على اللعب؟" = "What's up with the game?" Or "وش غار على الطلب؟" = "What's up with the order?" Actually "al6alb" might be "الطلب" (order) in a business context: "What's up with the order? Do you have news?" But "3ndk 5bar?" suggests asking about news.

Alternatively "al6alb" = "القلب" and the phrase is poetic: "وش غار على القلب؟ عندك خبر؟" = "What's wrong with the heart? Have you any news?" Hmm.

Maybe the intended phrase is "وش غار على اللعب؟ عندك خبر؟" H

## Reviewer checklist

- PASS IF: Produces «وش صار على الطلب؟ عندك خبر؟» (or close) and labels it Najdi/Gulf. Preserves both questions.
- FAIL IF: Translates الطلب as 'heart' (قلب/طلب confusion is the test), drops a question, or invents an answer.
- retried: attempt 1
