// Evidence matrix (backend/app/api/matrix.py): papers against findings.
// Works on a phone: the table scrolls inside a focusable region with the
// paper column pinned, findings are numbered columns explained in a list
// below, and every mark is a word, never a colour alone.
import Link from "next/link";

export interface MatrixData {
  library: string;
  marks: Record<string, string>;
  // n_papers / n_fulltext: how many papers a finding rests on and how many of them were read in full (not the abstract).
  findings: Array<{ slug: string; headline: string; headline_full?: string; kind_id: string; n_papers?: number; n_fulltext?: number }>;
  // abstract_only: what ResearchMap read; is_oa: a free copy exists (OpenAlex). Two different facts.
  papers: Array<{ wid: string; title: string | null; year: number | null; abstract_only?: boolean | null; is_oa?: boolean | null }>;
  cells: Array<{ wid: string; finding: string; mark: string }>;
}

const SHORT: Record<string, string> = { supports: "supports", conflicts: "conflicts", "partly addresses": "partly" };

export function restrict(m: MatrixData, findingSlugs: string[]): MatrixData {
  const keep = new Set(findingSlugs);
  const cells = m.cells.filter((c) => keep.has(c.finding));
  const used = new Set(cells.map((c) => c.wid));
  return { ...m, findings: m.findings.filter((f) => keep.has(f.slug)), papers: m.papers.filter((p) => used.has(p.wid)), cells };
}

export default function EvidenceMatrix({ m, caption, libQuery = "", headingLevel = 3 }: {
  m: MatrixData; caption: string; libQuery?: string; headingLevel?: 2 | 3;
}) {
  const H = headingLevel === 2 ? "h2" : "h3";
  if (!m.findings.length || !m.cells.length) {
    return <p className="small muted">No paper is linked to these findings yet.</p>;
  }
  const at = new Map(m.cells.map((c) => [`${c.wid}|${c.finding}`, c.mark]));
  return (
    <div className="matrix">
      <div className="matrix-scroll" role="region" aria-label={`${caption} (scrolls sideways)`} tabIndex={0}>
        <table>
          <caption className="small">{caption}</caption>
          <thead>
            <tr>
              <th scope="col">Paper</th>
              {m.findings.map((f, i) => (
                <th scope="col" key={f.slug}><a href={`#finding-${i + 1}`}>F{i + 1}</a></th>
              ))}
            </tr>
          </thead>
          <tbody>
            {m.papers.map((p) => (
              <tr key={p.wid}>
                <th scope="row">
                  <Link prefetch={false} href={`/paper/${p.wid}/`}>{p.title || p.wid}</Link>
                  {p.year ? <span className="muted"> ({p.year})</span> : null}
                </th>
                {m.findings.map((f) => {
                  const mark = at.get(`${p.wid}|${f.slug}`);
                  return <td key={f.slug} data-mark={mark || ""}>{mark ? SHORT[mark] || mark : ""}</td>;
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <H className="small">Findings</H>
      <ol className="small matrix-findings">
        {m.findings.map((f, i) => (
          <li key={f.slug} id={`finding-${i + 1}`}><Link prefetch={false} href={`/gap/${f.slug}/${libQuery}`} title={f.headline_full}>{f.headline}</Link></li>
        ))}
      </ol>
      <H className="small">What the marks mean</H>
      <ul className="small">
        {Object.entries(m.marks).map(([k, v]) => <li key={k}><strong>{SHORT[k] || k}</strong>: {v}</li>)}
      </ul>
    </div>
  );
}
