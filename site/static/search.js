/* Ayar client-side search.
 *
 * Fetches /api/search_index.json once, normalizes the query with the shared
 * Arabic normalizer (identical rules in ops/search_eval.py), scores
 * title > h1 > description > body, and shows the top 6 results in a dropdown
 * under the header input. Keyboard: ArrowUp/ArrowDown move, Enter opens,
 * Escape closes. Without JS the header form still submits to /tools/ and a
 * <noscript> link to /tools/ is rendered in the layout.
 *
 * Shared normalization (JS and Python must implement exactly these rules):
 *   lowercase Latin; strip tashkeel (U+064B-U+065F, U+0670, U+06D6-U+06ED)
 *   and tatweel (U+0640); unify أ إ آ ٱ -> ا; ة -> ه; ى -> ي; ؤ -> و; ئ -> ي;
 *   Arabic-Indic digits ٠-٩ and ۰-۹ -> 0-9; strip punctuation (anything that
 *   is not a Latin letter/digit, an Arabic letter, or whitespace becomes a
 *   space); collapse whitespace.
 *
 * Shared scoring (identical in ops/search_eval.py):
 *   Tokenize the normalized text, drop the stopwords below, strip one
 *   leading conjunction/preposition clitic (و/ب/ل on tokens longer than
 *   3 chars), then repeatedly strip a leading "ال" while the token stays
 *   at least 3 chars, then strip one possessive/object pronoun suffix
 *   (ها/هم/هن/ني/نا/كم/كن/ي, keeping a stem of at least 3 chars; a single
 *   trailing ه is never stripped because ة normalizes to ه). Tokens that
 *   are alias keys (proper names) skip the pronoun strip. The cross-script
 *   alias map is applied at token level in both directions when tokenizing
 *   both the query and the documents: each token is expanded with its
 *   alias(es). Score sums over distinct expanded query tokens:
 *   idf(t) * field_weight * tf_saturate(count) per field, with
 *   idf(t) = log(1 + N/df(t)) (df over expanded document tokens),
 *   field weights title 8 / h1 5 / description 4 / body 0.6, and
 *   tf_saturate(count) = count/(count+1.2). If the query content tokens
 *   appear as a contiguous phrase in the title, +25; in the h1, +15.
 *   +6 when the query's first intent token (ادوات/tools -> tools,
 *   نشرة/newsletter -> newsletter, وظائف/jobs -> careers,
 *   مدن/cities -> local, أدلة/guides -> guides, حالات/use -> use-cases)
 *   maps to the entry section. Ties break by shallower URL path, then
 *   shorter URL path, then title alphabetical. Zero-score entries are
 *   excluded.
 */
