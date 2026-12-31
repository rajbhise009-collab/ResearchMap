import { pairName } from "../../../lib/pairNames";
import "../../components/pages.css";   // styles for every page except home (first paint)
import "../../components/launch.css";
import type { Metadata } from "next";
import {
  allOpportunitySlugsAcrossLibraries, clippedTitleCollisions, duplicateGapHeadlines, GAP_HEAD, ownersOf,
  primaryOwner, readFromLibrary,
} from "../../../lib/data";
import { createHash } from "node:crypto";
import { pageMeta, clipTitle, withTail } from "../../../lib/meta";
import { SectionCrumbsLd } from "../../components/CrumbsLd";
import GapDetailClient, { type OpportunityLike } from "./GapDetailClient";
import StatusChange, { type StatusChangeRecord } from "../../components/StatusChange";
import { ResultRetractionFlag, type ResultRetraction } from "../../components/RetractionFlag";
import { recordForResult, getRecord, hasShareImage, longDate, plain, statusOf } from "../../../lib/records";
import Link from "next/link";
import StatusLine from "../../components/StatusLine";
import FaceOff from "../../components/FaceOff";
import EffectSizes from "../../components/EffectSizes";
import { readEffects } from "../../../lib/effects";
import PaperWords, { TitleBy } from "../../components/PaperWords";
import { CheckLink } from "../../components/CheckLink";
import EvidenceTrail from "../../components/EvidenceTrail";
import { evidenceFor } from "../../../lib/evidence";
import { paperInfo, gapTrace } from "../../../lib/survey";
import GapTrace from "../../components/GapTrace";

export function generateStaticParams() {
  return allOpportunitySlugsAcrossLibraries().map((slug) => ({ slug }));
}

interface GapRecord {
  consumer: { headline: string; headline_full?: string; headline_is_quoted?: boolean; kind: string; kind_id?: string; paper_count?: number; title_by?: "ai"; paper_words?: string };
  supporting_papers?: unknown[];
  a_paper_id?: string; b_paper_id?: string; a_text?: string; b_text?: string;
  evidence_trail?: Array<{ kind: string; paper_id?: string | null; text?: string | null }>;
  title_by?: "ai"; paper_words?: string;   // written by the title step when it has run; absent until then
  status_change?: StatusChangeRecord;
  retraction_flag?: ResultRetraction;
}

/** For a headline shared by several cards: a short tag that tells them apart in a tab or a search result, since a
 *  whole title is at most 70 characters: the card's question-record id, or a 6-character hash of its address. */
function distinguisher(slug: string): string {
  return recordForResult(slug) ?? createHash("sha1").update(slug).digest("hex").slice(0, 6);
}

/** The result's own file; a pair nobody has checked is named by its two papers. */
function readGap(lib: Parameters<typeof readFromLibrary>[0], slug: string): GapRecord {
  const o = readFromLibrary<GapRecord>(lib, `opportunity/${slug}.json`);
  const headline = pairName(slug, o.consumer.headline);
  return headline === o.consumer.headline ? o : { ...o, consumer: { ...o.consumer, headline, headline_full: undefined } };
}

// Built from data at build time: the owning library's own record.
export async function generateMetadata(props: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const params = await props.params;
  const lib = primaryOwner("opportunity", params.slug);
  if (!lib) return {};
  const o = readGap(lib, params.slug);
  const qid = recordForResult(params.slug);
  const n = o.consumer.paper_count ?? o.supporting_papers?.length ?? (o.a_paper_id ? 2 : 0);
  const tail = lib.not_advice_note
    ? "Research-literature analysis, not dietary or medical advice."
    : "A starting point to check against the papers, not a verdict.";
  // The whole title is kept within 70 characters. Cards that would read the same get a short tag at the end.
  const head = duplicateGapHeadlines().has(o.consumer.headline) || clippedTitleCollisions(clipTitle).has(o.consumer.headline)
    ? `${clipTitle(o.consumer.headline, GAP_HEAD)} ${distinguisher(params.slug)}`
    : o.consumer.headline;
  return pageMeta({
    title: head, ownWords: true, shareTitle: o.consumer.headline,
    // The advice/verdict tail is never clipped; only the body is.
    description: withTail(o.consumer.headline, `From ${n} paper${n === 1 ? "" : "s"} (${distinguisher(params.slug)}). ${tail}`),
    path: `/gap/${params.slug}/`,
    librarySlug: lib.slug,
    ...(qid && hasShareImage(qid) ? { image: `/og/q/${qid}.jpg` } : {}),
  });
}

