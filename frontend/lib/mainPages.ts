// The pages /sitemap-main.xml lists: the ones a search engine should read first. /sitemap.xml still lists every page.
// Records: open questions, recurring limits and disagreements that stand, as counted on the site. Pairs set aside, less
// sure, duplicates, not yet checked, and records no longer listed are left out. Build time only.
import { getBriefs } from "./briefs";
import { getFindings, getSiteFacts } from "./data";
import { librarySlugs } from "./libraryBundle";
import { TOPICS } from "./topics";
import { getRecord, getRecords, statusOf } from "./records";

/** The site's main pages, in sitemap.xml too. */
export const MAIN_PATHS = ["/", "/gaps/", "/papers/", "/library/", "/about/", "/method/", "/privacy/", "/terms/", "/contact/",
  "/updates/", "/overview/", "/explore/", "/documentation/", "/check/", "/briefs/", "/questions/", "/accuracy/", "/matrix/", "/topics/", "/debate/", "/dataset/"];

/** The day a question record last changed: the latest date in its own history. */
export function recordChanged(qid: string): string | undefined {
  return latest(getRecord(qid).history.map((e) => e.date));
}
const latest = (dates: Array<string | null | undefined>) => dates.filter((d): d is string => /^\d{4}-\d{2}-\d{2}/.test(d ?? "")).map((d) => d.slice(0, 10)).sort().pop();

export interface MainPage { path: string; /** YYYY-MM-DD, only where the data records a real date */ changed?: string }

export function mainPages(): MainPage[] {
  const changed = new Map<string, string | undefined>(getSiteFacts().libraries.map((l) => [l.slug, latest([l.built])]));
  const records = getRecords().filter((r) => ["open", "limit", "real"].includes(statusOf(r))).map((r) => {
    const day = recordChanged(r.qid);
    changed.set(r.library, latest([changed.get(r.library), day]));        // its library's page lists it
    return { path: `/q/${r.qid}/`, changed: day };
  });
  return [
    ...MAIN_PATHS.map((path) => ({ path })),
    ...librarySlugs().map((s) => ({ path: `/library/${s}/`, changed: changed.get(s) })),
    ...getBriefs().map((b) => ({ path: `/briefs/${b.slug}/` })),
    ...getFindings().map((f) => ({ path: `/findings/${f.slug}/` })),
    ...TOPICS.map((t) => ({ path: `/topics/${t.slug}/`, changed: t.updated })),
    ...records,
  ];
}
