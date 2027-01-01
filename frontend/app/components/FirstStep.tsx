// For someone who lands on an inner page from a search engine: one plain line on what this site shows, and one thing to
// open next, chosen from the records. Server-rendered: under a paper's title, and
// under a topic page's short answer, which comes first. Never over the content.
import Link from "next/link";

export default function FirstStep({ says, kind, title, go, href }: {
  /** what ResearchMap shows here */
  says: string;
  /** what the link is, e.g. "This paper is part of a disagreement" */
  kind: string;
  title?: string; go: string; href: string;
}) {
  return (
    <aside className="first-step" aria-label="Start here">
      <p className="small">{says}</p>
      <Link prefetch={false} className="first-step-go" href={href}>
        <span className="small">{kind}</span>
        {title && <strong>{title}</strong>}
        <span className="first-step-act">{go} <span aria-hidden="true">→</span></span>
      </Link>
    </aside>
  );
}
