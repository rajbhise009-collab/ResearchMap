"use client";
// The idea check: a box, and four lists from lib/idea.ts. It needs JavaScript, so it is drawn only once the page runs: a
// box that looked ready earlier could lose what was typed. It is not a form and its field has no name, so nothing can post
// it or put it in the address, and the browser's own spelling service is off for it, since some send the text away.
// What is typed is kept in this component only: not stored, not logged, not in a file name.
import Link from "next/link";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { asset } from "../../lib/basePath";
import { papersToBibtex, papersToMarkdown, papersToRis, downloadText, type PaperLike } from "../../lib/exports";
import { checkIdea, MAX_IDEA, type IdeaResult, type PaperRow, type ResultRow } from "../../lib/idea";
import { getLibraries } from "../../lib/prefetch";
import { useRecordMap } from "../../lib/recordMap";
import { distress, HELPLINE_URL } from "../../lib/safety";
import { absUrl } from "../../lib/site";
import { STATUS, statusForResult } from "../../lib/status";
import { cleanTitle } from "../../lib/text";
import { toast } from "../../lib/toast";
import type { FieldLib } from "../../lib/searchFields";
import LibraryNote from "../components/LibraryNote";
import UpdatesLine from "../components/UpdatesLine";

type Found = Extract<IdeaResult, { kind: "found" }>;
const EXAMPLE = "I want to test whether a short break restores self-control after a demanding task in office workers.";
const names = (libs: FieldLib[]) => libs.map((l) => l.name).join(libs.length > 2 ? ", " : " and ");

export default function IdeaCheck() {
  const [ready, setReady] = useState(false);
  const [text, setText] = useState("");
  const [libs, setLibs] = useState<FieldLib[]>([]);
  const [state, setState] = useState<"idle" | "busy" | "error" | "distress" | IdeaResult>("idle");
  const seq = useRef(0);
  const out = useRef<HTMLDivElement>(null);
  const recMap = useRecordMap();
  useEffect(() => setReady(true), []);

  const run = async (idea: string) => {
    const mine = ++seq.current;
    if (!idea.trim()) { setState({ kind: "short" }); return; }
    if (distress(idea)) { setState("distress"); return; }
    setState("busy");
    try {
      const manifest = (await getLibraries()) ?? await fetch(asset("/data/libraries.json")).then((r) => r.json());   // a failed first load can be tried again
      const all = (manifest?.libraries ?? []) as FieldLib[];
      if (!all.length) throw new Error("no libraries");
      setLibs(all);
      const r = await checkIdea(all, idea, () => seq.current === mine);
      if (!r || seq.current !== mine) return;
      setState(r);
      requestAnimationFrame(() => out.current?.focus({ preventScroll: true }));
      requestAnimationFrame(() => out.current?.scrollIntoView({ block: "nearest" }));
    } catch { if (seq.current === mine) setState("error"); }
  };

  const href = (r: ResultRow) => { const g = `/gap/${r.gap.slug}/`; return recMap[g] ? `/q/${recMap[g]}/` : g; };

  return (
    <section className="idea-check" aria-labelledby="idea-h">
      <h2 id="idea-h" className="sr-only">The idea check</h2>
      <noscript><p className="note-card">The idea check needs JavaScript, because it runs in your browser. Everything below works without it.</p></noscript>
      {/* drawn all at once, into the height idea.css keeps free: a line drawn earlier would be pushed down */}
      {ready && (<>
        <label className="idea-label" htmlFor="idea-text">Describe your research idea</label>
        <textarea id="idea-text" className="ctl-input idea-text" rows={4} maxLength={MAX_IDEA} value={text}
          autoComplete="off" autoCorrect="off" spellCheck={false} data-gramm="false" aria-describedby="idea-private idea-how"
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) { e.preventDefault(); void run(text); } }} />
        <p id="idea-private" className="idea-private"><strong>This runs in your browser. Your text is not sent to ResearchMap or to any AI service.</strong></p>
        <p className="idea-actions">
          <button type="button" className="btn btn-primary" data-act="idea_check_used" disabled={state === "busy"} onClick={() => void run(text)}>{state === "busy" ? "Checking…" : "Check this idea"}</button>
          <button type="button" className="btn btn-quiet" data-act="idea_check_used" onClick={() => { setText(EXAMPLE); void run(EXAMPLE); }}>Try an example</button>
        </p>
        <p id="idea-how" className="small muted">It matches your words with the words in our papers. It does not judge the idea. Use the terms papers use, such as
          &ldquo;working memory&rdquo;, rather than a title.</p>
      </>)}

      <div ref={out} tabIndex={-1} className="idea-out" aria-live="polite">
        {state === "busy" && <p className="loading-line" role="status"><span className="swatch" aria-hidden /> Reading the libraries…</p>}
        {state === "error" && <p role="alert">The libraries did not load. The connection may have dropped. Check your idea again to retry.</p>}
        {state === "distress" && (
          <div className="distress-note" role="note">
            <p><strong>This is a research tool, not a support service.</strong> It reads academic papers and cannot help with how you are feeling.</p>
            <p>If you are struggling, you deserve support from a person. You can find a free, confidential helpline in your country at{" "}
              <a href={HELPLINE_URL} target="_blank" rel="noopener noreferrer">findahelpline.com</a>. If you are in immediate danger, contact your local emergency number.</p>
          </div>
        )}
        {typeof state === "object" && state.kind === "short" && <p>Please add a little more: at least two words about the subject, for example what you would measure and in whom.</p>}
        {typeof state === "object" && state.kind === "none" && <NotCovered libs={libs} failed={state.failed} />}
        {typeof state === "object" && state.kind === "found" && <Results found={state} href={href} />}
      </div>
    </section>
  );
}

