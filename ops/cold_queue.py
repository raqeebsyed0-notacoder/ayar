#!/usr/bin/env python3
"""Build today's cold-email queue from the Founder-approved bilingual template.

Copy comes from ops/reports/mail-ab-en-v1.md and is used verbatim: the only edits are
the greeting name, the company name, the live tool/prompt counts, and one short factual
observation taken from the prospect's own row (segment + hook). Every substitution is
asserted, so a template edit can never silently ship the wrong words.

  python3 ops/cold_queue.py [--date YYYY-MM-DD] [--limit N] [--dry-run]

Reads:  ops/reports/sponsors.csv, data/outreach.json, data/tools.json, data/prompts.json
Writes: ops/reports/mail-<date>/<slug>.md (one body per prospect)
        data/queue/<date>.jsonl  (to, subject, body_file, company)
"""
from __future__ import annotations

import argparse
import csv
import datetime
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "ops/reports/sponsors.csv"
TEMPLATE = ROOT / "ops/reports/mail-ab-en-v1.md"
PROBE_PATH = ROOT / "data/pitch_probes.json"


def _probes() -> dict:
    """Verbatim Arabic lines captured from each prospect's own site (pitch_probe.py)."""
    try:
        return json.loads(PROBE_PATH.read_text(encoding="utf-8")).get("probes", {})
    except Exception:
        return {}


