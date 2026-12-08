#!/usr/bin/env python3
"""Search eval: top-1 hit rate on the 20 fixed queries in ops/search_queries.json.

Loads the built index (dist/api/search_index.json, written by site/build.py),
applies the SAME Arabic normalizer and scoring as site/static/search.js,
prints query -> expected -> top-1 -> hit/miss, and exits 0 only at >=16/20
(80%) top-1. Below that it exits 1 and reports the real score and failures;
failing queries are never deleted or rewritten to inflate the score (the
browse fallback to /tools/ stays in the header regardless).

Shared normalization (identical in search.js):
  lowercase Latin; strip tashkeel (U+064B-U+065F, U+0670, U+06D6-U+06ED) and
  tatweel (U+0640); unify أ إ آ ٱ -> ا; ة -> ه; ى -> ي; ؤ -> و; ئ -> ي;
  Arabic-Indic digits ٠-٩ (U+0660-U+0669) and ۰-۹ (U+06F0-U+06F9) -> 0-9;
  strip punctuation (anything not a Latin letter/digit, an Arabic letter, or
  whitespace becomes a space); collapse whitespace.

Shared scoring (identical in search.js):
  Tokenize the normalized text, drop the stopwords below, strip one
  leading conjunction/preposition clitic (و/ب/ل on tokens longer than
  3 chars), then repeatedly strip a leading "ال" while the token stays
  at least 3 chars, then strip one possessive/object pronoun suffix
  (ها/هم/هن/ني/نا/كم/كن/ي, keeping a stem of at least 3 chars; a single
  trailing ه is never stripped because ة normalizes to ه). Tokens that
  are alias keys (proper names) skip the pronoun strip. The cross-script
  alias map is applied at token level in both directions when tokenizing
  both the query and the documents: each token is expanded with its
  alias(es). Score sums over distinct expanded query tokens:
  idf(t) * field_weight * tf_saturate(count) per field, with
  idf(t) = log(1 + N/df(t)) (df over expanded document tokens), field
  weights title 8 / h1 5 / description 4 / body 0.6, and
  tf_saturate(count) = count/(count+1.2). If the query content tokens
  appear as a contiguous phrase in the title, +25; in the h1, +15. +6
  when the query's first intent token (ادوات/tools -> tools,
  نشرة/newsletter -> newsletter, وظائف/jobs -> careers, مدن/cities ->
  local, أدلة/guides -> guides, حالات/use -> use-cases) maps to the
  entry section. Ties break by shallower URL path, then shorter URL
  path, then title alphabetical. Zero-score entries are excluded.

Run: python3 ops/search_eval.py
"""
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "dist" / "api" / "search_index.json"
QUERIES = ROOT / "ops" / "search_queries.json"

# --- shared normalizer (mirror of normalizeArabic in site/static/search.js) ---
_TASHKEEL = "[" + "".join(
    chr(c) for c in list(range(0x064B, 0x0660)) + [0x0670] + list(range(0x06D6, 0x06EE)) + [0x0640]
) + "]"
_ALEF_VARIANTS = "[" + "".join(chr(c) for c in (0x0623, 0x0625, 0x0622, 0x0671)) + "]"
_ALLOWED = "[^a-z0-9" + "".join(
    chr(c) for c in list(range(0x0621, 0x064B)) + list(range(0x066E, 0x06D4))
    + list(range(0x06FA, 0x06FD)) + [0x06FF]
) + r"\s]"
_DIGITS = {}
for _base in (0x0660, 0x06F0):
    for _i in range(10):
        _DIGITS[_base + _i] = str(_i)


def normalize_arabic(s) -> str:
    out = str(s or "").lower()
    out = re.sub(_TASHKEEL, "", out)
    out = re.sub(_ALEF_VARIANTS, "ا", out)          # أ إ آ ٱ -> ا
    out = out.replace("ة", "ه")                      # ة -> ه
    out = out.replace("ى", "ي")                      # ى -> ي
    out = out.replace("ؤ", "و")                      # ؤ -> و
    out = out.replace("ئ", "ي")                      # ئ -> ي
    out = out.translate(_DIGITS)                     # ٠-٩ / ۰-۹ -> 0-9
    out = re.sub(_ALLOWED, " ", out)                 # strip punctuation
    return re.sub(r"\s+", " ", out).strip()


# [field key, field weight]
FIELDS = [
    ("title", 8),
    ("h1", 5),
    ("description", 4),
    ("body", 0.6),
]

