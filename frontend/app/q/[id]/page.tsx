import "../../components/pages.css";
import "../../components/launch.css";
import fs from "fs";
import path from "path";
import Link from "next/link";
import type { Metadata } from "next";
import { getLibraries, readFromLibrary } from "../../../lib/data";
import { getRecord, getRecords, longDate, plain, statusOf } from "../../../lib/records";
import { pageMeta, clip } from "../../../lib/meta";
import { absUrl } from "../../../lib/site";
import StatusLine from "../../components/StatusLine";
import { BibtexButtons } from "../../components/CiteExport";
import PrintButton from "../../components/PrintButton";
import CopyLink from "../../components/CopyLink";
import { evidenceFor } from "../../../lib/evidence";

export function generateStaticParams() {
  return getRecords().map((r) => ({ id: r.qid }));
}

const KIND_LABEL: Record<string, string> = {
  "open question": "An open question", disagreement: "A disagreement between papers",
  limitation: "A problem several teams reported",
};

export function generateMetadata({ params }: { params: { id: string } }): Metadata {
  const r = getRecord(params.id);
  const lib = getLibraries().libraries.find((l) => l.slug === r.library);
  return pageMeta({
    title: `${clip(plain(r.title), 80)} (${r.qid})`,
    description: clip(`${KIND_LABEL[r.kind] ?? r.kind} in the ${lib?.name ?? r.library} library: status, dated history `
      + "and the papers behind it. A starting point to check against the papers, not a verdict.", 158),
    path: `/q/${r.qid}/`, librarySlug: r.library, image: `/og/q/${r.qid}.jpg`,
  });
}

interface PaperRow { wid: string; title: string | null; year: number | null; doi: string | null; venue?: string | null;
                     input_source?: string | null; abstract_only?: boolean }
interface Explainer { label: string; label_rule: string; audit_verdict: string | null; note: string;
                      rows: Array<{ field: string; compared: boolean;
                                    a: { value: unknown; source_sentence: string | null };
                                    b: { value: unknown; source_sentence: string | null } }> }
interface Datasets { datasets: Array<{ name: string; papers: string[] }> }
interface Provenance { items: Array<{ id: string; paper_id?: string; doi?: string; input_source?: string; model?: string;
                                      prompt_version?: string; extracted_at?: string; audit?: string; made_by?: string;
                                      source_sentence?: string; version: number }> }

function readOptional<T>(rel: string): T | null {
  const f = path.join(process.cwd(), "public", "data", rel);
  return fs.existsSync(f) ? (JSON.parse(fs.readFileSync(f, "utf8")) as T) : null;
}
const show = (v: unknown) => (Array.isArray(v) ? (v.length ? v.join(", ") : "none named")
  : typeof v === "number" ? v.toLocaleString("en") : String(v));