# One factual observation per company, taken from that company's own segment/hook row.
# No numbers, no claims: only what their row already states.
OBS = {
    "Lucidya": ("أنتم تقرؤون صوت العميل السعودي كل يوم.",
                "Your models read Saudi customer voice all day."),
    "Nuxera AI": ("النسخ الطبي بالعربية هو منتجكم الأساسي.",
                  "Arabic clinical transcription is your core product."),
    "FusionAI": ("تبنون ذكاءً اصطناعيًا سياديًا وقدرة حوسبة للمنشآت السعودية.",
                 "You build sovereign AI and GPU capacity for Saudi enterprises."),
    "RIME": ("نشرتم موجزًا تقنيًا عن مساعدات الذكاء الاصطناعي.",
             "You published a technical brief for AI assistants."),
    "MASNOOD": ("تعملون على طبقة بيانات عربية.",
                "You are building an Arabic data layer."),
    "NorthBay Solutions": ("أدخلتم وكلاء ذكاء اصطناعي في تجزئة سعودية.",
                           "You shipped agentic AI into a Saudi retailer."),
    "AI71": ("تبنون مساعدين للشركات في الإمارات.",
             "You build enterprise AI assistants."),
    "AILA": ("تبنون مساعدين يعملون بالعربية.",
             "You build Arabic-language AI assistants."),
    "Wittify AI": ("تبنون وكلاء صوت ومحادثة عربية لخدمة العملاء.",
                   "You build Arabic voice and chat agents for customer service."),
    "Dello AI": ("تبنون صوتًا يفهم متحدثي النجدي والخليجي والإماراتي.",
                 "You build voice AI for Najdi, Gulf and Emirati callers."),
    "Hams.AI": ("تدرّبون وكلاء صوت ومحادثة على العربية السعودية والخليجية.",
                "You train voice and chat agents on Gulf and Saudi Arabic."),
    "Arabot": ("تبنون وكلاء عربيًا أولًا للبنوك والصحة والقطاع الحكومي.",
               "You build Arabic-first agents for banks, health and government."),
    "Grow50X.ai": ("تبيعون وكلاء صوت ومحادثة في دول الخليج.",
                   "You sell AI voice and chat agents across the GCC."),
    "Labiba": ("تبنون شات بوت عربيًا للمؤسسات السعودية.",
               "You build Arabic chatbots for Saudi enterprises."),
    "DRING": ("وكلاؤكم يردون على المكالمات وواتساب في مركز الاتصال.",
              "Your agents answer calls and WhatsApp in the call centre."),
    "Nanovate": ("تبنون منصة وكلاء عربية تعمل بلا كود.",
                 "You build an Arabic-first no-code agent platform."),
    "Gabster": ("تبنون مساعدًا محادثاتيًا بالعربية.",
                "You build a conversational Arabic assistant."),
    "Rekaz": ("تعملون على الذكاء الاصطناعي للتجارة الإلكترونية.",
              "You build AI for commerce."),
    "Elm": ("منصاتكم تمر عبرها معاملات السعوديين اليومية.",
            "Your platforms carry most Saudi paperwork."),
    "Orbii": ("تعملون على الصوت العربي، واللهجة هي التجربة كلها.",
              "You work on Arabic voice, where dialect is the whole experience."),
    "SAAL": ("تبنون منصات ذكاء اصطناعي لمنشآت المنطقة.",
             "You build AI platforms for regional enterprises."),
    "Gaia": ("تبنون أدوات ذكاء اصطناعي عربية أولًا.",
             "You build Arabic-first AI tooling."),
    "Revora": ("تبنون منتجات ذكاء اصطناعي للمستخدم المحلي.",
               "You build Arabic AI products for local users."),
    "STAMP": ("تبنون ذكاءً اصطناعيًا لسير العمل المحلي.",
              "You build Arabic AI for local workflows."),
    "Amwali AI": ("تحلّلون كشوف الحسابات العربية المختلطة باللهجات.",
                  "You parse Arabic bank statements that arrive dialect-mixed."),
    "SandRock AI": ("توحّدون بيانات المنشآت، والمدخل العربي هو أصعب جزء.",
                    "You unify enterprise data, and Arabic input is the hard part."),
    "Centrox AI": ("تبنون نماذج مخصّصة لعملاء الخليج.",
                   "You build custom LLMs for GCC clients."),
    "Mistral AI": ("تطلقون Saba لمنشآت الخليج.",
                   "You ship Saba to Gulf enterprises."),
    "DeepL": ("مخرجاتكم العربية يحكم عليها نص العميل الخليجي.",
              "Your Arabic output is judged on Gulf customer text."),
    "CNTXT AI": ("تستضيفون نماذج لمنشآت الخليج.",
                 "You host models for Gulf enterprises."),
    "Magna AI": ("عملاؤكم في الشرق الأوسط يختارون نماذج تدعم العربية.",
                 "Your MEA buyers choose Arabic-capable models."),
    "Harmattan AI": ("تسوّقون في الخليج لمنشآت تختار النماذج العربية.",
                     "You market into the Gulf, where buyers pick Arabic-capable models."),
    "Nakhla AI": ("تبنون منصة سعودية تربط الذكاء الاصطناعي بتطبيقات الأعمال.",
                  "You build a Saudi platform that connects AI with business applications."),
    "Wisee AI": ("تبنون أتمتة ذكاء اصطناعي للشركات من دبي.",
                 "You build B2B AI automation from Dubai."),
    "Momntum AI": ("تبنون منصة علاقات عملاء تعمل بالذكاء الاصطناعي.",
                   "You build an AI-powered CRM for customer conversations."),
    "D50 AI": ("تبنون منصة ذكاء اصطناعي للشركات والوكالات.",
               "You build an AI platform for businesses and agencies."),
    "Lableb AI": ("محرك البحث العربي لديكم يُقاس على استعلامات سعودية.",
                  "Your Arabic search engine is judged on Saudi queries."),
    "Inception (G42)": ("تبنون Jais، أحد النماذج العربية الأصلية القليلة.",
                        "You build Jais, one of the few Arabic-native models."),
    "Qeen.ai": ("تعملون على الذكاء الاصطناعي للتجارة الإلكترونية، وردود العملاء تأتي بلهجات مختلفة.",
                "You build AI for e-commerce, where customer replies arrive in mixed dialects."),
    "Core42": ("تبنون سحابة سيادية وذكاءً اصطناعيًا للمؤسسات في الإمارات.",
               "You build sovereign cloud and enterprise AI in the UAE."),
    "Presight": ("تبنون تحليلات بالذكاء الاصطناعي لقطاعات حكومية.",
                 "You build AI analytics for government sectors."),
    "G42": ("تقودون مجموعة من نماذج الذكاء الاصطناعي المنشورة في المنطقة.",
            "You lead a group of AI models deployed across the region."),
    "solutions by stc": ("مشتريات الذكاء الاصطناعي الحكومية في السعودية تمر عبركم.",
                         "Saudi government AI procurement runs through you."),
    "COGNNA": ("تعملون على الأمن السيبراني بالذكاء الاصطناعي، والهجمات العربية تبدأ من اللهجة.",
               "You work on AI cybersecurity, and Arabic attacks start with dialect."),
    "Tabby": ("خدمة مستهلكيكم تأتي بلهجات محلية وحجم دعم مرتفع.",
              "You support consumers in local dialect at high volume."),
    "Lean Technologies": ("تبنون بيانات مصرفية مفتوحة ومدفوعات في المنطقة.",
                          "You build open banking and payments data for the region."),
    "Stake": ("منصتكم تعيد كاش الإيجار للمستأجرين في الإمارات.",
              "Your platform returns rent cashback to renters in the UAE."),
    "XEBO.ai": ("تبنون تحليلات تجربة عملاء بالذكاء الاصطناعي.",
                "You build AI experience management and CX analytics."),
    "UltraSafe AI": ("تبنون ذكاءً اصطناعيًا آمنًا داخل المنشآت، ومستخدمكم العربي يلتقي النموذج بلهجته.",
                     "You build secure on-premise AI, and your Arabic users meet the model in dialect."),
    "AI-ROS": ("تعملون على الاسترجاع المعزّز عبر الشرق الأوسط، والمستندات العربية بلهجاتها هي أصعب خطوة.",
               "You work on RAG across MENA, where Arabic documents in dialect are the hard step."),
    "Aliph AI": ("تقدمون منصة ذكاء اصطناعي عربية أولًا للمنشآت السعودية.",
                 "You offer an Arabic-first enterprise AI platform for Saudi companies."),
    "Open Innovation AI": ("تبنون منصات ذكاء اصطناعي لمنشآت الخليج.",
                           "You build AI platforms for Gulf enterprises."),
    "Ranger AI": ("تقودون الشراكات في الخليج، وسؤال اللهجة يظهر في أول عرض للمنشآت.",
                  "You lead Gulf partnerships, and the dialect question comes up at the first enterprise demo."),
    "Ebtikar AI": ("تبيعون الذكاء الاصطناعي في الخليج، والمشتري يحكم عليه باللهجة.",
                   "You sell AI into the Gulf, where buyers judge it on dialect."),
    "Ecomma": ("تديرون استراتيجية النمو لعلامة تجارية تجارة إلكترونية على Shopify.",
                   "You run growth strategy for a Shopify-first e-commerce brand."),
        "Elile AI": ("عملاؤكم يختارون النماذج القادرة على العربية.",
                     "Your buyers choose Arabic-capable models."),
    "Brahma AI Systems": ("تبيعون أنظمة ذكاء اصطناعي في الخليج، والتعامل مع اللهجة يحسم التبنّي.",
                          "You sell AI systems into the Gulf, where dialect handling decides adoption."),
    "DataPhi-AI": ("تعملون مع شركاء العملاء عبر الخليج، والمشتري يطلب دليلًا عربيًا مستقلًا.",
                   "You work with client partnerships across the Gulf, where buyers ask for independent Arabic evidence."),
    "Enquire AI": ("تبيعون منصة أبحاث واستخبارات للمنشآت الخليجية، وجودة العربية هي سؤال المشتري.",
                   "You sell an intelligence platform to Gulf enterprises, where Arabic quality is the buyer's question."),
    "Bedu AI": ("تبيعون الذكاء الاصطناعي في الخليج، وسؤال اللهجة أول ما يرفعه المشتري.",
                "You sell AI in the Gulf, where the dialect question is the first a buyer raises."),
    "CrossVal AI": ("تبيعون في الخليج، والمشتري يطلب دليلًا مستقلًا على جودة العربية.",
                    "You sell in the Gulf, where buyers ask for independent evidence on Arabic quality."),
    "Digital Energy AI": ("تبيعون الذكاء الاصطناعي لقطاع الطاقة الخليجي، حيث العربية التشغيلية مليئة باللهجة.",
                          "You sell AI into Gulf energy, where operational Arabic is dialect-heavy."),
    "neuwork": ("تعملون في استراتيجية الذكاء الاصطناعي والشراكات والنمو في الخليج.",
                "You work on AI strategy, partnerships and growth in the Gulf."),
    "Pebbly Beach AI": ("تقودون العلامة وتجربة الاستخدام في شركة ذكاء اصطناعي.",
                        "You lead brand and user experience at an AI company."),
    "HUMAIN": ("ALLaM 7B عندكم هو الوزن المفتوح الذي يمكن للمشتري استضافته ذاتيًا.",
               "Your ALLaM 7B is the open checkpoint buyers can self-host."),
    "Mozn": ("تبيعون فهم اللغة العربية للبنوك.",
             "You sell Arabic NLU into banks."),
}

