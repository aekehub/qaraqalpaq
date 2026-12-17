// Run: node tests/test_js.mjs   — checks the JS port against the same fixtures as Python.
import { createRequire } from "node:module";
import { readFileSync } from "node:fs";
const require = createRequire(import.meta.url);
const Q = require("../js/qaraqalpaq.js");
const F = JSON.parse(readFileSync(new URL("./fixtures.json", import.meta.url), "utf8"));

let pass = 0, fail = 0;
const check = (name, got, want) => {
  if (got === want) pass++;
  else { fail++; console.log(`FAIL ${name}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`); }
};
for (const [c, l] of F.roundtrip) { check("toLatin", Q.toLatin(c), l); check("toCyrillic", Q.toCyrillic(l), c); }
for (const [c, l] of F.to_latin_only) check("toLatin", Q.toLatin(c), l);
for (const [a, b] of F.normalize) check("normalizeLatin", Q.normalizeLatin(a), b);
for (const [a, b] of F.old_to_cyrillic) check("toCyrillic(old)", Q.toCyrillic(a), b);
for (const [a, b] of F.upper) check("upper", Q.upper(a), b);
for (const [a, b] of F.lower) check("lower", Q.lower(a), b);
for (const [a, b] of F.detect) check("detect", Q.detect(a), b);
console.log(`${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
