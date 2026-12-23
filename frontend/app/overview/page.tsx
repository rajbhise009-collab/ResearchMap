import type { Metadata } from "next";
import Link from "next/link";
import { pageMeta } from "../../lib/meta";
import { getSiteFacts, siteTotals } from "../../lib/data";
import { drawnTraces, kindCounts, latestEvents, libraryTiles, plural } from "../../lib/survey";
import { cleanTitle } from "../../lib/text";
import { longDate, STATUS } from "../../lib/records";
import { Glyph } from "../components/Glyph";
import { PageHeader, StatusLabel } from "../components/ui-kit";
import ContinueHere from "./ContinueHere";
import { histLine } from "../../lib/histLine";

export const metadata: Metadata = pageMeta({
  title: "Overview: libraries, recent changes and your saved work",
  description: "Pick up where you left off, open a library, and see what changed in the question records this week.",
  path: "/overview/",
});

export default function Overview() {
  const tiles = libraryTiles();
  const total = siteTotals();
  const facts = getSiteFacts().libraries;
  const events = latestEvents(3);
  const open = drawnTraces();
  const built = facts.map((f) => f.built).filter(Boolean).sort().slice(-1)[0];
  return (
    <div className="overview">
      <PageHeader title="Where to start"
        lede={<>Pick up where you left off, or open one of {total.libraries} libraries: {total.papers.toLocaleString("en")} papers, {total.fullText.toLocaleString("en")} of them read in full text and the rest from abstracts.</>}
        actions={<Link prefetch={false} className="btn btn-primary" href="/library/">Search a library</Link>} />

      <section className="pg-sec" aria-labelledby="ov-continue">
        <h2 id="ov-continue" className="pg-h">Continue where you left off</h2>
        <ContinueHere />
      </section>

      {open.length > 0 && (
        <section className="pg-sec" aria-labelledby="ov-open">
          <h2 id="ov-open" className="pg-h">Questions the papers left open</h2>
          <ul className="ov-open">
            {open.map((t) => (
              <li key={t.slug}>
                <span className="status"><Glyph shape="circle" /> Open</span>
                <div>
                  <p className="lit"><Link prefetch={false} href={`/q/${t.qid}/`} data-from-paper="">{t.question}</Link></p>
                  <p className="small muted">Raised in <span data-from-paper="">{cleanTitle(t.source.title)}</span> ({t.year}), as extracted. {plural(t.near, "later paper")} in
                    the {t.lib.name} library came close; none was found to take it up.</p>
                </div>
              </li>
            ))}
          </ul>
          <p><Link prefetch={false} href="/questions/?status=open">All {kindCounts().open} open questions</Link>{" "}
            <span className="small muted">Shown here: picked by code each week, not ranked.</span></p>
        </section>
      )}

      <section className="pg-sec" aria-labelledby="ov-libs">
        <h2 id="ov-libs" className="pg-h">Libraries</h2>
        <div className="card-grid stagger">
          {tiles.map((t) => {
            const f = facts.find((x) => x.slug === t.slug);
            return (
              <Link prefetch={false} key={t.slug} href={`/library/${t.slug}/`} className="card ov-lib">
                <span className="card-h">{t.name}</span>
                <span className="small muted">{plural(t.papers, "paper")}{f ? `, ${f.full_text} in full text` : ""}{f?.built ? ` · built ${longDate(f.built)}` : ""}</span>
                <span className="ov-counts">
                  <StatusLabel role="open" n={t.open} />
                  <StatusLabel role="conflict" n={t.real} />
                  <StatusLabel role="limit" n={t.limits} />
                  {t.methods > 0 && <StatusLabel role="transfer" n={t.methods} />}
                </span>
              </Link>
            );
          })}
        </div>
      </section>

      <section className="pg-sec" aria-labelledby="ov-recent">
        <h2 id="ov-recent" className="pg-h">Recent changes in the records</h2>
        <p className="small muted">The newest dated events across every library{built ? `; libraries last rebuilt ${longDate(built)}` : ""}. Every record keeps its full history.</p>
        <ol className="ov-events">
          {events.map((e) => (
            <li key={e.qid + e.date + e.line}>
              <time className="mono" dateTime={e.date}>{longDate(e.date)}</time>
              <span className="status"><Glyph shape={STATUS[e.status].shape} /> {e.label}</span>
              <Link prefetch={false} href={`/q/${e.qid}/`} title={e.titleFull}>{e.title}</Link>
              <span className="small muted">{histLine(e.line, 200)}{e.more ? ` ${plural(e.more, "other record")} in this library changed the same way that day.` : ""}</span>
            </li>
          ))}
        </ol>
        <p><Link prefetch={false} href="/questions/">All question records</Link></p>
      </section>
    </div>
  );
}
