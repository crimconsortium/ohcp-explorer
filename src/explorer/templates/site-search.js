// Passage search for the public site. Each passage is its own record in a Pagefind index, built in the browser's own files: no server, no tracking.
// Pagefind matches every word, so long questions would find nothing. Here common words are dropped, each remaining word is searched,
// and passages are ranked by how many of the words they hold, rarer words counting more. Quoted phrases must match exactly.
const STOP = new Set(["a","about","after","all","also","am","an","and","any","anybody","anyone","are","as","at","be","because","been","before","being","but","by","can","could","did","do","does","doing","done","for","from","get","got","had","has","have","he","her","him","his","how","i","if","in","into","is","it","its","just","like","me","more","most","my","no","not","of","on","one","or","our","out","over","said","say","says","she","should","so","some","someone","speak","talk","tell","than","that","the","their","them","then","there","these","they","this","those","through","to","too","up","us","was","we","were","what","when","where","which","who","whom","whose","why","will","with","would","you","your"]);
const $ = s => document.querySelector(s), esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let pf, total = 0;
async function ready() {
  if (!pf) { pf = await import(new URL("pagefind/pagefind.js", document.baseURI).href); await pf.init(); total = (await pf.search(null, { filters: {} })).unfilteredResultCount || 14000; }
  return pf;
}
export function parse(q) {
  const phrases = (q.match(/"[^"]+"/g) || []).map(p => p.trim());
  const words = [...new Set((q.replace(/"[^"]*"?/g, " ").toLowerCase().match(/[\p{L}\p{N}'-]+/gu) || []).map(w => w.replace(/'s$/, "")).filter(w => w.length > 1 && !STOP.has(w)))];
  return { phrases, words };
}
export async function rank(q) {
  const p = await ready(), { phrases, words } = parse(q);
  if (!phrases.length && !words.length) return { used: [], hits: [] };
  const score = new Map(), keep = new Map();
  const add = (r, s) => { score.set(r.id, (score.get(r.id) || 0) + s); keep.set(r.id, r); };
  if (phrases.length) {                         // a phrase must be there; other words only change the order
    const must = await p.search([...phrases, ...words].join(" "));
    must.results.forEach((r, i) => add(r, 1 + 1 / (i + 1)));
  } else {
    const lists = await Promise.all(words.map(w => p.search(w)));
    lists.forEach(l => {
      const idf = Math.log(1 + total / (l.results.length + 1)), top = l.results.length ? l.results[0].score : 1;
      l.results.forEach((r, i) => {           // past the best 3,000 a match is listed and counted, but does not change the order
        add(r, i < 3000 ? idf * (0.5 + 0.5 * r.score / top) : 1e-6);
      });
    });
  }
  const hits = [...score.entries()].sort((a, b) => b[1] - a[1]).map(([id]) => keep.get(id));
  return { used: [...phrases, ...words], hits };
}
// Every result, not only those on screen, as a spreadsheet file made in the visitor's browser.
// Excel reads a cell that starts with = + - or @ as a formula, so those get an apostrophe in front.
const cell = v => { const s = String(v ?? "").replace(/^[=+\-@\t\r]/, "'$&"); return /[",\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
async function download(q, { used, hits }) {
  const r = await fetch(new URL("passages.json", document.baseURI), { cache: "no-cache" });
  if (!r.ok) throw new Error("passages.json: " + r.status);
  const all = await r.json(), lines = [["rank", "exact_words_found", ...all.columns, "search", "credit"]];
  // The search also finds related forms (court for courts) and, for a word in no interview, a shorter one. This column says what is really there.
  const plain = s => s.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim(), terms = used.map(u => [u, ` ${plain(u)} `]), who = all.columns.indexOf("speaker"), text = all.columns.indexOf("text");
  hits.forEach((h, i) => {
    const row = all.rows[h.id]; if (!row) throw new Error("No passage " + h.id);      // never a file that is quietly short
    lines.push([i + 1, terms.filter(t => ` ${plain(row[who])} | ${plain(row[text])} `.includes(t[1])).map(t => t[0]).join(" "), ...row, q, all.credit]);
  });
  const url = URL.createObjectURL(new Blob(["\ufeff" + lines.map(l => l.map(cell).join(",")).join("\r\n") + "\r\n"], { type: "text/csv;charset=utf-8" }));
  const a = document.createElement("a"), d = new Date(), two = n => String(n).padStart(2, "0");
  a.href = url; a.download = [all.name, "search", used.join(" ").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, "-").replace(/^-|-$/g, "").slice(0, 60), `${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())}`].join("-") + ".csv";
  document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 60000);
}
async function show(q, limit = 20) {
  const out = $("#out"); out.innerHTML = `<p class="hint">Searching.</p>`;
  const found = await rank(q), { used, hits } = found;
  if (!used.length) { out.innerHTML = `<p>Type a word or two to search.</p>`; return; }
  const save = `<span class="get"><button class="save" type="button">Download ${hits.length === 1 ? "the 1 result" : `all ${hits.length.toLocaleString()} results`} (CSV)</button><span class="hint" role="status"></span></span>`;
  const per = new Map(), pick = [];
  for (const h of hits) { if (pick.length >= limit) break; const d = await h.data(), k = d.meta.interview, n = per.get(k) || 0; if (n >= 3) continue; per.set(k, n + 1); pick.push(d); }
  out.innerHTML = `<p class="hint">Searched for: ${esc(used.join(" "))}. ${hits.length.toLocaleString()} passages contain ${used.length > 1 ? "at least one of these" : "it"}; showing the best ${pick.length}, at most three from any one interview.</p>` + (hits.length ? save : "")
    + (pick.length ? pick.map(d => `<article class="hit"><h3><a href="${esc(d.url.replace(/^\//, ""))}">${esc(d.meta.title)}</a>${d.meta.role && d.meta.role !== "interviewee" && d.meta.role !== "panelist" ? ` <span class="role">${esc(d.meta.role)}</span>` : ""}</h3>
      <p class="meta">${esc(d.meta.interview)} interview</p><p class="ex">${d.excerpt}</p></article>`).join("") : `<p>No passages match. Try other words, or browse the interviews.</p>`)
    + (hits.length ? `<div class="after">${hits.length > pick.length && pick.length >= limit ? `<button id="more" type="button">Show more</button>` : ""}${save}</div>` : "");
  out.querySelectorAll(".save").forEach(b => b.onclick = async () => {
    const label = b.textContent, msg = b.nextElementSibling; b.disabled = true; b.textContent = "Preparing the file"; msg.textContent = "";
    try { await download(q, found); } catch (e) { console.error(e); msg.textContent = "The download did not work. Reload the page and try again."; }
    b.disabled = false; b.textContent = label;
  });
  const m = $("#more"); if (m) m.onclick = () => show(q, limit + 20);
}
window.explorerRank = async q => (await Promise.all((await rank(q)).hits.slice(0, 200).map(h => h.data()))).map(d => d.url);
document.addEventListener("DOMContentLoaded", () => {
  const f = $("#sf"); if (!f) return;
  f.addEventListener("submit", e => { e.preventDefault(); const q = $("#q").value.trim(); history.replaceState(null, "", q ? "?q=" + encodeURIComponent(q) : location.pathname); show(q); });
  const q = new URLSearchParams(location.search).get("q"); if (q) { $("#q").value = q; show(q); }
});
