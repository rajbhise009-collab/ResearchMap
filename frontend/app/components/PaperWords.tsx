// The first thing under the title of an open question or a recurring limit: the papers' words and where they stand.
// Server component, no client JavaScript.
import Link from "next/link";
import type { PaperInfo } from "../../lib/survey";
import { bareDoi, doiUrl } from "../../lib/doi";

/** The small mark next to a title that a language model wrote. */
export function TitleBy({ by }: { by?: string | null }) {
  return by === "ai" ? <p className="title-by small muted">Title written by AI</p> : null;
}

function Source({ p, lead = "From" }: { p: PaperInfo; lead?: string }) {
  return (
    <p className="small muted pw-src">{lead} <Link prefetch={false} href={`/paper/${p.wid}/`} data-from-paper="">{p.title}</Link>
      {[p.venue, p.year].filter(Boolean).length > 0 && ` (${[p.venue, p.year].filter(Boolean).join(", ")})`}
      {p.doi && <> · <a href={doiUrl(p.doi) ?? undefined} target="_blank" rel="noopener noreferrer">doi:{bareDoi(p.doi)}</a></>}
      {" "}<span className="chip chip-fid">{p.fullText ? "Full text read" : "Summary only"}</span></p>
  );
}

/** `words`: the original sentence, when the title above is not it. `items`: the papers behind a limit, a few of them.
 *  `source` alone: the title is already the paper's words, so only the paper is named. */
export default function PaperWords({ words, source, items = [], more = 0, moreHref = "#evidence" }: {
  words?: string | null; source?: PaperInfo | null; items?: Array<{ text: string; paper: PaperInfo }>; more?: number; moreHref?: string;
}) {
  if (!words && !source && !items.length) return null;
  return (
    <section className="paper-words" aria-label={words ? "In the paper's words" : items.length ? "What the papers report" : "The paper it comes from"}>
      {(words || items.length > 0) && <p className="pw-k">{words ? "In the paper’s words" : "What the papers report, as extracted"}</p>}
      {words && <p className="lit lit-md" data-from-paper="">{words}</p>}
      {source && <Source p={source} lead={words ? "From" : "As extracted from"} />}
      {items.map((x, i) => <div className="pw-item" key={i}><p className="lit lit-md" data-from-paper="">{x.text}</p><Source p={x.paper} /></div>)}
      {more > 0 && <p className="small"><a href={moreHref}>{more} more {more === 1 ? "paper" : "papers"}, listed below</a></p>}
    </section>
  );
}
