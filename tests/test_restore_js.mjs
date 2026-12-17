// Run: node tests/test_restore_js.mjs — the JS restorer must give exactly the Python results.
import { createRequire } from "node:module";
import { readFileSync } from "node:fs";
const require = createRequire(import.meta.url);
const R = require("../js/qaraqalpaq-restore.js");
const C = JSON.parse(readFileSync(new URL("./restore_cases.json", import.meta.url), "utf8"));
let pass = 0, fail = 0;
for (const [group, mode] of [["auto", "auto"], ["on", "on"], ["heldout", "on"]]) {
  for (const [src, want] of C[group]) {
    const got = R.restore(src, mode);
    if (got === want) pass++;
    else { fail++; console.log(`FAIL [${group}] ${src}\n  got  ${got}\n  want ${want}`); }
  }
}
console.log(`${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
