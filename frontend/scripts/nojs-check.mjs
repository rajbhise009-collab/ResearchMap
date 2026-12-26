// No-JavaScript check on the built site (frontend/out): every library,
// question record, paper and result page carries its full content in the
// static HTML. Scripts (including the framework's data payload) are removed
// first, so only what a reader without JavaScript sees is checked. One test
// per page type; exit 1 on any failure. Runs after `next build`.
//
//   node scripts/nojs-check.mjs
import fs from "fs";
import path from "path";

const FE = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const DATA = path.join(FE, "public", "data");
const OUT = process.env.NOJS_OUT || path.join(FE, "out");
const read = (p) => JSON.parse(fs.readFileSync(p, "utf8"));
const errors = [];
const counts = {};

const ent1 = (t) => t.replace(/&amp;/g, "&").replace(/&#x27;/g, "'").replace(/&quot;/g, '"')
  .replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&nbsp;/g, " ");
// until stable: a few source titles carry an entity already ("Q&amp;A")
const ent = (t) => { let a = t, b = ent1(t); while (a !== b) { a = b; b = ent1(b); } return b; };
/** The text a reader without JavaScript sees. */
function visible(file) {
  const raw = fs.readFileSync(file, "utf8");
  const body = raw.replace(/<script\b[\s\S]*?<\/script>/gi, " ").replace(/<style\b[\s\S]*?<\/style>/gi, " ")
    .replace(/<template\b[\s\S]*?<\/template>/gi, " ");
  return ent(body.replace(/<[^>]+>/g, " ")).replace(/\s+/g, " ");
}
// as the pages show a title (lib/text.ts cleanTitle): markup some source titles carry ("<i>…</i>") is dropped
const norm = (s) => ent(String(s || "")).replace(/<\/?[a-z][a-z0-9]*(\s[^<>]*)?>/gi, " ").replace(/\s+/g, " ").trim();
const snippet = (s, n = 50) => norm(s).slice(0, n);
// as the pages show it (lib/plainIds.ts): internal ids become plain paper ids
const plain = (s) => String(s || "").replace(/\bopenalex:(W\d+)(?::[a-z]\d+)?/gi, "$1");

function test(type, url, file, mustContain) {
  counts[type] = (counts[type] || 0) + 1;
  if (!fs.existsSync(file)) { errors.push(`${type} ${url}: no page`); return; }
  const raw = fs.readFileSync(file, "utf8").replace(/<script\b[\s\S]*?<\/script>/gi, " ");
  const t = visible(file);
  if (/class="[^"]*\b(loading-state|skel-[a-z-]+)\b/.test(raw) || /\bLoading\b/.test(t))
    errors.push(`${type} ${url}: shows a loading state without JavaScript`);
  for (const s of mustContain) if (s && !t.includes(snippet(s))) errors.push(`${type} ${url}: missing "${snippet(s)}"`);
}

