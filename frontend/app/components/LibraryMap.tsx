import Link from "next/link";
import Odometer from "./Odometer";
import { getLibraries, getSiteFacts } from "../../lib/data";
import { getTerrain } from "../../lib/terrainServer";
import { latestEvents, libraryTiles, plural } from "../../lib/survey";
import { getRecords, longDate, statusOf, STATUS } from "../../lib/records";
import Terrain, { MarkList } from "./Terrain";
import MapExplorer from "./MapExplorer";
import { Glyph } from "./Glyph";
import { KINDS } from "../../lib/kinds";

/** The library page's full-size map: pills, toggles per kind (counts on each), zoom, a tooltip, what was read,
 *  marks by kind and recent dated changes. Server-rendered; the marks are also a plain list below the map. */
export default function LibraryMap({ slug }: { slug: string }) {
  const libs = getLibraries().libraries;
  const lib = libs.find((l) => l.slug === slug);
  const terrain = getTerrain(slug);
  const tile = libraryTiles().find((t) => t.slug === slug);
  const fact = getSiteFacts().libraries.find((f) => f.slug === slug);
  if (!lib || !tile) return null;
  const facts = getSiteFacts().libraries;
  const shortName = (l: { slug: string; name: string }) => facts.find((f) => f.slug === l.slug)?.short_name ?? l.name;
  const events = latestEvents(3, slug);
  // flagged by code, nobody has checked them by hand: their own toggle and count, never folded into the real ones
  const unchecked = getRecords().filter((r) => r.library === slug && r.status === "listed" && statusOf(r) === "unchecked").length;
  const toggles = [
    { id: "open", n: tile.open, label: KINDS.open.many, shape: "circle" as const },
    { id: "dis", n: tile.real, label: KINDS.real.many, shape: "diamond" as const },
    { id: "unchecked", n: unchecked, label: STATUS.unchecked.word, shape: STATUS.unchecked.shape },
    { id: "limit", n: tile.limits, label: KINDS.limit.many, shape: "triangle" as const },
    { id: "bridge", n: tile.methods, label: KINDS.method.many, shape: "bridge" as const },
  ].filter((t) => t.n > 0);
  // The disagreement check ran and listed none: say so next to the counts, in the data's own words (this library only).
  const dis = fact?.results.find((r) => r.type === "unresolved_contradictions");
  const zero = dis && dis.count === 0 && dis.note && (fact?.disagreement_check?.classified ?? 0) > 0 && unchecked === 0
    ? <p className="lmap-zero small" role="note">{KINDS.real.many} <span className="tnum">0</span>: {dis.note}.</p> : null;
  return (
    <section className="lmap" aria-label={`The ${lib.name} map`}>
      <div className="lmap-head">
        <div>
          <h1 className="lmap-title">{lib.name}</h1>
          <p className="lead">{lib.blurb || `What is in the ${lib.name} library, what we could read of it, and what the tool found.`}</p>
        </div>
        <div className="lmap-actions">
          <Link prefetch={false} className="btn" href={`/papers/?lib=${slug}`}>Papers as .bib</Link>
          <Link prefetch={false} className="btn btn-dark" href={`/questions/?lib=${slug}`}>List every question</Link>
        </div>
      </div>
      <nav className="lmap-pills" aria-label="Switch library">
        {libs.map((l) => (
          <Link prefetch={false} key={l.slug} href={`/library/${l.slug}/`} className="hero-pill-link" title={l.name} aria-current={l.slug === slug ? "page" : undefined}>
            {shortName(l)}
          </Link>
        ))}
      </nav>
      {lib.not_advice_note && <p className="not-advice" role="note"><strong>Note:</strong> {lib.not_advice_note}</p>}
      <div className="lmap-grid">
        <div className="lmap-main">
          {terrain ? (
            <>
              {toggles.map((t) => <input key={t.id} type="checkbox" id={`tg-${t.id}`} className="tg" defaultChecked />)}
              <div className="lmap-toolbar" role="group" aria-label="Show or hide kinds of mark">
                {toggles.map((t) => (
                  <label key={t.id} htmlFor={`tg-${t.id}`} className="tg-label"><Glyph shape={t.shape} /> {t.label} <span className="tnum">{t.n}</span></label>
                ))}
              </div>
              {zero}
              <MapExplorer list={<MarkList data={terrain} limit={60} />}>
                <Terrain data={terrain} crop theme="chart" labels />
              </MapExplorer>
              <p className="lmap-caption">Each dot is one of {terrain.n} papers. {terrain.caption.replace(/^Each dot is one paper\.\s*/, "")}</p>
            </>
          ) : (
            <><p className="muted">This library&rsquo;s map is drawn on the next weekly update. Until then its marks are listed below.</p>{zero}</>
          )}
        </div>
        <aside className="lmap-side">
          <div className="rail-card">
            <h2>What was read</h2>
            <p className="read-figs"><span><strong className="tnum"><Odometer value={tile.papers} /></strong> papers</span>
              {fact && <span><strong className="tnum">{fact.full_text}</strong> read in full text</span>}</p>
            {fact && <p className="small muted">The other {fact.abstract_only} were read from abstracts only, which say less about each paper&rsquo;s limits.</p>}
          </div>
          <div className="rail-card">
            <h2>Marks in this library</h2>
            <ul className="mark-counts">
              <li><span className="status"><Glyph shape="circle" /> {KINDS.open.one}</span><span className="tnum"><Odometer value={tile.open} /></span></li>
              <li><span className="status"><Glyph shape="diamond" /> Disagreement: real</span><span className="tnum"><Odometer value={tile.real} /></span></li>
              {unchecked > 0 && <li><span className="status"><Glyph shape={STATUS.unchecked.shape} /> {STATUS.unchecked.word}</span><span className="tnum">{unchecked}</span></li>}
              <li><span className="status"><Glyph shape="triangle" /> {KINDS.limit.one}</span><span className="tnum">{tile.limits}</span></li>
              <li><span className="status"><Glyph shape="bridge" /> {KINDS.method.one}</span><span className="tnum">{tile.methods}</span></li>
            </ul>
          </div>
          {events.length > 0 && (
            <div className="rail-card">
              <h2>Changed recently</h2>
              <ol className="changed-list">
                {events.map((e) => (
                  <li key={e.qid + e.date + e.line}><time dateTime={e.date}>{longDate(e.date)}</time>
                    <Link prefetch={false} href={`/q/${e.qid}/`} title={e.titleFull}>{e.label}: {e.title}</Link></li>
                ))}
              </ol>
            </div>
          )}
          <p className="small muted">{plural(tile.papers, "paper")} in {lib.name}.</p>
        </aside>
      </div>
      <p className="page-purpose small">
        <strong>Libraries</strong> show one field at a time: its map, what was read and what it found.{" "}
        To follow a single question across every field, use <Link prefetch={false} href="/questions/">Questions</Link>.
      </p>
    </section>
  );
}