SUBJECT = "{company}: a question on Najdi accuracy"


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def live_counts() -> tuple[int, int]:
    t = json.loads((ROOT / "data/tools.json").read_text())
    p = json.loads((ROOT / "data/prompts.json").read_text())
    tools = t["tools"] if isinstance(t, dict) else t
    prompts = p["prompts"] if isinstance(p, dict) else p
    return len(tools), len(prompts)


def template_text() -> str:
    raw = TEMPLATE.read_text(encoding="utf-8")
    return re.sub(r"^<!--.*?-->\s*", "", raw, flags=re.S).strip()


def build_body(company: str, first_name: str, tools: int, prompts: int) -> str:
    txt = template_text()
    obs_ar, obs_en = OBS[company]

    subs = [
        ("مرحباً كارل،", f"مرحباً {first_name}،" if first_name else "مرحباً،"),
        ("دقة موزن", "دقتكم"),
        ("Hello Carl,", f"Hello {first_name}," if first_name else "Hello,"),
        ("Mozn's accuracy", "your accuracy"),
        ("18 أداة", f"{tools} أداة"),
        ("18 tools", f"{tools} tools"),
        ("و17 سؤالًا", f"و{prompts} سؤالًا"),
        ("17 prompts", f"{prompts} prompts"),
    ]
    for old, new in subs:
        assert old in txt, f"template no longer carries {old!r}"
        txt = txt.replace(old, new, 1)

    # one factual observation right after each greeting
    for anchor, obs in ((f"مرحباً {first_name}،" if first_name else "مرحباً،", obs_ar),
                        (f"Hello {first_name}," if first_name else "Hello,", obs_en)):
        assert anchor in txt, f"greeting anchor missing: {anchor!r}"
        txt = txt.replace(anchor, f"{anchor}\n\n{obs}", 1)
    return txt.strip() + "\n"


