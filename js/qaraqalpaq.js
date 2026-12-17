/*!
 * qaraqalpaq.js — Karakalpak Cyrillic ⇄ Latin (2016) converter.
 * Same rules as the Python package. MIT License.
 * Works in the browser (window.Qaraqalpaq) and in Node (require('./qaraqalpaq.js')).
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.Qaraqalpaq = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const CYR_TO_LAT = {
    "а": "a", "ә": "á", "б": "b", "в": "v", "г": "g", "ғ": "ǵ", "д": "d",
    "е": "e", "ё": "yo", "ж": "j", "з": "z", "и": "i", "й": "y", "к": "k",
    "қ": "q", "л": "l", "м": "m", "н": "n", "ң": "ń", "о": "o", "ө": "ó",
    "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ү": "ú", "ў": "w",
    "ф": "f", "х": "x", "ҳ": "h", "һ": "h", "ц": "c", "ч": "ch", "ш": "sh",
    "щ": "sh", "ъ": "", "ы": "ı", "ь": "", "э": "e", "ю": "yu", "я": "ya",
  };
  const UPPER_SPECIAL = { "ı": "Í", "i": "I" };
  const LOWER_SPECIAL = { "Í": "ı", "I": "i", "İ": "i" };

  const upper = (t) => Array.from(t, (c) => UPPER_SPECIAL[c] || c.toUpperCase()).join("");
  const lower = (t) => Array.from(t, (c) => LOWER_SPECIAL[c] || c.toLowerCase()).join("");
  const isAlpha = (c) => !!c && /\p{L}/u.test(c);
  const isAlnum = (c) => !!c && /[\p{L}\p{N}]/u.test(c);
  const isUpperLetter = (c) => isAlpha(c) && c !== lower(c);
  const isLowerLetter = (c) => isAlpha(c) && c !== upper(c);

  function toLatin(text) {
    const s = Array.from(text.normalize("NFC"));
    let out = "";
    for (let i = 0; i < s.length; i++) {
      const ch = s[i];
      const low = ch.toLowerCase();
      if (!(low in CYR_TO_LAT)) { out += ch; continue; }
      const lat = CYR_TO_LAT[low];
      if (ch === low || !lat) { out += lat; continue; }
      if (lat.length === 1) { out += upper(lat); continue; }
      const nxt = s[i + 1] || "", prv = s[i - 1] || "";
      if (isUpperLetter(nxt) || (isUpperLetter(prv) && !isLowerLetter(nxt))) out += upper(lat);
      else out += upper(lat[0]) + lat.slice(1);
    }
    return out;
  }

  const APOSTROPHES = "'ʻʼ’‘`´";
  const OLD_TO_NEW = { a: "á", A: "Á", g: "ǵ", G: "Ǵ", i: "ı", I: "Í", n: "ń", N: "Ń", o: "ó", O: "Ó", u: "ú", U: "Ú" };

  function normalizeLatin(text) {
    const s = Array.from(text.normalize("NFC"));
    let out = "";
    for (let k = 0; k < s.length; k++) {
      const ch = s[k], ap = s[k + 1];
      if (ch in OLD_TO_NEW && ap && APOSTROPHES.includes(ap)) {
        const following = s[k + 2];
        let convert = true;
        if (!isAlnum(following) && following !== "_") {
          // End of word: skip if the word was opened with a quote.
          let j = k;
          while (j > 0 && (isAlnum(s[j - 1]) || APOSTROPHES.includes(s[j - 1]))) j--;
          if (APOSTROPHES.includes(s[j])) convert = false;
        }
        if (convert) { out += OLD_TO_NEW[ch]; k++; continue; }
      }
      out += ch;
    }
    return out.replace(/í/g, "ı").replace(/İ/g, "I");
  }

  const LAT_TO_CYR = {
    a: "а", "á": "ә", b: "б", c: "ц", d: "д", e: "е", f: "ф", g: "г", "ǵ": "ғ",
    h: "ҳ", x: "х", "ı": "ы", i: "и", j: "ж", k: "к", q: "қ", l: "л", m: "м",
    n: "н", "ń": "ң", o: "о", "ó": "ө", p: "п", r: "р", s: "с", t: "т", u: "у",
    "ú": "ү", v: "в", w: "ў", y: "й", z: "з",
  };
  const LAT_DIGRAPHS = { sh: "ш", ch: "ч", yo: "ё", yu: "ю", ya: "я" };
  const E_LOAN_PREFIXES = [
    "ekonom", "elektr", "eksport", "eksper", "ekran", "ekzam", "energ", "evolyuc",
    "effekt", "emocion", "etaj", "etap", "ekolog", "epizod", "epox", "estrad",
    "estet", "etika", "etnik", "evakuac",
  ];

  const LINK_RE = /(https?:\/\/\S+|www\.\S+|[\p{L}\p{N}_.+-]+@[\p{L}\p{N}_-]+\.[\p{L}\p{N}_.-]+)/u;

  /** Links and e-mail addresses are left as they are. */
  function toCyrillic(text) {
    const parts = text.split(LINK_RE);
    if (parts.length > 1) return parts.map((p, i) => (i % 2 ? p : toCyrillicPlain(p))).join("");
    return toCyrillicPlain(text);
  }

  function toCyrillicPlain(text) {
    const s = Array.from(normalizeLatin(text));
    let out = "";
    for (let i = 0; i < s.length; ) {
      const ch = s[i];
      const pair = lower(ch + (s[i + 1] || ""));
      if (pair.length === 2 && pair in LAT_DIGRAPHS) {
        const c = LAT_DIGRAPHS[pair];
        out += isUpperLetter(ch) ? c.toUpperCase() : c;
        i += 2; continue;
      }
      const low = lower(ch);
      if (low in LAT_TO_CYR) {
        let c = LAT_TO_CYR[low];
        if (low === "e" && !isAlpha(s[i - 1])) {
          const rest = lower(s.slice(i, i + 12).join(""));
          if (E_LOAN_PREFIXES.some((p) => rest.startsWith(p))) c = "э";
        }
        out += isUpperLetter(ch) ? c.toUpperCase() : c;
      } else out += ch;
      i++;
    }
    return out;
  }

  function detect(text) {
    text = text.replace(new RegExp(LINK_RE.source, "gu"), " "); // links and e-mails are not counted
    const c = (text.match(/[\u0400-\u04FF]/g) || []).length;
    const l = (text.match(/[A-Za-zÁáǴǵÍıŃńÓóÚú]/g) || []).length;
    if (!c && !l) return null;
    return c >= l ? "cyrillic" : "latin";
  }

  const convert = (t) => (detect(t) === "cyrillic" ? toLatin(t) : toCyrillic(t));

  return { toLatin, toCyrillic, normalizeLatin, detect, convert, upper, lower, version: "0.2.0" };
});
