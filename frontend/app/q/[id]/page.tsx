import "../../components/pages.css";
import "../../components/launch.css";
import fs from "fs";
import path from "path";
import Link from "next/link";
import type { Metadata } from "next";
import { getLibraries, readFromLibrary } from "../../../lib/data";
import { getRecord, getRecords, hasShareImage, longDate, plain, statusOf, statusWord, plainCheck, STATUS, type QuestionRecord } from "../../../lib/records";
import { pageMeta, clipTitle, usable, withTail, TITLE_MAX } from "../../../lib/meta";
import { closestRecords } from "../../../lib/related";
import RecordLinks from "../../components/RecordLinks";
import Coins from "../../components/Coins";
import UpdatesLine from "../../components/UpdatesLine";
import CrumbsLd from "../../components/CrumbsLd";
import { absUrl } from "../../../lib/site";
import StatusLine from "../../components/StatusLine";
import { BibtexButtons } from "../../components/CiteExport";
import { evidenceFor } from "../../../lib/evidence";
import { paperInfo, readCard, followUpCheck, plural, latestEvents } from "../../../lib/survey";
import FaceOff from "../../components/FaceOff";
import PaperWords, { TitleBy } from "../../components/PaperWords";
import { CheckLink } from "../../components/CheckLink";
import EvidenceTrail from "../../components/EvidenceTrail";
import RecordActions from "../../components/RecordActions";
import LibraryNote from "../../components/LibraryNote";
import RailToggle from "../../components/RailToggle";
import { LabelBadgeView } from "../../components/LabelBadge";
import { getTerrain } from "../../../lib/terrainServer";
import Terrain from "../../components/Terrain";

export function generateStaticParams() {
  return getRecords().map((r) => ({ id: r.qid }));
}

const KIND_LABEL: Record<string, string> = {
  "open question": "An open question", disagreement: "A disagreement between papers",
  limitation: "A recurring limit",
};

/** A record's search snippet. A disagreement that stands: how the two papers differ, as the AI check recorded it. An open
 *  question: the next step as recorded from its paper. Anything else: its own title. The id keeps every snippet unique. */
function describe(r: QuestionRecord & Extra, library: string, why: string | null | undefined): string {
  if (r.verdict === "genuine" && usable(why)) return withTail(plain(why), `AI-checked, not advice (${r.qid}).`);
  if (r.kind === "open question" && usable(r.paper_words)) return withTail(`Next step from a paper: ${plain(r.paper_words)}`, `Open question, ${library} library (${r.qid}).`);
  return withTail(plain(r.title), `${KIND_LABEL[r.kind] ?? r.kind} in the ${library} library (${r.qid}).`);
}