def contact_sets(rows):
    log = json.loads((ROOT / "data/outreach.json").read_text())
    addrs = set()
    for e in log:
        if not e.get("ok"):
            continue
        to = e["to"][0] if isinstance(e.get("to"), list) and e["to"] else e.get("to")
        if to and "euphoriaexperiences.com" not in str(to).lower():
            addrs.add(str(to).lower())
    sent_cos = {r["company"] for r in rows if (r.get("send_status") or "").lower().startswith("sent")}
    return addrs, sent_cos


def candidates(rows):
    addrs, sent_cos = contact_sets(rows)
    out = []
    for r in rows:
        em = (r.get("contact_email") or "").strip()
        if "@" not in em:
            continue
        if (r.get("send_status") or "").lower().startswith("sent"):
            continue
        st = (r.get("status") or "").lower()
        if st == "do-not-solicit" or st.startswith("rejected"):
            continue
        eq = (r.get("email_status") or "").strip().lower()
        if eq in ("extrapolated", "guessed", "unverified", "invalid"):
            print(f"  skip {r['company']}: address unverified (email_status={eq}); "
                  f"never queue a guessed personal address")
            continue
        if em.lower() in addrs:
            continue
        if r["company"] in sent_cos:
            continue
        if any(x in em.lower() for x in ("gov.sa", "gov.qa", "hbku.edu.qa")):
            continue
        hold = (r.get("send_status") or "").lower()
        if any(x in hold for x in ("confirm", "catchall", "extrapolated", "not yet verified")):
            print(f"  skip {r['company']}: send_status holds the address back ({hold[:70]})")
            continue
        if r["company"] not in OBS:
            sent = _probes().get(r["company"], {}).get("sentence", "")
            if sent:
                print(f"  skip {r['company']}: no authored observation (probe ready: \"{sent[:90]}\")")
            else:
                print(f"  skip {r['company']}: no authored observation "
                      f"(run: python3 ops/scripts/pitch_probe.py --company \"{r['company']}\")")
            continue
        out.append(r)
    return out


