// Checks the rules for inspection notes. Run: node tests/note.test.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { validateNote } from "../web/src/note.js";

const read = (path) => readFileSync(new URL("../" + path, import.meta.url), "utf8");
const { runs } = JSON.parse(read("demo/PathChinh.html").match(/id="data">(.+?)<\/script>/s)[1]);
const note = JSON.parse(read("demo/quiet-note.json"));
const verify = (changed, run = "quiet", zone = 3) => validateNote(changed, runs[run], runs[run].zones[zone - 1]);

verify(note);
assert.throws(() => verify(note, "busy"));
assert.throws(() => verify(note, "quiet", 2));
const bad = [
  { evidence: ["97/1/423"] }, { evidence: [] }, { evidence: ["0/3/68", "0/3/68"] },
  { action: "send" }, { action: "toString" }, { rationale: " " }, { rationale: "x".repeat(1501) },
  { snapshot: {} }, { snapshot: { ...note.snapshot, all_shifts: 3 } }, { fingerprint: "bad" },
  { follow_up: "" }, { reviewed_at: "yesterday" }, { extra: true },
];
for (const change of bad) assert.throws(() => verify({ ...note, ...change }), JSON.stringify(change));
console.log(`PASS: example note accepted, ${bad.length + 2} invalid notes rejected`);
