// Task 0537a, test only: the places our search and MiniSearch give each question, over the SAME index.
//   node tests/guide_yardstick.js <minisearch index.cjs> <guide_search.js> <index.json> <queries.json>
// queries.json: [[question, [right anchors]], ...] (or just [question, ...]). Prints one JSON object:
//   {"ours": [[place, [ids top 10]], ...], "minisearch": [[place, [ids top 10]], ...]} – place 99 = not in the list.
// MiniSearch (MIT, https://github.com/lucaong/minisearch) is fetched pinned at test time by tests/outside_code.py and
// never copied into the repository or the guide; its settings are those of the study's prototype (tasks/0537).
"use strict";
const fs = require("fs");
const MiniSearch = require(process.argv[2]);
const FRSearch = require(process.argv[3]);
const index = JSON.parse(fs.readFileSync(process.argv[4], "utf8"));
const questions = JSON.parse(fs.readFileSync(process.argv[5], "utf8"));
const stop = {};
"a an the of to in on my i how do does is are where what can it and or with for".split(" ").forEach((w) => { stop[w] = 1; });
const ms = new MiniSearch({
  idField: "id", fields: ["t", "k", "o", "x"], storeFields: ["t"],
  processTerm: (w) => { w = w.toLowerCase(); return stop[w] ? null : w; },
  searchOptions: { boost: { t: 4, k: 3, o: 3 }, prefix: true, fuzzy: 0.2, combineWith: "AND" },
});
ms.addAll(index);
const ours = new FRSearch.Search(index);
function place(ids, want) {
  if (!want) return 0;
  const i = ids.findIndex((id) => want.includes(id));
  return i < 0 ? 99 : i + 1;
}
const out = { ours: [], minisearch: [] };
for (const item of questions) {
  const [q, want] = Array.isArray(item) ? item : [item, null];
  let hits = ms.search(q);
  if (!hits.length) hits = ms.search(q, { combineWith: "OR" });       // the prototype's second try
  const a = hits.slice(0, 12).map((h) => h.id);
  const b = ours.find(q).map((h) => h.id);
  out.minisearch.push([place(a, want), a.slice(0, 10)]);
  out.ours.push([place(b, want), b.slice(0, 10)]);
}
process.stdout.write(JSON.stringify(out));