export async function generateMetadata(props: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const params = await props.params;
  const r = getRecord(params.id) as QuestionRecord & Extra;
  const lib = getLibraries().libraries.find((l) => l.slug === r.library);
  const why = lib && r.verdict === "genuine" && r.result_slug ? readCard(lib, r.result_slug)?.consumer?.verdict_reason : null;
  return pageMeta({
    // the question first and whole; the id comes last, keeps the title unique, and is all a search result may cut
    title: `${clipTitle(plain(r.title), TITLE_MAX)} (${r.qid})`, whole: true, shareTitle: plain(r.title),
    description: describe(r, lib?.name ?? r.library, why),
    path: `/q/${r.qid}/`, librarySlug: r.library,
    // a disagreement not found to be real shares its library's image, unless it already had its own (tools/og/make_record_images.py)
    ...(r.kind === "disagreement" && r.verdict !== "genuine" && !hasShareImage(r.qid) ? {} : { image: `/og/q/${r.qid}.jpg` }),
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
// Written by track B's and the lead's steps when they have run; absent until then.
type Extra = { title_by?: "ai"; paper_words?: string; checked_against?: "full text" | "abstracts" | "full text of one paper" };
const CHECKED: Record<string, string> = { "full text": "AI-checked against full text", abstracts: "AI-checked against abstracts",
  "full text of one paper": "AI-checked against the full text of one paper and the abstract of the other" };
type Cell = "none yet" | "not reported" | "value";
const cellState = (v: unknown): Cell => (v === "not yet extracted" ? "none yet"
  : v == null || v === "null" || v === "not reported" || (Array.isArray(v) && !v.length) ? "not reported" : "value");
const show = (v: unknown) => (cellState(v) === "not reported" && !Array.isArray(v) ? "not reported" : Array.isArray(v) ? (v.length ? v.join(", ") : "none named")
  : typeof v === "number" ? v.toLocaleString("en") : String(v));

export default async function QuestionRecordPage(props: { params: Promise<{ id: string }> }) {
  const params = await props.params;
  const r = getRecord(params.id) as QuestionRecord & Extra;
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
  const card = r.result_slug ? readCard(lib, r.result_slug) : null;
  const fup = followUpCheck();
  const terrain = getTerrain(r.library);
  const here = terrain?.marks.find((m) => m.id === r.qid);
  const isDis = r.kind === "disagreement";
  const isOpen = r.kind === "open question";
  const widOf = (pid?: string) => (pid || "").replace(/^openalex:/, "").split(":")[0];
  const A = isDis && card?.a_paper_id && card.a_text ? { p: paperInfo(lib, widOf(card.a_paper_id)), t: plain(card.a_text) } : null;
  const B = isDis && card?.b_paper_id && card.b_text ? { p: paperInfo(lib, widOf(card.b_paper_id)), t: plain(card.b_text) } : null;
  const src = isOpen && r.paper_ids[0] ? paperInfo(lib, r.paper_ids[0]) : null;
  const later = card?.component_scores?.near_later ?? null;
  const compared = card?.compared_papers ?? null;
  const sinceYear = card?.supporting_papers?.[0]?.year ?? src?.year ?? null;
  const dateOf = (d?: string | null) => longDate(d ?? null);
  const word = statusWord(status, r.verdict);
  const checked = [...r.history].reverse().find((e) => /hand|checked|audit/i.test(e.event + " " + e.detail));
  // the day of the check itself, not the day the site was next rebuilt
  const checkedOn = r.checked_against && r.label?.name === "Machine-checked" ? r.label.since ?? checked?.date : checked?.date;
  // the list file keeps three authors; each paper's own file keeps them all
  const byline = (wid: string): { authors?: string[] | null; n_authors?: number | null } => { try { return readFromLibrary(lib, `paper/${wid}.json`); } catch { return {}; } };
  const bibPapers = rows.map((p) => { const b = byline(p.wid); return { wid: p.wid, paper_id: `openalex:${p.wid}`, title: p.title, year: p.year, doi: p.doi, venue: p.venue ?? null,
    authors: b.authors ?? null, n_authors: b.n_authors ?? null }; });
  const closest = closestRecords(r, 6, related.map((p) => p.qid));
  // the papers' words first: the original sentence where the title is a plain one, else (a limit) what each paper said
  const said = isDis || isOpen ? [] : [...new Map(evidence.map((e) => [e.wid, e])).values()];
  const rowsOf = explainer?.rows ?? [];
  const aNone = rowsOf.length > 0 && rowsOf.every((x) => cellState(x.a.value) === "none yet");
  const bNone = rowsOf.length > 0 && rowsOf.every((x) => cellState(x.b.value) === "none yet");
  const filled = rowsOf.filter((x) => cellState(x.a.value) === "value" || cellState(x.b.value) === "value");
  const blank = rowsOf.filter((x) => !filled.includes(x)).map((x) => x.field);
  const kindWord = isDis ? "Disagreements" : isOpen ? "Open questions" : "Recurring limits";
  return (
    <article className="rec">
      <CrumbsLd items={[["Home", "/"], [lib.name, `/library/${lib.slug}/`], [kindWord, "/questions/"], [r.qid, `/q/${r.qid}/`]]} />
      <nav className="crumbs crumbs-global rec-crumbs" aria-label="Breadcrumb">
        <Link prefetch={false} href="/">Home</Link><span aria-hidden="true">›</span>
        <Link prefetch={false} className="rec-crumb-lib" href={`/library/${lib.slug}/`}>{lib.name}</Link><span aria-hidden="true">›</span>
        <Link prefetch={false} href="/questions/">{kindWord}</Link><span aria-hidden="true">›</span><span className="mono" aria-current="page">{r.qid}</span>
      </nav>
      <div className="rec-grid">
        <div className="rec-main">
          <h1 className={isOpen && !r.title_by ? "rec-title lit-title" : "rec-title"}>{plain(r.title)}</h1>
          <TitleBy by={r.title_by} />
          <p className="small muted first-line">ResearchMap records questions that papers leave open or answer differently, with the papers behind each.
            {closest[0] && <> Related: <Link prefetch={false} className="lit" href={`/q/${closest[0].qid}/`}>{plain(closest[0].title)}</Link></>}</p>
          <p className="sr-only">{KIND_LABEL[r.kind] ?? r.kind} · {lib.name}. {STATUS[status].explain}</p>
          {A && B && <FaceOff a={{ paper: A.p, text: A.t }} b={{ paper: B.p, text: B.t }} against={r.checked_against} />}
          {!isDis && <PaperWords words={r.paper_words ? plain(r.paper_words) : null} source={isOpen ? src : null}
                                 items={r.paper_words ? [] : said.slice(0, 2).map((e) => ({ text: plain(e.text), paper: paperInfo(lib, e.wid) }))}
                                 more={r.paper_words ? 0 : Math.max(0, said.length - 2)} />}
          <LibraryNote note={lib.not_advice_note} />
          <p className="rec-status">
            <StatusLine status={status} word={word} />
            <span className="muted">
              {isDis && r.verdict && r.verdict !== "unaudited" ? ` checked by AI ${r.checked_against && CHECKED[r.checked_against] ? CHECKED[r.checked_against].replace("AI-checked ", "") : "during the build"}${checkedOn ? ` on ${dateOf(checkedOn)}` : ""}`
                : status === "study-note" ? " the authors’ own to-do for their one study; not counted as an open question"
                : status === "open" ? " no later paper here was found to take it up"
                : status === "unchecked" ? " flagged by code; not checked by AI or a person" : ""}
            </span>
          </p>
          {r.title_full && <p className="rec-title-full small muted">Full title: {plain(r.title_full)}</p>}
          <dl className="facts">
            {isOpen && sinceYear && <div><dt>Asked in</dt><dd>{sinceYear}</dd></div>}
            <div><dt>First seen</dt><dd>{dateOf(r.first_seen)}</dd></div>
            {last && <div><dt>Last change</dt><dd>{dateOf(last.date)}</dd></div>}
            <div><dt>{isOpen ? "Papers in the library" : "Papers behind it"}</dt><dd>{isOpen ? lib.n_papers : r.paper_ids.length}</dd></div>
            {isDis && card?.cites_both && <div><dt>Papers citing both</dt><dd>{card.cites_both.total.toLocaleString("en")}</dd></div>}
            {isOpen && later != null && <><div><dt>Later papers on close topics</dt><dd>{later}</dd></div>{compared != null && <div><dt>Closest, compared with it</dt><dd>{compared}</dd></div>}<div><dt>Found to follow it up</dt><dd>0</dd></div></>}
          </dl>
          <p className="record-meta-line small muted">Record <strong>{r.qid}</strong> · {KIND_LABEL[r.kind] ?? r.kind} · {lib.name}</p>
          <RecordActions qid={r.qid} title={plain(r.title)} papers={bibPapers} />
          <p className="rail-toggle-row"><RailToggle /></p>
          {r.result_path
            ? <p className="small"><Link prefetch={false} href={r.result_path}>See the full evidence on the result page</Link></p>
            : <p className="small muted">This result left the library before result pages were kept (7 December 2026); this record keeps its history.</p>}

          <section className="block why-status" aria-labelledby="why-status">
            <h2 id="why-status">Why this status</h2>
            <dl>
              <div><dt>Status</dt><dd>{word}: {STATUS[status].explain}</dd></div>
              {r.label && <div><dt>Label</dt><dd>
                <LabelBadgeView name={r.label.name} definition={plainCheck(r.label.why)} since={r.label.since ?? null}
                                pending={r.label.pending_since ?? null} pendingNote="Queued for a person to audit; not yet read by a person." />
              </dd></div>}
              {r.checked_against && CHECKED[r.checked_against] && <div><dt>Checked against</dt><dd>{CHECKED[r.checked_against]}</dd></div>}
              {r.status === "no longer listed" && last && <div><dt>Left the results</dt><dd>{plainCheck(last.detail)}</dd></div>}
            </dl>
            <p><CheckLink id={r.qid} /></p>
            <p className="small muted">The label says how far the record has been checked; the dated history on the right lists every
              change to it. This record is not independently validated yet: that needs the retrospective test, which has not been run.</p>
          </section>

          {isOpen && (
            <section className="followup" aria-labelledby="fu-h">
              <h2 id="fu-h">The follow-up check</h2>
              {later != null ? (
                <>
                  <p className="dots" aria-hidden="true">{Array.from({ length: Math.min(later, 40) }, (_, i) => <i key={i} />)}</p>
                  <p>{plural(later, "later paper")} in this library worked on topics close to the item. {compared === 0
                    ? "None had a finding close enough to its wording to compare with it."
                    : compared != null ? `A language model read it against the ${plural(compared, "closest paper")}, one pair at a time, and none was judged to take it up.`
                    : "A language model read it against the closest of them, one pair at a time, and none was judged to take it up."}{" "}Open here means we found no later paper in this library that took it up; it does not mean no one has.</p>
                </>
              ) : <p>No later paper in this library was judged to take it up. Open here means within this library, not in the world.</p>}
              {fup && <p className="small muted">How reliable is the check? When it says a later paper takes up a question, a check of labelled pairs agreed in about {fup.pct} of 100
                cases{fup.n ? ` (${fup.n} pairs, labelled ${fup.by})` : ""}. <Link prefetch={false} href="/accuracy/">See how it was measured</Link>.</p>}
            </section>
          )}

          {explainer && (
            <section className="block explainer" aria-labelledby="explain">
              <h2 id="explain">How the two studies differ</h2>
              <p className="small muted">Read from each paper by code. Hover or focus a value to see the sentence it came from.</p>
              {filled.length === 0 ? (
                <p className="small">The two studies&apos; designs (population, design, follow-up, measurement, outcome) have not
                  been extracted yet; that step is waiting. Until then the code cannot compare them, so the label says
                  so instead of guessing.</p>
              ) : (<>
              <div className="table-scroll">
                <table className="data-table cmp">
                  <caption className="sr-only">Study design, field by field (each value with the sentence it came from)</caption>
                  <thead><tr><th scope="col">Compared</th><th scope="col">Paper A{A ? `, ${A.p.year}` : ""}</th><th scope="col">Paper B{B ? `, ${B.p.year}` : ""}</th></tr></thead>
                  <tbody>{filled.map((row, i) => (
                    <tr key={row.field}><th scope="row">{row.field}{row.compared ? "" : " (shown, not compared)"}</th>
                      {[row.a, row.b].map((c, k) => (k ? bNone : aNone)
                        ? (i === 0 && <td key={k} rowSpan={filled.length} className="cmp-none muted">Not extracted yet for this paper.</td>)
                        : (
                        <td key={k} tabIndex={c.source_sentence && c.source_sentence !== "not reported" ? 0 : undefined}>
                          <span data-from-paper="">{show(c.value)}</span>
                          {c.source_sentence && c.source_sentence !== "not reported"
                            && <span className="src" data-from-paper="">“{c.source_sentence}”</span>}</td>))}
                    </tr>
                  ))}</tbody>
                </table>
              </div>
              {blank.length > 0 && <p className="small muted">No value for either paper: {blank.join(", ")}.</p>}
              </>)}
              <div className="verdicts">
                <div className="verdict"><p className="small muted">The AI check result</p>
                  <p><StatusLine status={status} word={word} /></p>
                  <p className="small">{explainer.audit_verdict ? "Checked by AI during the build. " : "Not checked yet. "}{explainer.note}</p></div>
                <div className="verdict"><p className="small muted">The code label</p>
                  <p><strong>{explainer.label}</strong></p>
                  <p className="small">Rule: {explainer.label_rule}.</p></div>
              </div>
              <p className="small muted">The two are never merged. The label says what the code could compare; the AI check says whether the claims truly conflict.</p>
            </section>
          )}

          {evidence.length > 0 && (
            <section className="block" aria-labelledby="evidence">
              <h2 id="evidence">The evidence</h2>
              <p className="small muted">Each claim is shown as the extraction recorded it, a close restatement of the paper&apos;s
                words, not a verbatim quote. Beneath it are the paper it comes from and the closest sentence in that paper&apos;s
                abstract, found by code from shared words (marked), so you can check the wording yourself.</p>
              <EvidenceTrail lib={lib} items={evidence} />
            </section>
          )}

          {isDis && card?.cites_both && card.cites_both.top.length > 0 && (
            <section className="block" aria-labelledby="readnext">
              <h2 id="readnext">Where to read next</h2>
              <p className="small muted">The most-cited papers that cite both sides, from OpenAlex on {dateOf(card.cites_both.query_date)}. Citing both means discussing the
                disagreement, not settling it.</p>
              <ul className="readnext">
                {card.cites_both.top.slice(0, 5).map((p) => (
                  <li key={p.wid}><span className="lit">{p.title ?? p.wid}</span>
                    <span className="small muted">{[p.venue, p.year].filter(Boolean).join(", ")}{p.cited_by_count != null ? ` · cited ${p.cited_by_count.toLocaleString("en")} times` : ""}</span></li>
                ))}
              </ul>
            </section>
          )}

          <section className="block" aria-labelledby="papers">
            <h2 id="papers">The papers</h2>
            <ul className="paper-list">
              {rows.map((p, i) => (
                <li key={p.wid}><Coins paper={bibPapers[i]} /><Link prefetch={false} className="lit" href={`/paper/${p.wid}/`}>{p.title || p.wid}</Link>
                  {p.year ? ` (${p.year})` : ""}<span className="small muted"> · read from {p.input_source === "fulltext" ? "the full text" : "the abstract"}</span></li>
              ))}
            </ul>
            {used.length > 0 && (
              <p className="small">{r.paper_ids.length} paper{r.paper_ids.length === 1 ? "" : "s"}, {used.length} distinct
                dataset{used.length === 1 ? "" : "s"} named: {used.map((d) => `${d.name} (${d.papers.length} paper${d.papers.length === 1 ? "" : "s"} in the library)`).join("; ")}.</p>
            )}
          </section>
        </div>

        <aside className="rec-rail" id="rec-rail" aria-label="History, how we know, related questions and citation">
          {terrain && here && (
            <div className="rail-card rail-map">
              <Terrain data={terrain} crop theme="chart" labels={false} thin hits={[r.qid]} featured={r.qid} />
              <p className="small muted">Where it sits on the {lib.name} map. {terrain.caption}</p>
            </div>
          )}
          <section className="rail-card" aria-labelledby="history">
            <h2 id="history">History</h2>
            <ol className="timeline">
              {r.history.map((e, i) => (
                <li key={i}>
                  <time dateTime={e.date ?? undefined}>{longDate(e.date)}</time>
                  <span className="ev">{e.event[0].toUpperCase() + e.event.slice(1)}.</span>{" "}
                  {plain(plainCheck(e.detail)).replace(new RegExp(`^${e.event.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}:\\s*`, "i"), "").replace(r.library, lib.name)
                    .replace(/ as open question\./, " as an open question.")
                    .replace(/ as (disagreement|limitation)\./, " as a $1.")}
                  {e.paper_ids.length > 0 && (
                    <div className="papers">Papers: {e.paper_ids.map((w, j) => (
                      <span key={w}>{j ? ", " : ""}<Link prefetch={false} href={`/paper/${w}/`}>{w}</Link></span>))}</div>
                  )}
                </li>
              ))}
              <li className="recheck"><time>Next</time>Rechecked when new papers join the library. Changes appear here with a date.</li>
            </ol>
          </section>
          <details className="rail-card panel" open>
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
                      it.audit === "human-audited" ? "checked by a person" : it.audit === "ai-audited" ? "checked by AI, not by a person" : "not checked by a person",
                      `record version ${it.version}`,
                    ].filter(Boolean).join(" · ")}</dd>
                  </div>
                ))}
              </dl>
            ) : (
              <dl className="kv">
                <dt>Made by</dt><dd>Deterministic code, from claims a language model extracted from the papers</dd>
                <dt>Papers</dt><dd>{rows.map((p) => p.doi ? p.doi.replace(/^https?:\/\/doi\.org\//, "doi:") : p.wid).join("; ")}</dd>
                <dt>Checked by a person</dt><dd>{isDis && r.verdict && r.verdict !== "unaudited" ? "no; checked by AI" : "no"}</dd>
              </dl>
            )}
            {rows.some((p) => p.input_source !== "fulltext") && (
              <p className="note-card small"><strong>Based partly on summaries.</strong> {rows.filter((p) => p.input_source !== "fulltext").length} of {rows.length} papers were read from the abstract only, which says less about each paper&apos;s limits.</p>
            )}
          </details>
          {related.length > 0 && (
            <section className="rail-card" aria-labelledby="related">
              <h2 id="related">Possibly related</h2>
              <p className="proposal-note small">{r.related_note}</p>
              <ul className="related-list">{related.map((p) => (
                <li key={p.qid}><StatusLine status={statusOf(p.rec!)} /><br /><Link prefetch={false} className="lit" href={`/q/${p.qid}/`} title={p.rec!.title_full}>{plain(p.rec!.title)}</Link>
                  <span className="small muted"> ({p.why})</span></li>
              ))}</ul>
            </section>
          )}
          <section className="rail-card" aria-labelledby="cite">
            <h2 id="cite">Cite this page</h2>
            <BibtexButtons papers={bibPapers} filename={`${r.qid}.bib`}
                           heading={`Papers behind question record ${r.qid}: ${plain(r.title)}`} />
            <p className="small">ResearchMap. “{plain(r.title)}”. Question record {r.qid}. {url}. A research preview; not validated.</p>
          </section>
        </aside>
      </div>
      <section className="keep-exploring" aria-labelledby="keep-h">
        <h2 id="keep-h">Keep exploring</h2>
        <div className="keep-grid">
          <Link prefetch={false} className="keep-card" href={`/library/${lib.slug}/#mark=${r.qid}`}><strong>See it on the {lib.name} map</strong>
            <span>Back to the library map, with this mark highlighted.</span></Link>
          <Link prefetch={false} className="keep-card" href={`/?lib=${lib.slug}`}><strong>Search this library</strong><span>Check your own question against {lib.n_papers} papers.</span></Link>
          <Link prefetch={false} className="keep-card" href={`/questions/?lib=${lib.slug}`}><strong>Every question in this library</strong><span>With its status and dated history.</span></Link>
        </div>
        {closest.length > 0 && <RecordLinks items={closest} />}
      </section>
      <UpdatesLine />
    </article>
  );
}