function NotCovered({ libs, failed }: { libs: FieldLib[]; failed: number }) {
  return (
    <div data-idea="none">
      <h3>Not covered here</h3>
      <p>Your words did not match any of our {libs.length} libraries. That does not mean nobody has studied it: we hold a few hundred papers on each of
        these subjects and nothing on any other.</p>
      {failed > 0 && <p role="alert">{failed} of them did not load, so this may change if you check again.</p>}
      <ul className="idea-libs">{libs.map((l) => <li key={l.slug}><Link prefetch={false} href={`/library/${l.slug}/`}>{l.name}</Link></li>)}</ul>
      <p className="small muted">If one of these is your subject, try again with the words its papers use.</p>
    </div>
  );
}

const shares = (words: string[]) => `Shares: ${words.slice(0, 6).join(", ")}`;

function Group({ id, title, none, children }: { id: string; title: string; none: string | null; children: ReactNode }) {
  return <section aria-labelledby={id} data-idea-group={id}><h3 id={id}>{title}</h3>{none ? <p className="muted">{none}</p> : <ul className="idea-list">{children}</ul>}</section>;
}

const edgeHead = (found: Found) => `Probably not covered. Closest subject: ${names(found.libs)}`;

function Results({ found, href }: { found: Found; href: (r: ResultRow) => string }) {
  const many = found.libs.length > 1;
  const row = (r: ResultRow) => (
    <li key={r.gap.slug}><Link prefetch={false} href={href(r)}>{r.gap.consumer.headline}</Link>
      <span className="small muted">{STATUS[statusForResult(r.gap.consumer.kind_id, r.gap.consumer.verdict, r.gap.consumer.headline) ?? "unchecked"].word}
        {many ? ` · ${r.lib.name}` : ""} · {shares(r.words)}</span></li>
  );
  const none = "None that we hold matches your words.";
  return (
    <div data-idea={found.edge ? "edge" : "found"} className="idea-results">
      <h3 className="idea-head">{found.edge ? edgeHead(found) : `Matches in ${names(found.libs)}`}</h3>
      {found.edge
        ? <p>{found.papers.length === 1 ? "This paper shares" : "These papers share"} words with your idea, but may be about something else. That does not mean nobody has studied it.</p>
        : <p>These share words with your idea. An empty list does not mean nobody has studied it.</p>}
      {found.failed > 0 && <p role="alert">{found.failed} {found.failed === 1 ? "library" : "libraries"} did not load and {found.failed === 1 ? "is" : "are"} not included.</p>}
      {found.libs.map((l) => <LibraryNote key={l.slug} note={l.not_advice_note} />)}
      <Actions found={found} href={href} />
      {!found.edge && <><Group id="idea-open" title="Questions still open" none={found.open.length ? null : none}>{found.open.map(row)}</Group>
      <Group id="idea-disagree" title="Studies that disagree" none={found.disagree.length ? null : none}>{found.disagree.map(row)}</Group>
      <Group id="idea-limits" title="Limits that keep coming up" none={found.limits.length ? null : none}>{found.limits.map(row)}</Group></>}
      <Group id="idea-papers" title={found.edge ? "Papers that share words" : "Papers to read"} none={found.papers.length ? null : none}>{found.papers.map((p) => (
        <li key={p.paper.wid}><Link prefetch={false} href={`/paper/${p.paper.wid}/`}>{cleanTitle(p.paper.title) || p.paper.wid}</Link>
          <span className="small muted">{p.paper.year ? `${p.paper.year} · ` : ""}{many ? `${p.lib.name} · ` : ""}{shares(p.words)}</span></li>))}
      </Group>
      <p className="small muted">{!found.edge && "Open means no later paper in our library was found to take it up. Disagreements were checked by AI, not by a person. "}Nothing here is validated yet.</p>
      <UpdatesLine />
    </div>
  );
}

