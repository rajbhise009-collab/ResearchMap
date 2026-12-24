// The face-off: two claims side by side, one fault line between them. Server component, no client JavaScript.
// Used by the question record and by the result page of a disagreement, so both read the same way.
// On a phone the two claims come first, one under the other, and the two papers after them, so both claims are on the
// first screen (records.css).
import Link from "next/link";
import type { PaperInfo } from "../../lib/survey";
import { bareDoi, doiUrl } from "../../lib/doi";

export interface FaceSide { paper: PaperInfo; text: string }

export default function FaceOff({ a, b, label = "The two claims", against }: { a: FaceSide; b: FaceSide; label?: string; against?: string }) {
  // a claim taken from the summary, whose pair was later checked against the full text: say both
  const later = against?.startsWith("full text") && !(a.paper.fullText && b.paper.fullText);
  return (
    <section className="face-panel" aria-label={label}>
      <div className="face">
        {[{ s: a, n: "A" }, { s: b, n: "B" }].map(({ s, n }) => (
          <div className="face-side" key={n}>
            <div className="face-claim">
              <p className="face-head"><span>Paper {n}</span><span className="chip">{s.paper.year}</span>
                <span className="chip chip-fid">{s.paper.fullText ? "Full text read" : "Summary only"}</span></p>
              <p className="lit lit-md" data-from-paper="">{s.text}</p>
            </div>
            <div className="face-source">
              <p className="lit face-paper"><span className="face-n">Paper {n}: </span><Link prefetch={false} href={`/paper/${s.paper.wid}/`}>{s.paper.title}</Link></p>
              <p className="small muted">{[s.paper.venue, s.paper.year].filter(Boolean).join(", ")}
                {s.paper.doi && <> · <a href={doiUrl(s.paper.doi) ?? undefined} target="_blank" rel="noopener noreferrer">doi:{bareDoi(s.paper.doi)}</a></>}</p>
            </div>
          </div>
        ))}
        <svg className="fault" viewBox="0 0 26 300" preserveAspectRatio="none" aria-hidden="true">
          <path className="trace" pathLength={1} fill="none" stroke="var(--fault)" strokeWidth={2.2}
            d="M13 0 L13 50 L6 62 L20 76 L6 90 L20 104 L6 118 L20 132 L6 146 L20 160 L6 174 L20 188 L6 202 L13 214 L13 300" />
        </svg>
      </div>
      <p className="small muted face-foot">Claims as extracted from each paper, not word for word.{later ? " “Summary only” is where the claim came from; the later AI check also read full text." : ""}</p>
    </section>
  );
}
