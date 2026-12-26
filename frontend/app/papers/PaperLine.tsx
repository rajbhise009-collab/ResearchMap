// One paper in a list. No hooks, so the build and the browser both use it.
import type { ReactNode } from "react";
import { cleanTitle } from "../../lib/text";
import { authorLine, OA_NOTE } from "../../lib/authors";
import { doiUrl, bareDoi } from "../../lib/doi";
import type { PaperSummary } from "../../lib/types";

export default function PaperLine({ p, lib, where, note = true, children }: {
  p: Omit<PaperSummary, "excerpt">; lib: string; where?: string; note?: boolean; children?: ReactNode;
}) {
  const authors = authorLine(p.authors, p.n_authors);
  return (
    <div className="paper-line">
      <span className="t">
        <a href={`/paper/${p.wid}/?lib=${encodeURIComponent(lib)}`}>{cleanTitle(p.title) || p.wid}</a>
        {authors && <span className="pl-authors">{authors}</span>}
      </span>
      <span className="chip chip-fid">{p.abstract_only ? "Summary only" : "Full text read"}</span>
      {p.year && <span className="y">{p.year}</span>}
      {p.venue && <span className="y">{p.venue}</span>}
      {where && <span className="y">{where}</span>}
      {doiUrl(p.doi) && <a className="y" href={doiUrl(p.doi) ?? undefined} target="_blank" rel="noopener noreferrer">doi:{bareDoi(p.doi)}</a>}
      {p.is_oa && <span className="y" title={note ? OA_NOTE : undefined}>Free to read</span>}
      {children}
    </div>
  );
}
