import type { Metadata } from "next";
import Link from "next/link";
import { pageMeta } from "../../lib/meta";
import { getSiteFacts } from "../../lib/data";
import { latestEvents, libraryTiles, plural } from "../../lib/survey";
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
  const facts = getSiteFacts().libraries;
  const events = latestEvents(6);
  const built = facts.map((f) => f.built).filter(Boolean).sort().slice(-1)[0];
  return (
    <div className="overview">
      <PageHeader title="Where to start"
        lede={<>Pick up where you left off, or open one of {tiles.length} libraries. Every count here comes from the published records.</>}
        actions={<Link prefetch={false} className="btn btn-primary" href="/library/">Search a library</Link>} />

      <section className="pg-sec" aria-labelledby="ov-continue">
        <h2 id="ov-continue" className="pg-h">Continue where you left off</h2>
        <ContinueHere />
      </section>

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
