// sitemap.xml, generated at build from the snapshots: every library's gap
// and paper pages (by canonical URL, no ?lib duplicates), the listing
// pages, the trust pages and the findings notes. Trailing slashes match the
// static export.
import type { MetadataRoute } from "next";
import {
  allOpportunitySlugsAcrossLibraries, allPaperWidsAcrossLibraries, getFindings,
  getSiteFacts, primaryOwner,
} from "../lib/data";
import { absUrl } from "../lib/site";
import { getBriefs } from "../lib/briefs";
import { getRecords } from "../lib/records";
import { recordChanged } from "../lib/mainPages";
import { TOPICS } from "../lib/topics";
import { hiddenPaper } from "../lib/emptyPapers";
import { librarySlugs } from "../lib/libraryBundle";

export const dynamic = "force-static";

export default function sitemap(): MetadataRoute.Sitemap {
  const built = new Map(getSiteFacts().libraries.map((l) => [l.slug, l.built]));
  const when = (slug?: string | null) => {
    const d = slug ? built.get(slug) : null;
    return d ? new Date(`${d}T00:00:00Z`) : undefined;
  };
  const statics = ["/", "/gaps/", "/papers/", "/library/", "/about/", "/method/",
                   "/privacy/", "/terms/", "/contact/", "/updates/", "/overview/", "/explore/", "/documentation/", "/check/", "/dataset/", "/debate/"];
  return [
    ...statics.map((p) => ({ url: absUrl(p) })),
    ...librarySlugs().map((s) => ({ url: absUrl(`/library/${s}/`), lastModified: when(s) })),
    ...librarySlugs().map((s) => ({ url: absUrl(`/papers/${s}/`), lastModified: when(s) })),
    { url: absUrl("/briefs/") },
    { url: absUrl("/questions/") },
    { url: absUrl("/accuracy/") },
    ...getRecords().map((r) => ({ url: absUrl(`/q/${r.qid}/`), lastModified: recordChanged(r.qid) })),
    { url: absUrl("/matrix/") },
    { url: absUrl("/topics/") },
    ...TOPICS.map((t) => ({ url: absUrl(`/topics/${t.slug}/`), lastModified: t.updated })),
    ...getBriefs().map((b) => ({ url: absUrl(`/briefs/${b.slug}/`) })),
    ...getFindings().map((f) => ({ url: absUrl(`/findings/${f.slug}/`) })),
    ...allOpportunitySlugsAcrossLibraries().map((s) => ({
      url: absUrl(`/gap/${s}/`), lastModified: when(primaryOwner("opportunity", s)?.slug) })),
    ...allPaperWidsAcrossLibraries().filter((w) => !hiddenPaper(w)).map((w) => ({
      url: absUrl(`/paper/${w}/`), lastModified: when(primaryOwner("paper", w)?.slug) })),
  ];
}
