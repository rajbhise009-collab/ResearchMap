// Build time: the title of every flagged pair without one of its own, in every library, by result slug (lib/pairTitle.ts).
import fs from "fs";
import path from "path";
import { namePairs, unnamedPair, type PairPaper } from "./pairTitle";

const DATA = path.join(process.cwd(), "public", "data");
const read = (rel: string) => JSON.parse(fs.readFileSync(path.join(DATA, rel), "utf8"));
type Row = { library: string; title: string; verdict: string | null; result_path: string | null };
export const slugOf = (resultPath: string | null) => (resultPath ?? "").replace(/^\/gap\/|\/$/g, "");

let names: Map<string, string> | null = null;
function all(): Map<string, string> {
  if (names) return names;
  names = new Map();
  if (!fs.existsSync(path.join(DATA, "questions", "index.json"))) return names;
  const rows = (read("questions/index.json").items as Row[]).filter((r) => unnamedPair(r.verdict, r.title));
  for (const l of read("libraries.json").libraries as Array<{ slug: string; snapshot_path: string }>) {
    const mine = rows.filter((r) => r.library === l.slug).map((r) => ({ slug: slugOf(r.result_path), verdict: r.verdict, title: r.title }));
    if (!mine.length) continue;
    const base = l.snapshot_path.replace(/^\/data\/?/, "");
    const papers = new Map((read(path.join(base, "papers.json")).items as Array<PairPaper & { wid: string }>).map((p) => [p.wid.toUpperCase(), p]));
    for (const [s, t] of namePairs(mine, (w) => papers.get(w))) names.set(s, t);
  }
  return names;
}
/** The pair's own title, or the line the data gave. */
export const pairName = (slug: string, title: string) => all().get(slug) ?? title;
