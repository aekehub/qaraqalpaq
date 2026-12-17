/*!
 * qaraqalpaq-files.js — convert whole files: .docx .xlsx .pptx .txt .md .csv .tsv .srt .vtt .html
 * No dependencies: reads and writes ZIP (Office files) with the built-in
 * CompressionStream / DecompressionStream. Works in modern browsers and Node 18+.
 * Needs qaraqalpaq.js loaded first (browser) or next to it (Node). MIT License.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory(require("./qaraqalpaq.js"), require("./qaraqalpaq-restore.js"));
  else root.QaraqalpaqFiles = factory(root.Qaraqalpaq, root.QaraqalpaqRestore);
})(typeof self !== "undefined" ? self : this, function (Q, R) {
  "use strict";

  const TEXT_EXT = [".txt", ".md", ".csv", ".tsv", ".srt", ".vtt"];
  const HTML_EXT = [".html", ".htm"];
  const OFFICE_PARTS = {
    ".docx": /^word\/(document|header\d*|footer\d*|footnotes|endnotes|comments)\.xml$/,
    ".xlsx": /^xl\/(sharedStrings|worksheets\/sheet\d+)\.xml$/,
    ".pptx": /^ppt\/(slides\/slide\d+|notesSlides\/notesSlide\d+)\.xml$/,
  };
  const SUPPORTED = [...TEXT_EXT, ...HTML_EXT, ...Object.keys(OFFICE_PARTS)];
  const keepScript = (t) => t; // mode "restore": only letters are restored, the script stays
  const MODES = { latin: Q.toLatin, cyrillic: Q.toCyrillic, fix: Q.normalizeLatin, restore: keepScript };
  const SUFFIX = new Map([[Q.toLatin, "latin"], [Q.toCyrillic, "kirill"], [Q.normalizeLatin, "2016"], [keepScript, "fixed"]]);

  const W = "[\\p{L}\\p{N}_]";
  const PROTECT_RE = new RegExp(`(https?://[^\\s<>"']+|www\\.[^\\s<>"']+|[\\p{L}\\p{N}_.+-]+@[\\p{L}\\p{N}_-]+\\.[\\p{L}\\p{N}_.-]+|&#?${W}+;)`, "u");
  const HTML_SPLIT_RE = /(<script\b[\s\S]*?<\/script>|<style\b[\s\S]*?<\/style>|<!--[\s\S]*?-->|<[^>]+>)/i;
  const XML_TEXT_RE = /(<(w:t|a:t|t)(?:\s[^>]*)?>)([^<]*)(<\/\2>)/g;

  const ext = (name) => { const m = /\.[^./\\]+$/.exec(name); return m ? m[0].toLowerCase() : ""; };
  const isSupported = (name) => SUPPORTED.includes(ext(name));

  const convertSafe = (text, fn) => text.split(PROTECT_RE).map((p, i) => (i % 2 ? p : fn(p))).join("");
  const pick = (mode, sample) =>
    mode === "auto" ? (Q.detect(sample) === "cyrillic" ? Q.toLatin : Q.toCyrillic) : MODES[mode];

  const unescapeXml = (s) => s.replace(/&(#x[0-9a-f]+|#\d+|lt|gt|amp|quot|apos);/gi, (m, e) => {
    const k = e.toLowerCase();
    if (k[0] === "#") return String.fromCodePoint(k[1] === "x" ? parseInt(k.slice(2), 16) : parseInt(k.slice(1), 10));
    return { lt: "<", gt: ">", amp: "&", quot: '"', apos: "'" }[k];
  });
  const escapeXml = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

  function decodeText(bytes) {
    if (bytes[0] === 0xff && bytes[1] === 0xfe) return new TextDecoder("utf-16le").decode(bytes.subarray(2));
    if (bytes[0] === 0xfe && bytes[1] === 0xff) return new TextDecoder("utf-16be").decode(bytes.subarray(2));
    try { return new TextDecoder("utf-8", { fatal: true, ignoreBOM: false }).decode(bytes); }
    catch (e) { return new TextDecoder("windows-1251").decode(bytes); }
  }

  // ------------------------------------------------------------------ ZIP --
  async function pipe(bytes, stream) {
    const buf = await new Response(new Blob([bytes]).stream().pipeThrough(stream)).arrayBuffer();
    return new Uint8Array(buf);
  }

  async function unzip(bytes) {
    const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    let eocd = -1;
    for (let i = bytes.length - 22; i >= Math.max(0, bytes.length - 65557); i--) {
      if (dv.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
    }
    if (eocd < 0) throw new Error("not a ZIP / Office file");
    const count = dv.getUint16(eocd + 10, true);
    let p = dv.getUint32(eocd + 16, true);
    const utf8 = new TextDecoder();
    const entries = [];
    for (let k = 0; k < count; k++) {
      if (dv.getUint32(p, true) !== 0x02014b50) throw new Error("broken ZIP directory");
      const method = dv.getUint16(p + 10, true), time = dv.getUint16(p + 12, true), date = dv.getUint16(p + 14, true);
      const csize = dv.getUint32(p + 20, true);
      const nlen = dv.getUint16(p + 28, true), xlen = dv.getUint16(p + 30, true), clen = dv.getUint16(p + 32, true);
      const off = dv.getUint32(p + 42, true);
      const name = utf8.decode(bytes.subarray(p + 46, p + 46 + nlen));
      const start = off + 30 + dv.getUint16(off + 26, true) + dv.getUint16(off + 28, true);
      const raw = bytes.subarray(start, start + csize);
      let data;
      if (method === 0) data = raw.slice();
      else if (method === 8) data = await pipe(raw, new DecompressionStream("deflate-raw"));
      else throw new Error(`unsupported ZIP compression ${method} in ${name}`);
      entries.push({ name, data, time, date });
      p += 46 + nlen + xlen + clen;
    }
    return entries;
  }

  const CRC_TABLE = (() => {
    const t = new Uint32Array(256);
    for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; }
    return t;
  })();
  function crc32(b) { let c = 0xffffffff; for (let i = 0; i < b.length; i++) c = CRC_TABLE[(c ^ b[i]) & 0xff] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; }

  function dosTime(d = new Date()) {
    return {
      time: (d.getHours() << 11) | (d.getMinutes() << 5) | (d.getSeconds() >> 1),
      date: ((d.getFullYear() - 1980) << 9) | ((d.getMonth() + 1) << 5) | d.getDate(),
    };
  }

  /** entries: [{name, data: Uint8Array, time?, date?}] -> Uint8Array (ZIP, deflate) */
  async function zip(entries) {
    const enc = new TextEncoder(), now = dosTime();
    const locals = [], centrals = [];
    let offset = 0;
    for (const e of entries) {
      const name = enc.encode(e.name);
      const isDir = e.name.endsWith("/") || e.data.length === 0;
      const body = isDir ? e.data : await pipe(e.data, new CompressionStream("deflate-raw"));
      const method = isDir ? 0 : 8, crc = crc32(e.data);
      const time = e.time ?? now.time, date = e.date ?? now.date;
      const lh = new DataView(new ArrayBuffer(30));
      lh.setUint32(0, 0x04034b50, true); lh.setUint16(4, 20, true); lh.setUint16(6, 0x0800, true);
      lh.setUint16(8, method, true); lh.setUint16(10, time, true); lh.setUint16(12, date, true);
      lh.setUint32(14, crc, true); lh.setUint32(18, body.length, true); lh.setUint32(22, e.data.length, true);
      lh.setUint16(26, name.length, true); lh.setUint16(28, 0, true);
      locals.push(new Uint8Array(lh.buffer), name, body);
      const ch = new DataView(new ArrayBuffer(46));
      ch.setUint32(0, 0x02014b50, true); ch.setUint16(4, 20, true); ch.setUint16(6, 20, true); ch.setUint16(8, 0x0800, true);
      ch.setUint16(10, method, true); ch.setUint16(12, time, true); ch.setUint16(14, date, true);
      ch.setUint32(16, crc, true); ch.setUint32(20, body.length, true); ch.setUint32(24, e.data.length, true);
      ch.setUint16(28, name.length, true); ch.setUint32(42, offset, true);
      centrals.push(new Uint8Array(ch.buffer), name);
      offset += 30 + name.length + body.length;
    }
    const cdSize = centrals.reduce((s, b) => s + b.length, 0);
    const end = new DataView(new ArrayBuffer(22));
    end.setUint32(0, 0x06054b50, true); end.setUint16(8, entries.length, true); end.setUint16(10, entries.length, true);
    end.setUint32(12, cdSize, true); end.setUint32(16, offset, true);
    const parts = [...locals, ...centrals, new Uint8Array(end.buffer)];
    const out = new Uint8Array(parts.reduce((s, b) => s + b.length, 0));
    let o = 0; for (const b of parts) { out.set(b, o); o += b.length; }
    return out;
  }

  // ------------------------------------------------------------- convert --
  /** restore: "auto" (only if the document has none of the Karakalpak letters), "on" or "off". */
  function fixer(sample, restore) {
    if (!R || restore === "off") return null;
    if (restore === "on") return (t) => R.restoreText(t);
    const n = R.needsRestore(sample);
    if (!n.cyrillic && !n.latin) return null;
    return (t) => R.restoreText(t, n.cyrillic, n.latin);
  }
  const withFix = (fn, fix) => (fix ? (t) => fn(fix(t)) : fn);

  async function convertOffice(bytes, e, mode, restore) {
    const re = OFFICE_PARTS[e], dec = new TextDecoder(), enc = new TextEncoder();
    const entries = await unzip(bytes);
    const xmls = new Map(entries.filter((x) => re.test(x.name)).map((x) => [x.name, dec.decode(x.data)]));
    const sample = [...xmls.values()].map((x) => [...x.matchAll(XML_TEXT_RE)].map((m) => unescapeXml(m[3])).join(" ")).join(" ");
    const base = pick(mode, sample);
    const fn = withFix(base, fixer(sample, mode === "restore" && restore !== "off" ? "on" : restore));
    for (const x of entries) {
      if (!xmls.has(x.name)) continue;
      const xml = xmls.get(x.name).replace(XML_TEXT_RE, (m, open, tag, text, close) =>
        open + escapeXml(convertSafe(unescapeXml(text), fn)) + close);
      x.data = enc.encode(xml);
    }
    return { data: await zip(entries), fn: base };
  }

  /** Convert one file. bytes: Uint8Array. Returns {data: Uint8Array, fn, direction}. */
  async function convertBytes(bytes, filename, mode = "auto", restore = "auto") {
    const e = ext(filename);
    let res;
    if (OFFICE_PARTS[e]) res = await convertOffice(bytes, e, mode, restore);
    else if (TEXT_EXT.includes(e) || HTML_EXT.includes(e)) {
      const text = decodeText(bytes), isHtml = HTML_EXT.includes(e);
      const visible = (isHtml ? text.split(HTML_SPLIT_RE).filter((_, i) => i % 2 === 0).join("") : text)
        .replace(new RegExp(PROTECT_RE.source, "gu"), " ");
      const base = pick(mode, visible);
      const fn = withFix(base, fixer(visible, mode === "restore" && restore !== "off" ? "on" : restore));
      const out = isHtml
        ? text.split(HTML_SPLIT_RE).map((p, i) => (i % 2 ? p : convertSafe(p, fn))).join("")
        : convertSafe(text, fn);
      res = { data: new TextEncoder().encode(out), fn: base };
    } else throw new Error(`unsupported file type: ${e || filename}`);
    res.direction = SUFFIX.get(res.fn);
    return res;
  }

  /** Cyrillic file names become Latin; other directions keep the name. */
  function convertName(name, fn) {
    if (fn === Q.toCyrillic || fn === keepScript) return name;
    const m = /^(.*?)(\.[^.]*)?$/.exec(name);
    return m[1] && m[2] ? fn(m[1]) + m[2] : fn(name);
  }
  function dirName(name, mode) {
    if (mode === "cyrillic" || mode === "restore") return name;
    const n = Q.toLatin(name);
    return mode === "fix" ? Q.normalizeLatin(n) : n;
  }
  /** "a/b/Ҳисобот.docx" -> "a/b/Hisobot.docx" (folders by mode, file by the direction used) */
  function convertPath(path, fn, mode, rename = true) {
    const parts = path.split("/");
    const file = parts.pop();
    if (!rename) return path;
    return [...parts.map((p) => dirName(p, mode)), convertName(file, fn)].join("/");
  }
  function defaultSingleName(name, fn) {
    const n = convertName(name, fn);
    if (n !== name) return n;
    const m = /^(.*?)(\.[^.]*)?$/.exec(name);
    return `${m[1]}_${SUFFIX.get(fn)}${m[2] || ""}`;
  }

  return { convertBytes, convertName, convertPath, defaultSingleName, isSupported, unzip, zip, SUPPORTED };
});