# Stopwords, in post-normalization form (على -> علي, إلى -> الي,
# أن -> ان, أو -> او after normalize_arabic). Identical in search.js.
STOPWORDS = set(
    "من في علي عن الي هو هي مع كل وين ليش كيف ما لا ان هذا هذه ذلك التي الذي او و "
    "له لها به بها عليه فيه وش انا كم "
    "على إلى أن أو the a an of for to in and".split()
)

# Cross-script aliases at token level, both directions, in
# post-normalization form (آزور -> ازور, أوبن -> اوبن,
# أنثروبيك -> انثروبيك, إليفن -> اليفن, ترجمة -> ترجمه,
# نشرة -> نشره). Identical in search.js.
ALIASES = {
    "azure": ["ازور"], "ازور": ["azure"],
    "google": ["جوجل"], "جوجل": ["google"],
    "microsoft": ["مايكروسوفت"], "مايكروسوفت": ["microsoft"],
    "openai": ["اوبن"], "اوبن": ["openai"],
    "anthropic": ["انثروبيك"], "انثروبيك": ["anthropic"],
    "deepseek": ["ديب", "سيك"], "ديب": ["deepseek"], "سيك": ["deepseek"],
    "elevenlabs": ["اليفن"], "اليفن": ["elevenlabs"],
    "translate": ["ترجمه"], "ترجمه": ["translate"],
    "newsletter": ["نشره"], "نشره": ["newsletter"],
    "audio": ["صوت"], "صوت": ["audio"],
    "claude": ["كلود"], "كلود": ["claude"],
    "gemini": ["جيميناي"], "جيميناي": ["gemini"],
}

# Possessive/object pronoun suffixes stripped in content_tokens_of, in
# check order (longest first). Identical in search.js.
PRONOUN_SUFFIXES = ("ها", "هم", "هن", "ني", "نا", "كم", "كن", "ي")

# Intent token (post-normalization) -> section. Identical in search.js.
INTENT_SECTIONS = {
    "ادوات": "tools", "tools": "tools",
    "نشره": "newsletter", "newsletter": "newsletter",
    "وظايف": "careers", "jobs": "careers",
    "مدن": "local", "cities": "local",
    "ادله": "guides", "guides": "guides",
    "حالات": "use-cases", "use": "use-cases",
}


def content_tokens_of(normalized: str) -> list:
    """Content tokens of already-normalized text: drop stopwords; strip one
    leading و/ب/ل clitic (tokens longer than 3 chars); repeatedly strip a
    leading "ال" while at least 3 chars remain; strip one pronoun suffix
    (PRONOUN_SUFFIXES, stem >= 3 chars) unless the token is an alias key;
    drop stopwords again. Latin is already lowercased and digits kept by
    normalize_arabic."""
    out = []
    for tok in normalized.split():
        if tok in STOPWORDS:
            continue
        if len(tok) > 3 and tok[0] in "وبل":
            tok = tok[1:]
        while len(tok) >= 5 and tok.startswith("ال"):
            tok = tok[2:]
        if tok not in ALIASES:
            for suf in PRONOUN_SUFFIXES:
                if len(tok) - len(suf) >= 3 and tok.endswith(suf):
                    tok = tok[:-len(suf)]
                    break
        if not tok or tok in STOPWORDS:
            continue
        out.append(tok)
    return out


def expand_tokens(tokens: list) -> list:
    """Expand each token with its cross-script alias(es), in place order."""
    out = []
    for tok in tokens:
        out.append(tok)
        out.extend(ALIASES.get(tok, []))
    return out


def distinct_expanded(content_tokens: list) -> list:
    """Distinct expanded query tokens, first-occurrence order."""
    seen = set()
    out = []
    for tok in expand_tokens(content_tokens):
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
    return out


def _contains_phrase(haystack: list, needle: list) -> bool:
    if not needle or len(needle) > len(haystack):
        return False
    n = len(needle)
    return any(haystack[i:i + n] == needle for i in range(len(haystack) - n + 1))


def _intent_section(content_tokens: list):
    """The query's dominant intent section: section of the first content
    token that is an intent token, or None."""
    for tok in content_tokens:
        if tok in INTENT_SECTIONS:
            return INTENT_SECTIONS[tok]
    return None


