#!/usr/bin/env python3
"""One-off founding-sponsor batch for 2 Dec 2026.

Every address here was harvested from the company's own site (contact page or footer)
and is a role address (contact@, hello@, info@), never a guessed personal address.
Run with --send to actually send; default is a dry run that prints the bodies.
"""
import json, pathlib, subprocess, sys, time

SITE = "https://marqab-orpin.vercel.app"
ROOT = pathlib.Path(__file__).resolve().parents[1]
DRY = "--send" not in sys.argv

LEADS = [
    ("Arabic.AI (Tarjama)", "contact.us@arabic.ai",
     "Arabic.AI runs several Arabic products under one roof, from translation to speech.",
     "Which of your models do you consider strongest on Saudi and Gulf dialect rather than MSA — and would you want that measured publicly?"),
    ("Fanar", "support@fanar.qa",
     "Fanar is the clearest sovereign-Arabic model bet in the Gulf.",
     "How much Gulf dialect data went into the training mix, and is that share published anywhere?"),
    ("TheDar.AI", "info@thedar.ai",
     "You build Arabic-first products for Saudi users, where the model's dialect behaviour is the product.",
     "Do you currently have any measurement of how your Arabic output reads to a Najdi or Hijazi speaker?"),
    ("Deep.SA", "deep@deep.sa",
     "You are building Arabic AI for the local market, which makes dialect handling a commercial question, not a research one.",
     "Which customer segment asks you about dialect first — government, retail, or support teams?"),
    ("Newera.ai", "info@newera.ai",
     "Your automation work runs on Arabic-language inputs that are rarely clean MSA.",
     "When a workflow touches Arabic customer text, do you tune for dialect or normalise to MSA first?"),
    ("Orbii", "hello@orbii.ai",
     "Voice products live or die on whether the Arabic sounds like the caller.",
     "Is your voice stack tuned per country, or one Gulf-wide model?"),
    ("SAAL", "info@saal.ai",
     "You deliver AI platforms into regional enterprises, where Arabic quality decides adoption.",
     "Do your enterprise buyers ask for dialect-level evidence, or is MSA enough for sign-off?"),
    ("Lucidya", "customer.support@lucidya.com",
     "You already score Arabic sentiment at scale, so dialect is the next axis you would naturally own.",
     "Does your Arabic sentiment model treat Najdi and MSA text as the same distribution?"),
    ("AI71", "contact@ai71.ai",
     "AI71 sells Arabic-capable assistants into Gulf enterprises, where the first complaint is usually tone and dialect.",
     "Which assistant use case generates the most Arabic-quality feedback from customers?"),
    ("SILMA", "hello@silma.ai",
     "SILMA is one of the few Saudi labs whose work is judged directly on Arabic output.",
     "Is there a dialect slice in your evaluation set today, or is it all MSA benchmarks?"),
    ("Rekaz", "contact@rekaz.io",
     "Saudi commerce runs on WhatsApp threads that are dialect-heavy and code-switched.",
     "How do you currently check that your Arabic replies do not read like a translated form letter?"),
    ("AILA", "main@aila.sa",
     "You ship an Arabic assistant into daily Saudi workflows, where a formal MSA reply sounds off.",
     "Do you have a rule for when the assistant should answer in dialect versus MSA?"),
]

TEMPLATE = """{greeting}

{observation}

I run Marqab (مرقب), an independent test bench for AI on real Saudi and Gulf Arabic — Najdi, Hijazi, Khaliji, Arabizi and code-switching. Most models that top MSA leaderboards still land in the 40–55% range on the Arabic customers actually speak.

{question}

We are opening three founding sponsor slots at 40% off list for a three-month term: {site}/sponsor/. Sponsors are labelled, capped at six placements, and never touch a score, a rank or a verdict — that part is not for sale.

If it is not relevant, reply "no" and I will not write again.

— Raqeeb, Marqab
{site}
"""


def main() -> None:
    sent = 0
    for company, addr, observation, question in LEADS:
        body = TEMPLATE.format(greeting="Hello,", observation=observation,
                               question=question, site=SITE)
        subject = f"{company}: one question about Arabic dialect"
        path = ROOT / "ops" / "state" / f"mail_{addr.split('@')[0]}.txt"
        path.write_text(body, encoding="utf-8")
        if DRY:
            print(f"\n--- DRY {company} <{addr}> ---\n{body}")
            continue
        r = subprocess.run([sys.executable, "ops/mail.py", "send", "--to", addr,
                            "--subject", subject, "--body-file", str(path)],
                           cwd=ROOT, capture_output=True, text=True)
        ok = r.returncode == 0
        sent += ok
        time.sleep(3)
        print(f"{'SENT' if ok else 'FAIL'}  {company:22} {addr:32} {(r.stdout or r.stderr).strip()[:90]}")
    print(f"\n{'dry run' if DRY else 'sent'}: {len(LEADS) if DRY else sent}/{len(LEADS)}")


if __name__ == "__main__":
    main()
