// One connected unit per claim: the claim as extracted, the paper it came from, and the closest sentence in that
// paper's abstract with the words they share marked. The sentence is matched by code (lib/evidence.ts), so it is
// labelled as a match, never as a quotation of the claim. Server component, no client JavaScript.
import Link from "next/link";
import type { EvidenceItem } from "../../lib/evidence";
import type { LibraryManifest } from "../../lib/types";
import { paperInfo } from "../../lib/survey";
import { plain } from "../../lib/records";
import { bareDoi, doiUrl } from "../../lib/doi";

export default function EvidenceTrail({ lib, items }: { lib: LibraryManifest; items: EvidenceItem[] }) {
  return (
    <ul className="trail-list">
      {items.map((e, i) => {
        const p = paperInfo(lib, e.wid);
        return (
          <li key={i} className="trail">
            <div className="trail-step">
              <p className="trail-label">{e.label}</p>
              <p className="lit lit-md trail-claim" data-from-paper="">{plain(e.text)}</p>
            </div>
            <div className="trail-step">
              <p className="trail-label">From the paper</p>
              <p className="lit trail-paper"><Link prefetch={false} href={`/paper/${e.wid}/`}>{p.title || e.title || e.wid}</Link></p>
              <p className="small muted">
                {[p.year, p.venue].filter(Boolean).join(", ")}
                {p.doi && <>{p.year || p.venue ? " · " : ""}<a href={doiUrl(p.doi) ?? undefined} target="_blank" rel="noopener noreferrer">doi:{bareDoi(p.doi)}</a></>}
                {" "}<span className="chip chip-fid">{p.fullText ? "Full text read" : "Summary only"}</span>
              </p>
            </div>
            <div className="trail-step">
              <p className="trail-label">Closest sentence in the abstract</p>
              {e.closestParts
                ? <p className="lit trail-sentence" data-from-paper="">{e.closestParts.map(([t, hit], k) => hit ? <mark className="hit" key={k}>{t}</mark> : <span key={k}>{t}</span>)}</p>
                : <p className="small muted">No close sentence in the abstract{p.fullText ? "; it was read from the full text, so check the paper itself" : ""}.</p>}
            </div>
          </li>
        );
      })}
    </ul>
  );
}
