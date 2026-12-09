import Link from "next/link";
import { getLanguage, getSiteFacts, getLibraries } from "../lib/data";
import { getBriefs } from "../lib/briefs";
import { getRecords, getRecord, plain, statusOf, longDate } from "../lib/records";
import Ask from "./components/Ask";
import LibraryScopedHero from "./components/LibraryScopedHero";
import StatusLine from "./components/StatusLine";
import { pageMeta } from "../lib/meta";
import { site } from "../lib/site";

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

        <nav className="ways-in" aria-label="Three ways in">
          <a href="#ask-input"><strong>Search a question</strong><span>Type your question; we show what the library holds on it, or say plainly that it holds nothing.</span></a>
          <Link href="/library/"><strong>Browse the libraries</strong><span>{libs.length} subjects, what each holds, and what changed.</span></Link>
          {brief
            ? <Link href={`/briefs/${brief.slug}/`}><strong>See a sample brief</strong><span>A proposal check on one question: {brief.question}</span></Link>
            : <Link href="/briefs/"><strong>See a sample brief</strong><span>A proposal check on one question.</span></Link>}
        </nav>
      </section>
    </>
  );
}
