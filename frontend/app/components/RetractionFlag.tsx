// Retraction flags (backend/app/corpus/retractions.py): shown only where
// OpenAlex marks a paper retracted. No flag is never shown as "not
// retracted": OpenAlex's flag can lag. Rendered at build time.
import Link from "next/link";
import { longDate } from "./StatusChange";

export interface PaperRetraction { source: string; checked_on: string | null; }
export interface ResultRetraction extends PaperRetraction { papers: string[]; }

export function PaperRetractionFlag({ flag }: { flag: PaperRetraction }) {
  return (
    <div className="retraction-flag not-advice" role="note">
      <p><strong>Retracted.</strong> {flag.source} marks this paper as retracted
        {flag.checked_on ? ` (checked ${longDate(flag.checked_on)})` : ""}. Its claims are shown as
        they were read; do not rely on them without reading the retraction notice.</p>
    </div>
  );
}

export function ResultRetractionFlag({ flag }: { flag: ResultRetraction }) {
  return (
    <div className="retraction-flag not-advice" role="note">
      <p><strong>Built on a retracted paper.</strong> {flag.source} marks{" "}
        {flag.papers.map((w, i) => (
          <span key={w}>{i > 0 && ", "}<Link prefetch={false} href={`/paper/${w}/`}>{w}</Link></span>
        ))}{" "}as retracted{flag.checked_on ? ` (checked ${longDate(flag.checked_on)})` : ""}. Treat
        this result with that in mind.</p>
    </div>
  );
}