const libs = read(path.join(DATA, "libraries.json")).libraries;
const dirOf = (l) => (l.snapshot_path === "/data" ? DATA : path.join(DATA, l.snapshot_path.replace(/^\/data\//, "")));

// 1. library pages: /library/<slug>/ (and /library/, the default library)
for (const l of libs) {
  const st = read(path.join(dirOf(l), "stats.json"));
  test("library", `/library/${l.slug}/`, path.join(OUT, "library", l.slug, "index.html"),
       [l.name, `It holds ${st.papers} papers`, "What the tool found", l.not_advice_note]);
}
const def = libs.find((l) => l.slug === read(path.join(DATA, "libraries.json")).default_slug) || libs[0];
test("library", "/library/", path.join(OUT, "library", "index.html"), [def.name, "What the tool found"]);

// 2. question records. A pair without a title of its own is named by its two papers (lib/pairTitle.ts), so both must be on the page.
const titleOf = new Map(libs.flatMap((l) => read(path.join(dirOf(l), "papers.json")).items.map((p) => [p.wid.toUpperCase(), p.title ?? ""])));
const pairs = new Map(read(path.join(DATA, "questions", "index.json")).items.filter((r) => r.verdict === "unaudited"
  || (["artifact", "duplicate"].includes(r.verdict) && /two papers (disagree on the finding|may disagree)/i.test(r.title))).map((r) => {
  const slug = r.result_path.replace(/^\/gap\/|\/$/g, "");
  const names = [...slug.matchAll(/openalex-(w\d+)/g)].map((m) => titleOf.get(m[1].toUpperCase()));
  if (names.length !== 2 || names.some((n) => !n)) errors.push(`question record /q/${r.qid}/: its two papers are not in the library`);
  return [slug, [r.verdict === "unaudited" ? "Not yet checked: “" : /^less sure:/i.test(r.title) ? "Possible disagreement (less sure): “" : "Set aside: “", ...names.map((n) => "“" + plain(n).replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim().slice(0, 15))]];
}));
for (const r of read(path.join(DATA, "questions", "index.json")).items) {
  test("question record", `/q/${r.qid}/`, path.join(OUT, "q", r.qid, "index.html"),
       [...(pairs.get((r.result_path ?? "").replace(/^\/gap\/|\/$/g, "")) ?? [plain(r.title)]), `Record ${r.qid}`, "History", "The papers"]);
}

// every question record (except disagreements not found to be real) has its own share image; every image there is, its page points to
const ogq = fs.existsSync(path.join(FE, "public", "og", "q", "manifest.json"))
  ? read(path.join(FE, "public", "og", "q", "manifest.json")) : {};
for (const r of read(path.join(DATA, "questions", "index.json")).items) {
  if (r.kind === "disagreement" && r.verdict !== "genuine" && !ogq[r.qid]) continue;   // not reviewed yet or set aside: its library's image
  if (!ogq[r.qid] || !fs.existsSync(path.join(FE, "public", "og", "q", `${r.qid}.jpg`)))
    errors.push(`share image: none for ${r.qid} (python tools/og/make_record_images.py)`);
  const f = path.join(OUT, "q", r.qid, "index.html");
  if (fs.existsSync(f) && !fs.readFileSync(f, "utf8").includes(`/og/q/${r.qid}.jpg`))
    errors.push(`share image: /q/${r.qid}/ does not point to its image`);
}

// 3. papers and 4. results, from the owning library's own files
const seenP = new Set(), seenG = new Set();
for (const l of libs) {
  const d = dirOf(l);
  for (const f of fs.existsSync(path.join(d, "paper")) ? fs.readdirSync(path.join(d, "paper")) : []) {
    const wid = f.replace(/\.json$/, "");
    if (seenP.has(wid)) continue;
    seenP.add(wid);
    const p = read(path.join(d, "paper", f));
    test("paper", `/paper/${wid}/`, path.join(OUT, "paper", wid, "index.html"),
         [plain(p.title), p.consumer?.claims_label, plain(p.claims?.[0]?.text)]);
  }
  for (const f of fs.existsSync(path.join(d, "opportunity")) ? fs.readdirSync(path.join(d, "opportunity")) : []) {
    const slug = f.replace(/\.json$/, "");
    if (seenG.has(slug)) continue;
    seenG.add(slug);
    const o = read(path.join(d, "opportunity", f));
    test("result", `/gap/${slug}/`, path.join(OUT, "gap", slug, "index.html"), pairs.get(slug) ?? [plain(o.consumer?.headline)]);
  }
}

// 5. every library's whole paper list is in the HTML of its own page, and /papers/ links to each of them
for (const l of libs) {
  const items = read(path.join(dirOf(l), "papers.json")).items;
  const missing = [];
  const t = visible(path.join(OUT, "papers", l.slug, "index.html"));
  counts["paper list"] = (counts["paper list"] || 0) + 1;
  for (const it of items) if (it.title && !t.includes(snippet(plain(it.title)))) missing.push(it.title);
  if (missing.length) errors.push(`paper list /papers/${l.slug}/: ${missing.length} of ${items.length} papers missing, e.g. "${snippet(missing[0])}"`);
  if (l.not_advice_note && !t.includes(snippet(l.not_advice_note)))
    errors.push(`paper list /papers/${l.slug}/: its note is missing`);
}
{
  const raw = fs.readFileSync(path.join(OUT, "papers", "index.html"), "utf8");
  if (/Loading the paper list/.test(raw.replace(/<script\b[\s\S]*?<\/script>/gi, " ")))
    errors.push("paper list /papers/: still ships 'Loading the paper list'");
  for (const l of libs) if (!raw.includes(`/papers/${l.slug}/"`)) errors.push(`paper list /papers/: no link to /papers/${l.slug}/`);
}

for (const t of ["library", "question record", "paper", "result", "paper list"]) {
  const n = counts[t] || 0;
  const bad = errors.filter((e) => e.startsWith(t + " ")).length;
  console.log(`[${bad ? "FAIL" : "PASS"}] no-JS ${t} pages: ${n - Math.min(n, bad)} of ${n} carry their full content`);
  if (!n) errors.push(`${t}: no pages checked`);
}
if (errors.length) {
  console.error(`nojs-check: ${errors.length} failure(s)`);
  for (const e of errors.slice(0, 30)) console.error("  - " + e);
  process.exit(1);
}
