import Link from "next/link";
import { getLanguage, getSiteFacts, getLibraries } from "../lib/data";
import { getBriefs } from "../lib/briefs";
import { getRecords, getRecord, plain, statusOf, longDate } from "../lib/records";
import Ask from "./components/Ask";
import LibraryScopedHero from "./components/LibraryScopedHero";
import StatusLine from "./components/StatusLine";
import { pageMeta } from "../lib/meta";
import { site } from "../lib/site";
import RequestLink from "./components/RequestLink";
import fs from "fs";
import path from "path";

interface Highlight { slot: string; label: string; qid: string; kind: "open question" | "disagreement" | "limitation"; library: string; title: string;
                      verdict: string | null; status: "listed" | "no longer listed"; first_seen: string | null; events: number }
/** Cards picked by code in rotation (backend/app/api/highlights.py), a new draw each weekly run. */
function highlights(): Highlight[] {
  const f = path.join(process.cwd(), "public", "data", "highlights.json");
  return fs.existsSync(f) ? (JSON.parse(fs.readFileSync(f, "utf8")).items as Highlight[]) : [];
}

const PROMISE = "Is this research question still open, where do studies disagree, and why?";

export const metadata = pageMeta({
  title: `${site.siteName} — ${getLanguage().ui.tagline}`,
  fullTitle: true,
  description: `${site.siteName} reads one subject's research papers and lists questions they leave open, recurring limits and apparent disagreements, each linked to the papers behind it. A starting point, not a verdict.`,
  path: "/",
});

/** One real record to show what a question looks like: a hand-checked
 *  disagreement with the longest history (ties by id), else any record. */
function exampleRecord() {
  const all = getRecords();
  const pick = all.filter((r) => r.kind === "disagreement" && r.verdict === "genuine" && r.status === "listed")
    .sort((a, b) => b.events - a.events || a.qid.localeCompare(b.qid))[0] ?? all[0];
  return pick ? getRecord(pick.qid) : null;
}

export default function Landing() {
  const lang = getLanguage();
  const facts = getSiteFacts().libraries;
  const libs = getLibraries().libraries;
  const ex = exampleRecord();
  const brief = getBriefs()[0];
  const records = getRecords();
  const papers = facts.reduce((n, f) => n + f.papers, 0);
  const updated = facts.map((f) => f.built).filter(Boolean).sort().slice(-1)[0];
  const exLib = ex ? libs.find((l) => l.slug === ex.library) : null;
  const cards = highlights().filter((h) => h.qid !== ex?.qid).slice(0, 4);
  const libOf = (slug: string) => libs.find((l) => l.slug === slug);
  return (
    <>
      <LibraryScopedHero promise={PROMISE} tagline={lang.ui.tagline} qualifier={lang.ui.headline_qualifier} facts={facts}>
        {/* The search sits inside the hero, right under the headline: the
            one primary action. Ask fetches the active library's gaps and
            papers itself; the props are only a fallback, so nothing is
            embedded in the HTML. */}
        <Ask lang={lang} gaps={[]} papers={[]} />
      </LibraryScopedHero>

      <section className="home-more" aria-label="Ways in">
        <div className="trust-strip" aria-label="Live numbers">
          <span><strong>{libs.length}</strong> libraries</span>
          <span><strong>{papers.toLocaleString("en")}</strong> papers read</span>
          <span><strong>{records.length}</strong> questions tracked, each with a dated history</span>
          {updated && <span>Last updated <strong>{longDate(updated)}</strong></span>}
          <span><Link href="/accuracy/">Not yet validated: what we have measured</Link></span>
        </div>

        {ex && (
          <div className="example-q">
            <div className="eyebrow">An example question · {exLib?.short_name || exLib?.name}</div>
            <h2><Link href={`/q/${ex.qid}/`}>{plain(ex.title)}</Link></h2>
            <StatusLine status={statusOf(ex, ex.history)} explain />
            <p className="small">First seen {longDate(ex.first_seen)} · {ex.history.length} dated event{ex.history.length === 1 ? "" : "s"}
              {" "}· {ex.paper_ids.length} papers. <Link href={`/q/${ex.qid}/`}>See its history and evidence →</Link></p>
          </div>
        )}

        <nav className="lib-pills" aria-label="The libraries">
          {libs.map((l) => {
            const f = facts.find((x) => x.slug === l.slug);
            return (
              <Link key={l.slug} href={`/library/${l.slug}/`} className="lib-pill">
                {l.short_name || l.name} <span className="tnum">{(f?.papers ?? l.n_papers).toLocaleString("en")}</span>
                <span className="sr-only"> papers</span>
              </Link>
            );
          })}
        </nav>

        {cards.length > 0 && (
          <section className="highlights" aria-labelledby="highlights-h">
            <h2 id="highlights-h" className="section-eyebrow">From the libraries this week</h2>
            <p className="small muted">Picked by code in rotation from the question records, a new set each weekly
              update. Not a ranking.</p>
            <ul className="highlight-cards">
              {cards.map((c) => {
                const l = libOf(c.library);
                return (
                  <li key={c.qid} className="highlight-card">
                    <div className="eyebrow">{c.label} · {l?.short_name || l?.name}</div>
                    <h3><Link href={`/q/${c.qid}/`}>{plain(c.title)}</Link></h3>
                    <StatusLine status={statusOf(c)} />
                    {l?.not_advice_note && <p className="hl-note small">{l.not_advice_note.split(/(?<=\.)\s/)[0]}</p>}
                    <p className="small muted">First seen {longDate(c.first_seen)} · record {c.qid}</p>
                  </li>
                );
              })}
            </ul>
          </section>
        )}

        <nav className="ways-in" aria-label="Three ways in">
          <a href="#ask-input"><strong>Search a question</strong><span>Type your question; we show what the library holds on it, or say plainly that it holds nothing.</span></a>
          <Link href="/library/"><strong>Browse the libraries</strong><span>{libs.length} subjects, what each holds, and what changed.</span></Link>
          {brief
            ? <Link href={`/briefs/${brief.slug}/`}><strong>See a sample brief</strong><span>A proposal check on one question: {brief.question}</span></Link>
            : <Link href="/briefs/"><strong>See a sample brief</strong><span>A proposal check on one question.</span></Link>}
        </nav>

        <RequestLink context="home page" />
      </section>
    </>
  );
}
