import "../../components/pages.css";   // styles for every page except home (first paint)
import type { Metadata } from "next";
import {
  allPaperWidsAcrossLibraries, namesakePapers, ownersOf, paperPageTitles, primaryOwner, readFromLibrary,
} from "../../../lib/data";
import { pageMeta, clipTitle, usable, withTail, TITLE_MAX } from "../../../lib/meta";
import { recordsOfPaper, isCountedStatus, firstRecords, type LinkedRecord } from "../../../lib/related";
import { plain as plainTitle } from "../../../lib/records";
import { TOPICS } from "../../../lib/topics";
import { hiddenPaper } from "../../../lib/emptyPapers";
import FirstStep from "../../components/FirstStep";
import NextThree, { IDEA_STEP } from "../../components/NextThree";
import Coins from "../../components/Coins";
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

const start = new Map<string, LinkedRecord[]>();
/** A library's first three records, worked out once for all of its papers. */
const startOf = (slug: string) => { if (!start.has(slug)) start.set(slug, firstRecords(slug, 3)); return start.get(slug)!; };

/** The topic page that quotes a paper, if one does: it answers in plain words, so it is what to open first. */
const QUOTED_ON = new Map([...TOPICS].reverse().flatMap((t) => t.sides.flatMap((s) => s.papers.map((p) => [p.wid, t] as const))));

/** What a record is to the paper it names, and what opening it shows. */
const STEP: Partial<Record<LinkedRecord["status"], [string, string]>> = {
  real: ["This paper is part of a disagreement", "See both sides"],
  open: ["A question linked to this paper is still open", "See the question"],
  limit: ["This paper shares a limit with others", "See the limit"],
};

interface PaperRecord {
  title?: string | null; year?: number | string | null; venue?: string | null;
  authors?: string[] | null; n_authors?: number | null; doi?: string | null;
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
  const claim = namesakePapers().has(params.wid) ? undefined : p.claims?.map((c) => c.text).find(usable);
  // who and when come first: two papers with almost the same title or finding still get a snippet of their own
  const who = p.authors?.[0], n = Math.max(p.n_authors ?? 0, p.authors?.length ?? 0), when = p.year ? ` (${p.year})` : "";
  const by = who ? `${who}${n > 1 ? " and others" : ""}${when}` : `This ${p.year ? `${p.year} ` : ""}paper`;
  return { ...(hiddenPaper(params.wid) ? { robots: { index: false, follow: true } } : {}), ...pageMeta({
    title: paperPageTitles((s, n) => clipTitle(cleanTitle(s), n), TITLE_MAX).get(params.wid) ?? title, ownWords: true,
    // The title already names the paper, so the snippet says what it reports. The not-advice tail is never clipped.
    description: withTail(claim ? `${by} ${who && n > 1 ? "report" : "reports"}, as extracted: ${plain(claim)}`
      : `${by}: ${cleanTitle(title)}`,
      tail || `In the ${lib.name} library.`),
    path: `/paper/${params.wid}/`,
    librarySlug: lib.slug,
  }) };
}

export default async function PaperDetail(props: { params: Promise<{ wid: string }> }) {
  const params = await props.params;
  const lib = primaryOwner("paper", params.wid);
  const rec = lib ? readFromLibrary<PaperRecord>(lib, `paper/${params.wid}.json`) : undefined;
  const change = rec?.status_change;
  const retraction = rec?.retraction;
  const records = recordsOfPaper(params.wid), counted = records.filter((r) => isCountedStatus(r.status)).length;
  const doi = rec?.doi;
  const main = records.find((r) => r.status === "real" || r.status === "open");
  const quotedOn = QUOTED_ON.get(params.wid), opened = quotedOn ? undefined : main;
  const more = records.find((r) => r === main && r !== opened) ?? records.find((r) => r !== opened && STEP[r.status])
    ?? (lib ? startOf(lib.slug).find((r) => r.qid !== opened?.qid) : undefined);
  const first = lib && (quotedOn
    ? <FirstStep says="ResearchMap lists what this paper reports, the limits it states and the questions it is part of."
                 kind="This paper is quoted in a short answer" title={quotedOn.question} go="Read the short answer" href={`/topics/${quotedOn.slug}/`} />
    : main
    ? <FirstStep says="ResearchMap lists what this paper reports, the limits it states and the questions it is part of."
                 kind={STEP[main.status]![0]} title={plainTitle(main.title)} go={STEP[main.status]![1]} href={`/q/${main.qid}/`} />
    : <FirstStep says="ResearchMap lists what this paper reports, the limits it states and what it suggests studying next."
                 kind="From the same library" title="Open questions and disagreements between papers" go="See them" href={`/questions/?lib=${lib.slug}`} />);
  const tail = lib && (
    <NextThree steps={[
      ...(more ? [{ href: `/q/${more.qid}/`, title: plainTitle(more.title), note: `${STEP[more.status] && records.includes(more) ? "Also linked to this paper" : "From the same library"}.` }] : []),
      { href: `/library/${lib.slug}/`, title: `The ${lib.name} library`, note: `A map of ${lib.n_papers} papers and what they leave open.` },
      IDEA_STEP,
    ]} />);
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
      {rec && <Coins paper={{ wid: params.wid, title: rec.title, year: Number(rec.year) || null, venue: rec.venue, doi, authors: rec.authors }} />}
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
                         first={first} tail={tail}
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
