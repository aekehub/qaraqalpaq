// Run: node tests/test_files_js.mjs — converts tests/samples with the JS version
// and checks the result against the same expectations as the Python tests.
import { createRequire } from "node:module";
import { readFileSync, readdirSync, statSync, writeFileSync, mkdirSync } from "node:fs";
import { join, relative, dirname } from "node:path";
import { fileURLToPath } from "node:url";
const require = createRequire(import.meta.url);
const F = require("../js/qaraqalpaq-files.js");

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, "samples", "Ҳүжжетлер");
const expected = JSON.parse(readFileSync(join(here, "files_expected.json"), "utf8"));
const OFFICE = {
  ".docx": /^word\/(document|header\d*|footer\d*|footnotes|endnotes|comments)\.xml$/,
  ".xlsx": /^xl\/(sharedStrings|worksheets\/sheet\d+)\.xml$/,
  ".pptx": /^ppt\/(slides\/slide\d+|notesSlides\/notesSlide\d+)\.xml$/,
};
const unesc = (s) => s.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&amp;/g, "&");

const walk = (d) => readdirSync(d).flatMap((n) => (statSync(join(d, n)).isDirectory() ? walk(join(d, n)) : [join(d, n)]));

const got = {};
const outDir = process.argv[2];
let skipped = 0;
for (const file of walk(root).sort()) {
  const rel = relative(root, file).split("\\").join("/");
  if (!F.isSupported(rel)) { skipped++; continue; }
  const { data, fn } = await F.convertBytes(new Uint8Array(readFileSync(file)), rel, "auto");
  const outName = F.convertPath(rel, fn, "auto");
  if (outDir) { mkdirSync(dirname(join(outDir, outName)), { recursive: true }); writeFileSync(join(outDir, outName), data); }
  const e = outName.slice(outName.lastIndexOf(".")).toLowerCase();
  if (OFFICE[e]) {
    const entries = await F.unzip(data);
    got[outName] = entries.filter((x) => OFFICE[e].test(x.name)).sort((a, b) => (a.name < b.name ? -1 : 1))
      .flatMap((x) => [...new TextDecoder().decode(x.data).matchAll(/(<(w:t|a:t|t)(?:\s[^>]*)?>)([^<]*)(<\/\2>)/g)].map((m) => unesc(m[3])));
  } else got[outName] = new TextDecoder().decode(data);
}

let fail = 0;
for (const k of new Set([...Object.keys(expected), ...Object.keys(got)])) {
  if (JSON.stringify(got[k]) !== JSON.stringify(expected[k])) {
    fail++; console.log(`FAIL ${k}\n  got  ${JSON.stringify(got[k])}\n  want ${JSON.stringify(expected[k])}`);
  }
}
if (skipped !== 1) { fail++; console.log(`FAIL skipped=${skipped}, want 1`); }
console.log(`${Object.keys(expected).length - fail} files ok, ${fail} failed`);
process.exit(fail ? 1 : 0);