def prepare(entry: dict) -> dict:
    e = dict(entry)
    for key, _weight in FIELDS:
        e[key + "_n"] = normalize_arabic(entry.get(key, ""))
        e[key + "_content_tokens"] = content_tokens_of(e[key + "_n"])
        e[key + "_tokens"] = expand_tokens(e[key + "_content_tokens"])
    return e


def compute_weights(prepared: list):
    """df(token) = entries containing the (alias-expanded) token in any
    field (mirror of tokenWeights in search.js). Returns (df dict, N)."""
    df = {}
    for e in prepared:
        seen = set()
        for key, _weight in FIELDS:
            seen.update(e[key + "_tokens"])
        for tok in seen:
            df[tok] = df.get(tok, 0) + 1
    return df, len(prepared)


def token_weight(weights, token: str) -> float:
    if not weights:
        return 1.0
    df, n = weights
    return math.log(1 + n / max(df.get(token, 0), 1))


def score_prepared(e: dict, qn: str, qtokens: list, weights=None) -> float:
    """qtokens = query content tokens (stopwords dropped, "ال" stripped,
    before alias expansion). Summation order is fixed (distinct expanded
    tokens in first-occurrence order, fields in FIELDS order, then
    phrase, then section) so Python and JS agree apart from libm log
    rounding."""
    if not qn or not qtokens:
        return 0.0
    score = 0.0
    for qt in distinct_expanded(qtokens):
        tw = token_weight(weights, qt)
        for key, field_weight in FIELDS:
            count = e[key + "_tokens"].count(qt)
            if count > 0:
                score += tw * field_weight * (count / (count + 1.2))
    if len(qtokens) >= 2:
        if _contains_phrase(e["title_content_tokens"], qtokens):
            score += 25
        if _contains_phrase(e["h1_content_tokens"], qtokens):
            score += 15
    if e.get("section") and _intent_section(qtokens) == e.get("section"):
        score += 6
    return score


def top1(prepared: list, query: str, weights=None):
    qn = normalize_arabic(query)
    qtokens = content_tokens_of(qn)
    if not qtokens:
        return None, 0.0
    if weights is None:
        weights = compute_weights(prepared)
    scored = []
    for e in prepared:
        s = score_prepared(e, qn, qtokens, weights)
        if s > 0:
            scored.append((s, e))
    if not scored:
        return None, 0.0
    scored.sort(key=lambda item: (-item[0], item[1]["url"].count("/"),
                                   len(item[1]["url"]),
                                   item[1].get("title", ""), item[1]["url"]))
    best_score, best = scored[0]
    return best["url"], best_score


def fmt_score(s: float) -> str:
    r = round(float(s), 1)
    return str(int(r)) if float(r).is_integer() else str(r)


def main() -> int:
    if not INDEX.exists():
        print(f"missing {INDEX} — run python3 site/build.py first")
        return 1
    if not QUERIES.exists():
        print(f"missing {QUERIES}")
        return 1
    entries = json.loads(INDEX.read_text(encoding="utf-8"))
    queries = json.loads(QUERIES.read_text(encoding="utf-8"))
    prepared = [prepare(e) for e in entries]
    weights = compute_weights(prepared)
    known_urls = {e["url"] for e in entries}

    hits = 0
    misses = []
    print(f"index: {len(entries)} entries | queries: {len(queries)}")
    print(f"{'#':>2} {'result':6} {'score':>6}  query -> expected | top-1")
    for i, q in enumerate(queries, 1):
        expect = q["expect"]
        got, score = top1(prepared, q["query"], weights)
        hit = got == expect and expect in known_urls
        if hit:
            hits += 1
            verdict = "HIT"
        else:
            verdict = "MISS"
            note = "" if expect in known_urls else " [expected path not in index]"
            misses.append(f"{q['query']} -> expected {expect}, top-1 {got or '(none)'}{note}")
        print(f"{i:>2} {verdict:6} {fmt_score(score):>6}  {q['query']} -> {expect} | {got or '(none)'}")
    total = len(queries)
    pct = (100 * hits // total) if total else 0
    print(f"\nscore: {hits}/{total} ({pct}%) top-1")
    if misses:
        print("misses:")
        for m in misses:
            print(f"  - {m}")
    if total == 20 and hits >= 16:
        print("PASS: >=80% top-1 target met")
        return 0
    print("FAIL: below 80% top-1 target — search ships with the browse fallback to /tools/")
    return 1


if __name__ == "__main__":
    sys.exit(main())
