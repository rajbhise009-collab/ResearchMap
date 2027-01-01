// COinS: a paper's bibliographic facts in an empty <span class="Z3988">, so Zotero and similar tools can save the source
// paper from our page. It describes the paper, never ResearchMap's own record of it. Only fields we hold are written.
import { bareDoi } from "./doi";
import type { PaperLike } from "./exports";
import { cleanTitle } from "./text";

const real = (s: unknown): s is string => typeof s === "string" && !!s.trim() && !["undefined", "null", "NaN"].includes(s.trim());

/** The OpenURL (KEV) string for the span's title, or null when there is no title to save. */
export function coins(p: PaperLike): string | null {
  const title = cleanTitle(p.title);
  if (!real(title)) return null;
  const doi = bareDoi(p.doi);
  const kv: Array<[string, string]> = [["ctx_ver", "Z39.88-2004"], ["rft_val_fmt", "info:ofi/fmt:kev:mtx:journal"]];
  if (real(p.venue)) kv.push(["rft.genre", "article"], ["rft.jtitle", p.venue.trim()]);
  kv.push(["rft.atitle", title]);
  if (Number.isFinite(p.year as number)) kv.push(["rft.date", String(p.year)]);
  for (const a of p.authors ?? []) if (real(a)) kv.push(["rft.au", a.trim()]);
  if (real(doi)) kv.push(["rft_id", `info:doi/${doi}`]);
  return kv.map(([k, v]) => `${k}=${encodeURIComponent(v)}`).join("&");
}
