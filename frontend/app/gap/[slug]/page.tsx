import "../../components/pages.css";   // styles for every page except home (first paint)
import "../../components/launch.css";
import type { Metadata } from "next";
import {
  allOpportunitySlugsAcrossLibraries, clippedTitleCollisions, duplicateGapHeadlines, getLanguage, ownersOf,
  primaryOwner, readFromLibrary,
} from "../../../lib/data";
import { pageMeta, clip } from "../../../lib/meta";
import GapDetailClient, { type OpportunityLike } from "./GapDetailClient";
import StatusChange, { type StatusChangeRecord } from "../../components/StatusChange";
import { ResultRetractionFlag, type ResultRetraction } from "../../components/RetractionFlag";
import { recordForResult, getRecord, longDate, plain, statusOf } from "../../../lib/records";
import Link from "next/link";
import StatusLine from "../../components/StatusLine";
import FaceOff from "../../components/FaceOff";
import EvidenceTrail from "../../components/EvidenceTrail";
import { evidenceFor } from "../../../lib/evidence";
import { paperInfo } from "../../../lib/survey";

export function generateStaticParams() {
  return allOpportunitySlugsAcrossLibraries().map((slug) => ({ slug }));
}

interface GapRecord {
  consumer: { headline: string; kind: string; paper_count?: number };
  supporting_papers?: unknown[];
  a_paper_id?: string; b_paper_id?: string; a_text?: string; b_text?: string;
  evidence_trail?: Array<{ kind: string; paper_id?: string | null; text?: string | null }>;
  status_change?: StatusChangeRecord;
  retraction_flag?: ResultRetraction;
}

/** For a headline shared by several cards: the title of the paper whose
 *  reported problem this card is about (from the card's own evidence trail). */
function distinguisher(o: GapRecord, slug: string): string {
  const trail = o.evidence_trail || [];
  const lim = trail.find((e) => e.kind === "limitation" || e.kind === "future_work");
  const paper = lim && trail.find((e) => e.kind === "paper" && e.paper_id === lim.paper_id);
  return paper?.text ? clip(paper.text, 60) : slug;
}

// Built from data at build time: the owning library's own record.
export function generateMetadata({ params }: { params: { slug: string } }): Metadata {
  const lib = primaryOwner("opportunity", params.slug);
  if (!lib) return {};
  const o = readFromLibrary<GapRecord>(lib, `opportunity/${params.slug}.json`);
  const n = o.consumer.paper_count ?? o.supporting_papers?.length ?? (o.a_paper_id ? 2 : 0);
  const tail = lib.not_advice_note
    ? "Research-literature analysis, not dietary or medical advice."
    : "A starting point to check against the papers, not a verdict.";
  const head = duplicateGapHeadlines().has(o.consumer.headline) || clippedTitleCollisions(clip).has(o.consumer.headline)
    ? `${clip(o.consumer.headline, 70)} (problem in: ${distinguisher(o, params.slug)})`
    : clip(o.consumer.headline, 90);
  return pageMeta({
    title: head,
    // The advice/verdict tail is never clipped; only the body is.
    description: `${clip(`${o.consumer.kind} in the ${lib.name} library, drawn from ${n} paper${n === 1 ? "" : "s"}.`, 158 - tail.length - 1)} ${tail}`,
    path: `/gap/${params.slug}/`,
    librarySlug: lib.slug,
  });
}

export default function GapDetail({ params }: { params: { slug: string } }) {
  const lib = primaryOwner("opportunity", params.slug);
  const rec = lib ? readFromLibrary<GapRecord>(lib, `opportunity/${params.slug}.json`) : undefined;
  const change = rec?.status_change;
  const retraction = rec?.retraction_flag;
  const qid = recordForResult(params.slug);
  const qrec = qid ? getRecord(qid) : null;
  const widOf = (pid: string) => pid.replace(/^openalex:/, "").split(":")[0];
  // The two claims face to face and the evidence trail per claim need the paper files, so they are made here, on the server.
  const face = lib && rec?.a_paper_id && rec.b_paper_id && rec.a_text && rec.b_text
    ? <FaceOff a={{ paper: paperInfo(lib, widOf(rec.a_paper_id)), text: plain(rec.a_text) }}
               b={{ paper: paperInfo(lib, widOf(rec.b_paper_id)), text: plain(rec.b_text) }} /> : null;
  const items = lib && !face ? evidenceFor(lib, params.slug) : [];
  const trail = lib && items.length ? <EvidenceTrail lib={lib} items={items} /> : null;
  return (
    <>
      {qrec && (
        <p className="record-link rec-strip">
          <Link href={`/q/${qrec.qid}/`}>Question record {qrec.qid}</Link>: first seen {longDate(qrec.first_seen)},{" "}
          {qrec.history.length} dated event{qrec.history.length === 1 ? "" : "s"} in its history.
        </p>
      )}
      {retraction && <ResultRetractionFlag flag={retraction} />}
      {change && <StatusChange change={change} what="result" />}
      <GapDetailClient slug={params.slug} lang={getLanguage()}
                       owners={ownersOf("opportunity", params.slug)}
                       initial={lib ? { data: rec as unknown as OpportunityLike, library: lib } : null}
                       recordStatus={qrec ? <StatusLine status={statusOf(qrec, qrec.history)} /> : null}
                       face={face} trail={trail} trailCount={items.length} serverLib={lib?.slug} />
    </>
  );
}