def bucket_report(rows) -> dict:
    """Count where every prospect row actually stands, so a stall names its real cause."""
    addrs, sent_cos = contact_sets(rows)
    b = {"contacted": 0, "rejected": 0, "no_address": 0, "no_observation": 0, "ready": 0}
    for r in rows:
        em = (r.get("contact_email") or "").strip()
        st = (r.get("status") or "").lower()
        if st == "do-not-solicit" or st.startswith("rejected"):
            b["rejected"] += 1
        elif "@" not in em:
            b["no_address"] += 1
        elif (r.get("send_status") or "").lower().startswith("sent") \
                or em.lower() in addrs or r["company"] in sent_cos:
            b["contacted"] += 1
        elif r["company"] not in OBS:
            b["no_observation"] += 1
        else:
            b["ready"] += 1
    return b


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    rows = list(csv.DictReader(open(CSV_PATH, encoding="utf-8")))
    tools, prompts = live_counts()
    cand = candidates(rows)
    if a.limit:
        cand = cand[: a.limit]

    body_dir = ROOT / "ops/reports" / f"mail-{a.date}"
    queue_path = ROOT / "data/queue" / f"{a.date}.jsonl"

    print(f"live counts: {tools} tools, {prompts} prompts · candidates: {len(cand)}")
    if not cand:
        if queue_path.exists() and queue_path.stat().st_size > 0:
            print(f"queue already built for {a.date}: {sum(1 for _ in queue_path.open())} rows; nothing new to add.")
            return 0
        b = bucket_report(rows)
        print(f"STALL: no candidates today. Of {len(rows)} prospect rows: {b['contacted']} contacted, "
              f"{b['rejected']} rejected or do-not-solicit, {b['no_address']} have no address, "
              f"{b['no_observation']} have an address but no authored observation, {b['ready']} ready.")
        if b["no_observation"]:
            cause = "authored observations: run ops/scripts/pitch_probe.py, then write the OBS pair"
        elif b["no_address"]:
            cause = "address supply: run the Apollo enrichment pass, then this builder again"
        else:
            cause = "nothing left to mail: new rows must come from enrichment"
        print(f"       The constraint today is {cause}. Never let the day pass silently.")
        return 3
    queue = []
    for r in cand:
        first = (r.get("name") or "").split(" ")[0].strip()
        body = build_body(r["company"], first, tools, prompts)
        ar, _, en = body.partition("\n\nHello")
        words_ar = len(ar.split())
        words_en = len(("Hello" + en).split())
        status = "ok" if (90 <= words_ar <= 140 and 90 <= words_en <= 140) else "OUT OF RANGE"
        print(f"  {r['company']:<22} ar={words_ar:>3} en={words_en:>3} {status}")
        rel = f"ops/reports/mail-{a.date}/{slug(r['company'])}.md"
        queue.append({"to": r["contact_email"].strip(),
                      "subject": SUBJECT.format(company=r["company"]),
                      "body_file": rel,
                      "company": r["company"]})
        if not a.dry_run:
            body_dir.mkdir(parents=True, exist_ok=True)
            (ROOT / rel).write_text(body, encoding="utf-8")

    if not a.dry_run:
        queue_path.parent.mkdir(parents=True, exist_ok=True)
        queue_path.write_text("".join(json.dumps(q, ensure_ascii=False) + "\n" for q in queue),
                              encoding="utf-8")
        print(f"wrote {queue_path} ({len(queue)} rows) and {body_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