export default function QuestionRecordPage({ params }: { params: { id: string } }) {
  const r = getRecord(params.id);
  const lib = getLibraries().libraries.find((l) => l.slug === r.library)!;
  const papers = readFromLibrary<{ items: PaperRow[] }>(lib, "papers.json").items;
  const byWid = new Map(papers.map((p) => [p.wid.toUpperCase(), p]));
  const rows = r.paper_ids.map((w) => byWid.get(w) || { wid: w, title: null, year: null, doi: null });
  const status = statusOf(r, r.history);
  const last = r.history.length ? r.history[r.history.length - 1] : null;
  const explainer = r.kind === "disagreement" ? readOptional<Explainer>(`explainers/${r.result_slug}.json`) : null;
  const ds = (() => {
    try { return readFromLibrary<Datasets>(lib, "datasets.json"); } catch { return null; }
  })();
  const used = (ds?.datasets || []).filter((d) => d.papers.some((w) => r.paper_ids.includes(w.toUpperCase())));
  const prov = readOptional<Provenance>(`questions/provenance/${r.qid}.json`);
  const related = r.related_proposals.map((p) => ({ ...p, rec: getRecords().find((x) => x.qid === p.qid) }))
    .filter((p) => p.rec);
  const url = absUrl(`/q/${r.qid}/`);
  const evidence = r.result_slug ? evidenceFor(lib, r.result_slug) : [];
  return (
    <article className="doc record">
      <p className="record-link"><Link href="/questions/">← All question records</Link></p>
      {lib.not_advice_note && <p className="not-advice" role="note"><strong>Note:</strong> {lib.not_advice_note}</p>}
      <div className="eyebrow">{KIND_LABEL[r.kind] ?? r.kind} · {lib.short_name || lib.name}</div>
      <h1>{plain(r.title)}</h1>
      <StatusLine status={status} explain />
      <div className="record-meta">
        <span>Record <strong>{r.qid}</strong></span>
        <span>First seen {longDate(r.first_seen)}</span>
        {last && <span>Last change {longDate(last.date)}: {last.event}</span>}
        <span>{r.paper_ids.length} paper{r.paper_ids.length === 1 ? "" : "s"}</span>
        <span><CopyLink path={`/q/${r.qid}/`} /></span>
      </div>
      {r.result_path
        ? <p><Link href={r.result_path}>See the full evidence on the result page →</Link></p>
        : <p className="small muted">This result left the library before result pages were kept (7 December 2026); this record keeps its history.</p>}

      {evidence.length > 0 && (
        <section className="block" aria-labelledby="evidence">
          <h2 id="evidence">The evidence</h2>
          <p className="small muted">Each line is what the paper says, as the extraction recorded it (a close
            restatement, not a verbatim quote), with a link to the paper. Under it, the closest sentence in the
            paper&apos;s abstract, found by code from shared words, so you can check the wording yourself.</p>
          <ul className="evidence-list">
            {evidence.map((e, i) => (
              <li key={i}>
                <span className="small muted">{e.label} · <Link href={`/paper/${e.wid}/`}>{e.title || e.wid}</Link>
                  {" "}· read from {e.read_from}</span>
                <blockquote data-from-paper="">{plain(e.text)}</blockquote>
                {e.closest
                  ? <p className="small"><span className="muted">Closest sentence in the abstract:</span>{" "}
                      <span data-from-paper="">“{e.closest}”</span></p>
                  : <p className="small muted">No close sentence in the abstract{e.read_from === "the full text"
                      ? "; it was read from the full text, so check the paper itself" : ""}.</p>}
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="block" aria-labelledby="history">
        <h2 id="history">History</h2>
        <ol className="timeline">
          {r.history.map((e, i) => (
            <li key={i}>
              <time dateTime={e.date ?? undefined}>{longDate(e.date)}</time>
              <span className="ev">{e.event[0].toUpperCase() + e.event.slice(1)}.</span>{" "}
              {plain(e.detail).replace(r.library, lib.name)
                .replace(/ as open question\./, " as an open question.")
                .replace(/ as (disagreement|limitation)\./, " as a $1.")}
              {e.paper_ids.length > 0 && (
                <div className="papers">Papers: {e.paper_ids.map((w, j) => (
                  <span key={w}>{j ? ", " : ""}<Link href={`/paper/${w}/`}>{w}</Link></span>))}</div>
              )}
            </li>
          ))}
        </ol>
      </section>

      {explainer && (
        <section className="block explainer" aria-labelledby="explain">
          <h2 id="explain">How the two studies differ</h2>
          <p><span className="explainer-label">Code-made label: {explainer.label}.</span>{" "}
            <span className="small muted">Rule: {explainer.label_rule}.</span></p>
          <p className="small">Hand audit: <strong>{explainer.audit_verdict ?? "not yet checked"}</strong>. {explainer.note}</p>
          {explainer.rows.every((row) => row.a.value === "not extracted" && row.b.value === "not extracted") ? (
            <p className="small">The two studies&apos; designs (population, design, follow-up, measurement, outcome) have not
              been extracted yet; that step is waiting. Until then the code cannot compare them, so the label says
              so instead of guessing.</p>
          ) : (
          <div className="table-scroll">
            <table className="data-table">
              <caption>Study design, field by field (each value with the sentence it came from)</caption>
              <thead><tr><th scope="col">Field</th><th scope="col">First study</th><th scope="col">Second study</th></tr></thead>
              <tbody>{explainer.rows.map((row) => (
                <tr key={row.field}><th scope="row">{row.field}{row.compared ? "" : " (shown, not compared)"}</th>
                  {[row.a, row.b].map((c, k) => (
                    <td key={k}><span data-from-paper="">{show(c.value)}</span>{c.source_sentence && c.source_sentence !== "not reported"
                      && <span className="src" data-from-paper="">“{c.source_sentence}”</span>}</td>))}
                </tr>
              ))}</tbody>
            </table>
          </div>
          )}
        </section>
      )}

      <section className="block" aria-labelledby="papers">
        <h2 id="papers">The papers</h2>
        <ul>
          {rows.map((p) => (
            <li key={p.wid}><Link href={`/paper/${p.wid}/`}>{p.title || p.wid}</Link>
              {p.year ? ` (${p.year})` : ""}<span className="small muted"> · read from {p.input_source === "fulltext" ? "the full text" : "the abstract"}</span></li>
          ))}
        </ul>
        {used.length > 0 && (
          <p className="small">{r.paper_ids.length} paper{r.paper_ids.length === 1 ? "" : "s"}, {used.length} distinct
            dataset{used.length === 1 ? "" : "s"} named: {used.map((d) => `${d.name} (${d.papers.length} paper${d.papers.length === 1 ? "" : "s"} in the library)`).join("; ")}.</p>
        )}
      </section>

      <details className="panel">
        <summary>How we know</summary>
        <p className="small">Every displayed claim and result has an append-only provenance record. A later
          correction is added as a new version; nothing is overwritten.</p>
        {prov && prov.items.length > 0 ? (
          <dl className="kv">
            {prov.items.map((it) => (
              <div key={it.id} style={{ display: "contents" }}>
                <dt>{it.id.startsWith("result:") ? "This result"
                     : `A claim from paper ${(it.paper_id || "").replace(/^openalex:/, "")}`}</dt>
                <dd>{[
                  (it.made_by || "").startsWith("code") ? "made by deterministic code"
                    : it.made_by ? "extracted by a language model" : null,
                  it.input_source && it.input_source !== "unknown" ? `read from the ${it.input_source}` : null,
                  it.model && it.model !== "unknown" && !it.model.startsWith("none") ? `model ${it.model.replace(/^gemini:/, "")}` : null,
                  it.prompt_version && !["unknown", "not applicable"].includes(it.prompt_version) ? `prompt version ${it.prompt_version}` : null,
                  it.audit === "human-audited" ? "checked by a person" : "not checked by a person",
                  `record version ${it.version}`,
                ].filter(Boolean).join(" · ")}</dd>
              </div>
            ))}
          </dl>
        ) : (
          <dl className="kv">
            <dt>Made by</dt><dd>Deterministic code, from claims a language model extracted from the papers</dd>
            <dt>Papers</dt><dd>{rows.map((p) => p.doi ? p.doi.replace(/^https?:\/\/doi\.org\//, "doi:") : p.wid).join("; ")}</dd>
            <dt>Checked by a person</dt><dd>{r.kind === "disagreement" && r.verdict && r.verdict !== "unaudited" ? `yes (${r.verdict})` : "no"}</dd>
          </dl>
        )}
      </details>

      {related.length > 0 && (
        <section className="block" aria-labelledby="related">
          <h2 id="related">Possibly related</h2>
          <p className="proposal-note">{r.related_note}</p>
          <ul>{related.map((p) => (
            <li key={p.qid}><Link href={`/q/${p.qid}/`}>{plain(p.rec!.title)}</Link> <span className="small muted">({p.why})</span></li>
          ))}</ul>
        </section>
      )}

      <section className="block" aria-labelledby="cite">
        <h2 id="cite">Cite or export</h2>
        <BibtexButtons papers={rows.map((p) => ({ wid: p.wid, paper_id: `openalex:${p.wid}`, title: p.title, year: p.year,
                                                  doi: p.doi, venue: p.venue ?? null }))} filename={`${r.qid}.bib`}
                       heading={`Papers behind question record ${r.qid}: ${plain(r.title)}`} />
        <PrintButton />
        <p className="small">Cite this page: ResearchMap. “{plain(r.title)}”. Question record {r.qid}. {url}. A research preview;
          not validated.</p>
      </section>
    </article>
  );
}
