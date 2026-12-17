/*!
 * qaraqalpaq-restore.js — put back missing Karakalpak letters
 * (Cyrillic typed on a Russian keyboard, or Latin typed without á ǵ ı ń ó ú).
 * Same rules and data as the Python package (qaraqalpaq/restore.py). MIT License;
 * the data (restore.json) is derived from Karakalpak Wikipedia, CC BY-SA 4.0.
 *
 * Browser: load qaraqalpaq.js, restore-data.js, then this file.  Node: require() it.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory(require("./qaraqalpaq.js"), null);
  else root.QaraqalpaqRestore = factory(root.Qaraqalpaq, root);
})(typeof self !== "undefined" ? self : this, function (Q, win) {
  "use strict";

  const MODES = {
    cyr: { extra: { "а": "аә", "г": "гғ", "к": "кқ", "н": "нң", "о": "оө", "у": "уүў", "х": "хҳ" }, from: "әғқңөүўҳ", to: "агкноуух" },
    lat: { extra: { "а": "аә", "г": "гғ", "и": "иы", "н": "нң", "о": "оө", "у": "уү" }, from: "әғңөүы", to: "агноуи" },
  };
  for (const m of Object.values(MODES)) {
    m.map = {};
    [...m.from].forEach((c, i) => (m.map[c] = m.to[i]));
  }
  const fold = (w, mode) => Array.from(w, (c) => MODES[mode].map[c] || c).join("");
  const LEVELS = [[4, 3], [3, 3], [3, 2], [2, 2], [2, 1], [1, 1], [1, 0], [0, 0]];
  const BACK = new Set("аоуыёюя"), FRONT = new Set("әөүеиэ");
  const CYR_SPECIAL = /[әғқңөүўҳӘҒҚҢӨҮЎҲ]/;
  const LAT_SPECIAL = /[áǵıńóúÁǴÍŃÓÚ]/;
  const CYR_WORD = /^[а-яёәғқңөүўҳ]+$/;
  const TOKEN = /https?:\/\/\S+|www\.\S+|[\p{L}\p{N}_.+-]+@[\p{L}\p{N}_-]+\.[\p{L}\p{N}_.-]+|[\u0400-\u04FF]+|[A-Za-zÁáǴǵÍıŃńÓóÚú]+/gu;

  let DATA = null;
  function data() {
    if (DATA) return DATA;
    if (win && win.QaraqalpaqRestoreData) DATA = win.QaraqalpaqRestoreData;
    else if (!win) DATA = require("../qaraqalpaq/data/restore.json");
    if (!DATA) throw new Error("restore data not loaded (include restore-data.js)");
    return DATA;
  }
  const load = (d) => { DATA = d; };

  function harm(left) {
    for (let i = left.length - 1; i >= 0; i--) {
      if (BACK.has(left[i])) return "b";
      if (FRONT.has(left[i])) return "f";
    }
    return "n";
  }

  function walk(word, mode) {
    const { extra } = MODES[mode], table = data().modes[mode].table;
    const rightAll = fold(word, mode) + "$";
    let out = "^";
    const chars = Array.from(word);
    for (let i = 0; i < chars.length; i++) {
      const ch = chars[i];
      if (!(ch in extra)) { out += ch; continue; }
      const right = rightAll.slice(i + 1), h = harm(out);
      let pick = null;
      for (const [l, r] of LEVELS) {
        const k = `${h}${l ? out.slice(-l) : ""}[${ch}]${right.slice(0, r)}`;
        if (k in table) { pick = table[k]; break; }
      }
      if (pick === null) pick = table[`[${ch}]`] || ch;
      out += pick;
    }
    return out.slice(1);
  }

  function fits(typed, cand, mode) {
    const { extra } = MODES[mode];
    if (typed.length !== cand.length) return false;
    for (let i = 0; i < typed.length; i++) {
      if (cand[i] !== typed[i] && !(extra[typed[i]] || "").includes(cand[i])) return false;
    }
    return true;
  }

  function restoreWord(word, mode, prev, next) {
    const m = data().modes[mode], key = fold(word, mode);
    const hints = [prev ? `p ${prev} ${key}` : null, next ? `n ${key} ${next}` : null];
    for (const h of hints) {
      const w = h && m.context[h];
      if (w && fits(word, w, mode)) return w;
    }
    const w = m.exceptions[key];
    if (w && fits(word, w, mode)) return w;
    return walk(word, mode);
  }

  function copyCase(src, nw) {
    const s = Array.from(src), n = Array.from(nw);
    if (s.length === n.length) return n.map((c, i) => (s[i] !== Q.lower(s[i]) ? Q.upper(c) : c)).join("");
    if (src === Q.upper(src) && s.length > 1) return Q.upper(nw);
    if (s[0] !== Q.lower(s[0])) return Q.upper(n[0]) + n.slice(1).join("");
    return nw;
  }

  function restoreText(text, cyrillic = true, latin = true) {
    if (latin) text = Q.normalizeLatin(text);
    const jobs = [];
    for (const m of text.matchAll(TOKEN)) {
      const t = m[0];
      if (t.includes("/") || t.includes("@") || t.startsWith("www.")) continue;
      const c0 = t.codePointAt(0);
      if (c0 >= 0x400 && c0 <= 0x4ff) {
        if (!cyrillic) continue;
        const w = t.toLowerCase().replace(/һ/g, "ҳ");
        if (CYR_WORD.test(w)) jobs.push({ m, mode: "cyr", w });
      } else if (latin) {
        const w = Q.toCyrillic(Q.lower(t)).toLowerCase();
        if (CYR_WORD.test(w)) jobs.push({ m, mode: "lat", w });
      }
    }
    let out = "", last = 0;
    jobs.forEach((j, i) => {
      const p = jobs[i - 1], n = jobs[i + 1];
      const prev = p && p.mode === j.mode ? fold(p.w, p.mode) : null;
      const next = n && n.mode === j.mode ? fold(n.w, n.mode) : null;
      const r = restoreWord(j.w, j.mode, prev, next);
      const nw = j.mode === "cyr" ? r : Q.toLatin(r);
      out += text.slice(last, j.m.index) + copyCase(j.m[0], nw);
      last = j.m.index + j.m[0].length;
    });
    return out + text.slice(last);
  }

  function needsRestore(text) {
    return {
      cyrillic: /[\u0400-\u04FF]/.test(text) && !CYR_SPECIAL.test(text),
      latin: /[A-Za-z]/.test(text) && !LAT_SPECIAL.test(Q.normalizeLatin(text)),
    };
  }

  /** mode "auto": only fix a script that has none of its special letters; "on": fix every word. */
  function restore(text, mode = "auto") {
    if (mode === "auto") {
      const n = needsRestore(text);
      if (!n.cyrillic && !n.latin) return text;
      return restoreText(text, n.cyrillic, n.latin);
    }
    return restoreText(text);
  }

  return { restore, needsRestore, restoreText, restoreWord, load };
});
