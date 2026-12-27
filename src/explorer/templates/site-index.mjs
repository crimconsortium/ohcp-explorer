// Builds the passage search index from records written by `explorer site build`. Run from a folder where pagefind is installed.
import { createIndex, close } from "pagefind";
import { readFileSync } from "node:fs";
const [records, out] = process.argv.slice(2);
const { index, errors } = await createIndex({});
if (errors.length) throw new Error(errors.join("; "));
for (const r of JSON.parse(readFileSync(records, "utf8"))) {
  const res = await index.addCustomRecord({ url: r.url, content: r.content, language: "en", meta: r.meta, filters: r.filters });
  if (res.errors.length) throw new Error(res.errors.join("; "));
}
const w = await index.writeFiles({ outputPath: out });
if (w.errors.length) throw new Error(w.errors.join("; "));
await close();
