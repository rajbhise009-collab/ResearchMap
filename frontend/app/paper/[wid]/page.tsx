import "../../components/pages.css";   // styles for every page except home (first paint)
import type { Metadata } from "next";
import {
  allPaperWidsAcrossLibraries, ownersOf, paperPageTitles, primaryOwner, readFromLibrary,
} from "../../../lib/data";
import { pageMeta, clipTitle, usable, withTail, TITLE_MAX } from "../../../lib/meta";
import { recordsOfPaper, isCountedStatus } from "../../../lib/related";
import RecordLinks from "../../components/RecordLinks";
import { SectionCrumbsLd } from "../../components/CrumbsLd";
import { cleanTitle } from "../../../lib/text";
import { plain } from "../../../lib/plainIds";
import PaperDetailClient from "./PaperDetailClient";
import JsonLd from "../../components/JsonLd";
import { SITE_URL } from "../../../lib/site";
import StatusChange, { type StatusChangeRecord } from "../../components/StatusChange";
import { PaperRetractionFlag, type PaperRetraction } from "../../components/RetractionFlag";
import type { PaperDetail as PaperDetailData } from "../../../lib/types";

export function generateStaticParams() {
  return allPaperWidsAcrossLibraries().map((wid) => ({ wid }));
}

interface PaperRecord {
  title?: string | null; year?: number | string | null; venue?: string | null;
  authors?: string[] | null;
  abstract_only?: boolean;
  claims?: Array<{ text: string }>;
  status_change?: StatusChangeRecord;
  retraction?: PaperRetraction;
  not_verified?: { field: string; value: unknown; reason: string }[];
}

// Built from data at build time: the owning library's own record.
export async function generateMetadata(props: { params: Promise<{ wid: string }> }): Promise<Metadata> {
  const params = await props.params;
  const lib = primaryOwner("paper", params.wid);
  if (!lib) return {};
  const p = readFromLibrary<PaperRecord>(lib, `paper/${params.wid}.json`);
  const title = p.title || params.wid;
  const tail = lib.not_advice_note
    ? "Research-literature analysis, not dietary or medical advice." : "";
  const claim = p.claims?.map((c) => c.text).find(usable);
  return pageMeta({
    title: paperPageTitles((s, n) => clipTitle(cleanTitle(s), n), TITLE_MAX).get(params.wid) ?? title, ownWords: true,
    // The title already names the paper, so the snippet says what it reports. The not-advice tail is never clipped.
    description: withTail(claim ? `This ${p.year ? `${p.year} ` : ""}paper reports, as extracted: ${plain(claim)}`
      : `Claims, stated limits and suggested next steps read from the ${p.abstract_only ? "abstract" : "full text"} of ${cleanTitle(title)}`,
      tail || `In the ${lib.name} library.`),
    path: `/paper/${params.wid}/`,
    librarySlug: lib.slug,
  });
}

export default async function PaperDetail(props: { params: Promise<{ wid: string }> }) {
  const params = await props.params;
  const lib = primaryOwner("paper", params.wid);
  const rec = lib ? readFromLibrary<PaperRecord>(lib, `paper/${params.wid}.json`) : undefined;
  const change = rec?.status_change;
  const retraction = rec?.retraction;
  const records = recordsOfPaper(params.wid), counted = records.filter((r) => isCountedStatus(r.status)).length;
  const doi = (rec as { doi?: string | null } | undefined)?.doi;
  return (
    <>
      {rec?.title && (
        <JsonLd data={{
          "@context": "https://schema.org", "@type": "ScholarlyArticle", name: cleanTitle(rec.title),
          ...(rec.year ? { datePublished: String(rec.year) } : {}),
          ...(doi ? { identifier: `https://doi.org/${doi.replace(/^https?:\/\/(dx\.)?doi\.org\//, "")}` } : {}),
          ...(rec.venue ? { isPartOf: { "@type": "Periodical", name: rec.venue } } : {}),
          ...(rec.authors?.length ? { author: rec.authors.map((name) => ({ "@type": "Person", name })) } : {}),
          url: `${SITE_URL}/paper/${params.wid}/`,
        }} />
      )}
      <SectionCrumbsLd section="paper" heading={rec?.title || params.wid} path={`/paper/${params.wid}/`} />
      {retraction && <PaperRetractionFlag flag={retraction} />}
      {change && <StatusChange change={change} what="paper" />}
      {rec?.not_verified && rec.not_verified.length > 0 && (
        <p className="small muted" data-not-verified={rec.not_verified.length}>
          Not verified: {rec.not_verified.length} value{rec.not_verified.length === 1 ? " was" : "s were"} read
          from this paper but withheld, because code could not find {rec.not_verified.length === 1 ? "it" : "them"} in
          the paper&rsquo;s text ({rec.not_verified.map((w) => w.field.replace(/_/g, " ")).join(", ")}).
        </p>
      )}
      <PaperDetailClient wid={params.wid}
                         owners={ownersOf("paper", params.wid)}
                         questions={records.length > 0 ? (
                           <section id="questions" className="block" aria-labelledby="questions-h">
                             <h2 id="questions-h">{counted ? "Questions this paper is part of" : "Where this paper came up"}</h2>
                             <RecordLinks items={records.slice(0, 6)} />
                             {records.length > 6 && <p className="small muted">{records.length - 6} more record{records.length === 7 ? "" : "s"} on this site name{records.length === 7 ? "s" : ""} this paper.</p>}
                           </section>) : null}
                         initial={lib ? { data: rec as unknown as PaperDetailData, library: lib } : null} />
    </>
  );
}
