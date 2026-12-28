// Runs the research brief's counting outside a browser, for tests/test_brief.py.
// Reads a JSON list of jobs ({rows, query, words, settings, edits, author}) and prints what each brief would say.
import fs from "node:fs";
import { results, analyze, wording } from "../src/explorer/templates/site-brief-count.js";
const jobs = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
console.log(JSON.stringify(jobs.map(j => {
  const m = analyze(results(j.rows, j.query, j.words, new Date(2026, 0, 5)), j.settings || {});
  if (m.error) return { error: m.error };
  const w = wording(m, j.edits || {}, j.author || "");
  return { n: m.n, name: m.isName, person: m.person, dim: m.dim.id, dims: m.dims.map(d => d.id), options: m.options.map(o => o.id), bars: m.bars.map(b => [b.label, b.count, b.pctText]),
           groups: m.groups.map(g => [g.label, g.count]), otherShown: m.otherShown, others: m.others.length, othersCount: m.others.reduce((a, g) => a + g.count, 0), stats: m.stats, words: w };
})));