(function () {
  "use strict";

  function normalizeArabic(s) {
    var out = String(s == null ? "" : s).toLowerCase();
    out = out.replace(/[\u064B-\u065F\u0670\u06D6-\u06ED\u0640]/g, "");
    out = out.replace(/[أإآٱ]/g, "ا");
    out = out.replace(/ة/g, "ه");
    out = out.replace(/ى/g, "ي");
    out = out.replace(/ؤ/g, "و");
    out = out.replace(/ئ/g, "ي");
    out = out.replace(/[٠-٩]/g, function (c) { return String(c.charCodeAt(0) - 0x0660); });
    out = out.replace(/[۰-۹]/g, function (c) { return String(c.charCodeAt(0) - 0x06F0); });
    out = out.replace(/[^a-z0-9\u0621-\u064A\u066E-\u06D3\u06FA-\u06FC\u06FF\s]/g, " ");
    out = out.replace(/\s+/g, " ").trim();
    return out;
  }

  // [expanded-token key, field weight]
  var FIELD_WEIGHTS = [
    ["titleTokens", 8],
    ["h1Tokens", 5],
    ["descTokens", 4],
    ["bodyTokens", 0.6]
  ];

  // Stopwords, in post-normalization form (على -> علي, إلى -> الي,
  // أن -> ان, أو -> او after normalizeArabic). Identical in search_eval.py.
  var STOPWORDS = {};
  ("من في علي عن الي هو هي مع كل وين ليش كيف ما لا ان هذا هذه ذلك التي الذي او و " +
   "له لها به بها عليه فيه وش انا كم " +
   "على إلى أن أو the a an of for to in and").split(" ").forEach(function (w) {
    if (w) STOPWORDS[w] = 1;
  });

  // Cross-script aliases at token level, both directions, in
  // post-normalization form (آزور -> ازور, أوبن -> اوبن,
  // أنثروبيك -> انثروبيك, إليفن -> اليفن, ترجمة -> ترجمه,
  // نشرة -> نشره). Identical in search_eval.py.
  var ALIASES = {
    azure: ["ازور"], "ازور": ["azure"],
    google: ["جوجل"], "جوجل": ["google"],
    microsoft: ["مايكروسوفت"], "مايكروسوفت": ["microsoft"],
    openai: ["اوبن"], "اوبن": ["openai"],
    anthropic: ["انثروبيك"], "انثروبيك": ["anthropic"],
    deepseek: ["ديب", "سيك"], "ديب": ["deepseek"], "سيك": ["deepseek"],
    elevenlabs: ["اليفن"], "اليفن": ["elevenlabs"],
    translate: ["ترجمه"], "ترجمه": ["translate"],
    newsletter: ["نشره"], "نشره": ["newsletter"],
    audio: ["صوت"], "صوت": ["audio"],
    claude: ["كلود"], "كلود": ["claude"],
    gemini: ["جيميناي"], "جيميناي": ["gemini"]
  };

  // Possessive/object pronoun suffixes stripped in contentTokensOf, in
  // check order (longest first). Identical in search_eval.py.
  var PRONOUN_SUFFIXES = ["ها", "هم", "هن", "ني", "نا", "كم", "كن", "ي"];

  // Intent token (post-normalization) -> section. Identical in search_eval.py.
  var INTENT_SECTIONS = {
    "ادوات": "tools", tools: "tools",
    "نشره": "newsletter", newsletter: "newsletter",
    "وظايف": "careers", jobs: "careers",
    "مدن": "local", cities: "local",
    "ادله": "guides", guides: "guides",
    "حالات": "use-cases", use: "use-cases"
  };

  function tokensOf(normalized) {
    return normalized ? normalized.split(" ").filter(Boolean) : [];
  }

  // Content tokens of already-normalized text: drop stopwords; strip one
  // leading و/ب/ل clitic (tokens longer than 3 chars); repeatedly strip a
  // leading "ال" while at least 3 chars remain; strip one pronoun suffix
  // (PRONOUN_SUFFIXES, stem >= 3 chars) unless the token is an alias key;
  // drop stopwords again. Latin is already lowercased and digits kept by
  // normalizeArabic.
  function contentTokensOf(normalized) {
    var out = [];
    tokensOf(normalized).forEach(function (tok) {
      if (STOPWORDS[tok]) return;
      if (tok.length > 3 && "وبل".indexOf(tok.charAt(0)) !== -1) tok = tok.slice(1);
      while (tok.length >= 5 && tok.slice(0, 2) === "ال") tok = tok.slice(2);
      if (!ALIASES[tok]) {
        for (var i = 0; i < PRONOUN_SUFFIXES.length; i++) {
          var suf = PRONOUN_SUFFIXES[i];
          if (tok.length - suf.length >= 3 &&
              tok.slice(tok.length - suf.length) === suf) {
            tok = tok.slice(0, tok.length - suf.length);
            break;
          }
        }
      }
      if (!tok || STOPWORDS[tok]) return;
      out.push(tok);
    });
    return out;
  }

  // Expand each token with its cross-script alias(es), in place order.
  function expandTokens(tokens) {
    var out = [];
    tokens.forEach(function (tok) {
      out.push(tok);
      (ALIASES[tok] || []).forEach(function (a) { out.push(a); });
    });
    return out;
  }

  // Distinct expanded query tokens, first-occurrence order.
  function distinctExpanded(contentTokens) {
    var seen = {};
    var out = [];
    expandTokens(contentTokens).forEach(function (tok) {
      if (!seen[tok]) { seen[tok] = 1; out.push(tok); }
    });
    return out;
  }

  function containsPhrase(haystack, needle) {
    if (!needle.length || needle.length > haystack.length) return false;
    for (var i = 0; i + needle.length <= haystack.length; i++) {
      var ok = true;
      for (var j = 0; j < needle.length; j++) {
        if (haystack[i + j] !== needle[j]) { ok = false; break; }
      }
      if (ok) return true;
    }
    return false;
  }

  // The query's dominant intent section: section of the first content
  // token that is an intent token, or null.
  function intentSection(contentTokens) {
    for (var i = 0; i < contentTokens.length; i++) {
      if (INTENT_SECTIONS[contentTokens[i]]) return INTENT_SECTIONS[contentTokens[i]];
    }
    return null;
  }

  function prepare(entry) {
    var e = {
      url: entry.url || "",
      title: entry.title || "",
      h1: entry.h1 || "",
      description: entry.description || "",
      section: entry.section || "",
      lang: entry.lang || "ar",
      body: entry.body || ""
    };
    e.titleN = normalizeArabic(e.title);
    e.h1N = normalizeArabic(e.h1);
    e.descN = normalizeArabic(e.description);
    e.bodyN = normalizeArabic(e.body);
    e.titleContentTokens = contentTokensOf(e.titleN);
    e.h1ContentTokens = contentTokensOf(e.h1N);
    e.descContentTokens = contentTokensOf(e.descN);
    e.bodyContentTokens = contentTokensOf(e.bodyN);
    e.titleTokens = expandTokens(e.titleContentTokens);
    e.h1Tokens = expandTokens(e.h1ContentTokens);
    e.descTokens = expandTokens(e.descContentTokens);
    e.bodyTokens = expandTokens(e.bodyContentTokens);
    return e;
  }

  function countToken(tokens, tok) {
    var c = 0;
    for (var i = 0; i < tokens.length; i++) if (tokens[i] === tok) c++;
    return c;
  }

  // IDF: df(token) counts entries containing the (alias-expanded) token
  // in any field; idf(token) = log(1 + N / max(df(token), 1)). Identical
  // in ops/search_eval.py.
  function tokenWeights(prepared) {
    var df = {};
    prepared.forEach(function (e) {
      var seen = {};
      ["titleTokens", "h1Tokens", "descTokens", "bodyTokens"].forEach(function (k) {
        e[k].forEach(function (tok) { seen[tok] = 1; });
      });
      Object.keys(seen).forEach(function (tok) { df[tok] = (df[tok] || 0) + 1; });
    });
    return { df: df, n: prepared.length };
  }

  function tokenWeight(weights, token) {
    if (!weights) return 1;
    var df = weights.df[token] || 0;
    return Math.log(1 + weights.n / Math.max(df, 1));
  }

  // qtokens = query content tokens (stopwords dropped, "ال" stripped,
  // before alias expansion). Summation order is fixed (distinct expanded
  // tokens in first-occurrence order, fields in FIELD_WEIGHTS order,
  // then phrase, then section) so JS and Python agree bit-for-bit
  // apart from libm log rounding.
  function scorePrepared(e, qn, qtokens, weights) {
    if (!qn || !qtokens.length) return 0;
    var score = 0;
    var expanded = distinctExpanded(qtokens);
    expanded.forEach(function (qt) {
      var tw = tokenWeight(weights, qt);
      FIELD_WEIGHTS.forEach(function (w) {
        var count = countToken(e[w[0]], qt);
        if (count > 0) score += tw * w[1] * (count / (count + 1.2));
      });
    });
    if (qtokens.length >= 2) {
      if (containsPhrase(e.titleContentTokens, qtokens)) score += 25;
      if (containsPhrase(e.h1ContentTokens, qtokens)) score += 15;
    }
    if (intentSection(qtokens) === e.section && e.section) score += 6;
    return score;
  }

  function scoreEntry(entry, query) {
    var qn = normalizeArabic(query);
    return scorePrepared(prepare(entry), qn, contentTokensOf(qn));
  }

  function searchEntries(prepared, query, limit, weights) {
    var qn = normalizeArabic(query);
    var qtokens = contentTokensOf(qn);
    if (!qtokens.length) return [];
    if (!weights) weights = tokenWeights(prepared);
    var scored = [];
    prepared.forEach(function (e) {
      var s = scorePrepared(e, qn, qtokens, weights);
      if (s > 0) scored.push({ entry: e, score: s });
    });
    scored.sort(function (a, b) {
      if (b.score !== a.score) return b.score - a.score;
      var depthA = a.entry.url.split("/").length - 1;
      var depthB = b.entry.url.split("/").length - 1;
      if (depthA !== depthB) return depthA - depthB;
      if (a.entry.url.length !== b.entry.url.length) {
        return a.entry.url.length - b.entry.url.length;
      }
      if (a.entry.title !== b.entry.title) {
        return a.entry.title < b.entry.title ? -1 : 1;
      }
      return a.entry.url < b.entry.url ? -1 : a.entry.url > b.entry.url ? 1 : 0;
    });
    return scored.slice(0, limit || 6);
  }

  // Node test hook (normalizer agreement tests); harmless in the browser.
  if (typeof module !== "undefined" && module.exports) {
    module.exports = { normalizeArabic: normalizeArabic, contentTokensOf: contentTokensOf, scoreEntry: scoreEntry, prepare: prepare, searchEntries: searchEntries, tokenWeights: tokenWeights, tokenWeight: tokenWeight };
  }
  if (typeof document === "undefined") return;

  var SECTION_AR = {
    home: "الرئيسية", tools: "أدوات", prompts: "مكتبة الأوامر", benchmark: "المعيار",
    lab: "المختبر", context: "السياق السعودي", "use-cases": "حالات الاستخدام",
    guides: "أدلة", careers: "المسارات المهنية", local: "المدن", newsletter: "النشرة",
    methodology: "المنهجية", about: "عن عيار", sponsor: "للرعاة", submit: "الإرسال",
    corrections: "التصحيحات", en: "English"
  };
  var SECTION_EN = {
    home: "Home", tools: "Tools", prompts: "Prompts", benchmark: "Benchmark",
    lab: "Lab", context: "Context", "use-cases": "Use cases", guides: "Guides",
    careers: "Careers", local: "Local", newsletter: "Newsletter",
    methodology: "Methodology", about: "About", sponsor: "Sponsor",
    submit: "Submit", corrections: "Corrections", en: "English"
  };

  function sectionLabel(e) {
    var map = e.lang === "en" ? SECTION_EN : SECTION_AR;
    return map[e.section] || e.section || "";
  }

  function init() {
    var input = document.getElementById("site-search-input");
    var box = document.getElementById("site-search-results");
    if (!input || !box) return;

    var style = document.createElement("style");
    style.textContent =
      ".nav-search{position:relative}" +
      ".search-results{position:absolute;top:calc(100% + 8px);inset-inline-start:0;min-width:min(420px,90vw);max-width:min(480px,92vw);background:var(--card,#fff);border:1px solid var(--line,#ddd);border-radius:12px;box-shadow:0 12px 32px rgba(0,0,0,.18);padding:6px;z-index:60;text-align:start}" +
      ".search-results a{display:flex;justify-content:space-between;gap:12px;align-items:baseline;padding:9px 10px;border-radius:8px;color:var(--fg,#222);text-decoration:none}" +
      ".search-results a.active,.search-results a:hover{background:var(--bg-soft,#f3f3f3)}" +
      ".search-results .sr-title{font-weight:600}" +
      ".search-results .sr-section{color:var(--muted,#666);font-size:.85em;white-space:nowrap}";
    document.head.appendChild(style);

    var prepared = null;
    var weights = null;
    var active = -1;
    var current = []; // hrefs of visible results, in order

    function hide() {
      box.hidden = true;
      box.innerHTML = "";
      current = [];
      active = -1;
      input.setAttribute("aria-expanded", "false");
      input.removeAttribute("aria-activedescendant");
    }

    function markActive() {
      var links = box.querySelectorAll("a");
      links.forEach(function (a, i) {
        a.classList.toggle("active", i === active);
        a.setAttribute("aria-selected", i === active ? "true" : "false");
      });
      if (active >= 0 && links[active]) {
        input.setAttribute("aria-activedescendant", links[active].id);
      } else {
        input.removeAttribute("aria-activedescendant");
      }
    }

    function render(results) {
      box.innerHTML = "";
      current = results.map(function (r) { return r.entry.url; });
      active = results.length ? 0 : -1;
      results.forEach(function (r, i) {
        var a = document.createElement("a");
        a.href = r.entry.url;
        a.id = "site-search-result-" + i;
        a.setAttribute("role", "option");
        a.setAttribute("aria-selected", i === active ? "true" : "false");
        if (i === active) a.classList.add("active");
        var t = document.createElement("span");
        t.className = "sr-title";
        t.textContent = r.entry.title || r.entry.h1 || r.entry.url;
        var s = document.createElement("span");
        s.className = "sr-section";
        s.textContent = sectionLabel(r.entry);
        a.appendChild(t);
        a.appendChild(s);
        a.addEventListener("mouseenter", function () { active = i; markActive(); });
        box.appendChild(a);
      });
      box.hidden = results.length === 0;
      input.setAttribute("aria-expanded", results.length ? "true" : "false");
      if (!results.length) input.removeAttribute("aria-activedescendant");
    }

    function runSearch() {
      if (!prepared) return;
      var q = input.value;
      if (!normalizeArabic(q)) { hide(); return; }
      render(searchEntries(prepared, q, 6, weights).map(function (r) {
        return { entry: r.entry };
      }));
    }

    // Fetch the index once; until it arrives (or if it fails) the native form
    // submit to /tools/ remains the working fallback.
    fetch("/api/search_index.json")
      .then(function (r) { return r.json(); })
      .then(function (data) {
        prepared = (Array.isArray(data) ? data : []).map(prepare);
        weights = tokenWeights(prepared);
        if (input.value) runSearch();
      })
      .catch(function () { prepared = null; });

    input.addEventListener("input", runSearch);

    input.addEventListener("keydown", function (ev) {
      if (box.hidden) return;
      if (ev.key === "ArrowDown") {
        ev.preventDefault();
        if (current.length) { active = Math.min(active + 1, current.length - 1); markActive(); }
      } else if (ev.key === "ArrowUp") {
        ev.preventDefault();
        if (current.length) { active = Math.max(active - 1, 0); markActive(); }
      } else if (ev.key === "Enter") {
        var target = current[active >= 0 ? active : 0];
        if (target) {
          ev.preventDefault();
          window.location.href = target;
        }
      } else if (ev.key === "Escape") {
        ev.preventDefault();
        hide();
      }
    });

    // Link mousedown fires before input blur; navigate here so blur-hiding
    // cannot swallow the click.
    box.addEventListener("mousedown", function (ev) {
      var a = ev.target.closest ? ev.target.closest("a") : null;
      if (a) {
        ev.preventDefault();
        window.location.href = a.href;
      }
    });

    input.addEventListener("blur", function () {
      setTimeout(function () {
        if (document.activeElement !== input) hide();
      }, 150);
    });

    document.addEventListener("click", function (ev) {
      var form = input.closest("form");
      if (form && !form.contains(ev.target)) hide();
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