export default async function GapDetail(props: { params: Promise<{ slug: string }> }) {
  const params = await props.params;
  const lib = primaryOwner("opportunity", params.slug);
  const rec = lib ? readGap(lib, params.slug) : undefined;
  const change = rec?.status_change;
  const retraction = rec?.retraction_flag;
  const qid = recordForResult(params.slug);
  const qrec = qid ? getRecord(qid) : null;
  const widOf = (pid: string) => pid.replace(/^openalex:/, "").split(":")[0];
  // The two claims face to face and the evidence trail per claim need the paper files, so they are made here, on the server.
  const effects = lib ? readEffects(lib, params.slug) : null;
  const face = lib && rec?.a_paper_id && rec.b_paper_id && rec.a_text && rec.b_text
    ? <FaceOff a={{ paper: paperInfo(lib, widOf(rec.a_paper_id)), text: plain(rec.a_text) }}
               b={{ paper: paperInfo(lib, widOf(rec.b_paper_id)), text: plain(rec.b_text) }} /> : null;
  const items = lib && !face ? evidenceFor(lib, params.slug) : [];
  // Everything that is not a disagreement: the paper's words and their source, straight under the title.
  const titleBy = rec?.title_by ?? rec?.consumer.title_by, words = rec?.paper_words ?? rec?.consumer.paper_words;
  const isOpen = rec?.consumer.kind_id === "unfollowed_future_work";
  const said = [...new Map(items.map((e) => [e.wid, e])).values()];
  const lead = lib && !face && said.length
    ? <PaperWords words={words ? plain(words) : null} source={isOpen ? paperInfo(lib, said[0].wid) : null}
                  items={isOpen || words ? [] : said.slice(0, 2).map((e) => ({ text: plain(e.text), paper: paperInfo(lib, e.wid) }))}
                  more={isOpen || words ? 0 : Math.max(0, said.length - 2)} moreHref="#said" /> : null;
  const trace = lib ? gapTrace(lib, params.slug) : null;
  const trail = lib && items.length ? <EvidenceTrail lib={lib} items={items} /> : null;
  return (
    <>
      {rec && <SectionCrumbsLd section="gap" heading={plain(rec.consumer.headline)} path={`/gap/${params.slug}/`} />}
      {retraction && <ResultRetractionFlag flag={retraction} />}
      {change && <StatusChange change={change} what="result" />}
      <GapDetailClient slug={params.slug}
                       owners={ownersOf("opportunity", params.slug)}
                       initial={lib ? { data: rec as unknown as OpportunityLike, library: lib } : null}
                       recordStatus={qrec ? <StatusLine status={statusOf(qrec, qrec.history)} /> : null}
                       titleBy={<TitleBy by={titleBy} />} lead={lead} effects={effects ? <EffectSizes pair={effects} /> : null}
                       checkLink={qrec ? <CheckLink id={qrec.qid} /> : null}
                       face={face} trace={trace ? <GapTrace t={trace} /> : null} trail={trail} trailCount={items.length} serverLib={lib?.slug}
                       recordLine={qrec ? <><Link prefetch={false} href={`/q/${qrec.qid}/`}>Question record {qrec.qid}</Link>: first seen {longDate(qrec.first_seen)},{" "}
                         {qrec.history.length} dated event{qrec.history.length === 1 ? "" : "s"} in its history.</> : null} />
    </>
  );
}