/** The papers with every author we hold: the list file keeps three names, each paper's own file keeps them all. */
async function whole(rows: PaperRow[]): Promise<PaperLike[]> {
  return Promise.all(rows.map(async ({ paper: p, lib }) => {
    const base: PaperLike = { wid: p.wid, paper_id: `openalex:${p.wid}`, title: p.title, year: p.year, doi: p.doi, venue: p.venue, authors: p.authors, n_authors: p.n_authors };
    try {
      const r = await fetch(asset(`${lib.snapshot_path}/paper/${p.wid}.json`));
      if (!r.ok) return base;
      const full = await r.json();
      return { ...base, authors: full.authors ?? base.authors, n_authors: full.n_authors ?? base.n_authors };
    } catch { return base; }
  }));
}

function Actions({ found, href }: { found: Found; href: (r: ResultRow) => string }) {
  const copy = async () => {
    const part = (h: string, rows: ResultRow[]) => `## ${h}\n${rows.length ? rows.map((r) => `- ${r.gap.consumer.headline} ${absUrl(href(r))}`).join("\n") : "- None matched"}\n`;
    const body = ["# ResearchMap idea check\n", ...(found.edge ? [`${edgeHead(found)}. These papers may be about something else.\n`]
      : [part("Questions still open", found.open), part("Studies that disagree", found.disagree), part("Limits that keep coming up", found.limits)]),
      papersToMarkdown(await whole(found.papers), found.edge ? "Papers that share words" : "Papers to read"),
      "Matched by words, not judged. A research preview, not yet validated.", absUrl("/briefs/")].join("\n");
    try { await navigator.clipboard.writeText(body); toast("Results copied"); } catch { toast("Your browser blocked copying. Use the download buttons instead.", "warn"); }
  };
  const save = async (kind: "bib" | "ris") => {
    const ps = await whole(found.papers);
    if (kind === "bib") downloadText("researchmap-idea-check.bib", "application/x-bibtex", papersToBibtex(ps));
    else downloadText("researchmap-idea-check.ris", "application/x-research-info-systems", papersToRis(ps));
    toast(`Downloading ${ps.length} ${ps.length === 1 ? "paper" : "papers"} as .${kind}`);
  };
  return (
    <p className="idea-actions idea-export">
      <button type="button" className="cite-btn" data-act="exported" onClick={() => void copy()}>Copy the results</button>
      <button type="button" className="cite-btn" data-act="exported" disabled={!found.papers.length} onClick={() => void save("bib")}>BibTeX</button>
      <button type="button" className="cite-btn" data-act="exported" disabled={!found.papers.length} onClick={() => void save("ris")}>RIS</button>
      <button type="button" className="cite-btn" data-act="exported" onClick={() => window.print()}>Print</button>
    </p>
  );
}
