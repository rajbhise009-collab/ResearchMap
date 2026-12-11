import Link from "next/link";
import { getLanguage, getSiteFacts, getLibraries } from "../lib/data";
import { plain, longDate, getRecords, STATUS } from "../lib/records";
import { getTerrain } from "../lib/terrainServer";
import {
  featuredOpen, specimens, limitSpecimen, methodSpecimen, kindCounts, followUpCheck, latestEvents, libraryTiles,
  emptyCheck, highlightedSentence, plural,
} from "../lib/survey";
import Ask from "./components/Ask";
import Terrain from "./components/Terrain";
import HeroPills from "./components/HeroPills";
import LibraryCard from "./components/LibraryCard";
import dynamic from "next/dynamic";
// below the fold: loaded after the first paint so it never counts against the home page's first JavaScript
const WatchBar = dynamic(() => import("./components/WatchBar"), { ssr: false });
import { Glyph } from "./components/Glyph";
import { KINDS } from "../lib/kinds";
import { pageMeta } from "../lib/meta";
import { site } from "../lib/site";
import { requestMailto } from "./components/RequestLink";
import fs from "fs";
import path from "path";

export const metadata = pageMeta({
  title: `${site.siteName} — ${getLanguage().ui.tagline}`,
  fullTitle: true,
  description: `${site.siteName} reads one subject's research papers and lists questions they leave open, recurring limits and apparent disagreements, each linked to the papers behind it. A starting point, not a verdict.`,
  path: "/",
});

interface Highlight { slot: string; label: string; qid: string; kind: string; library: string; title: string; title_full?: string; first_seen: string | null }
/** Cards picked by code in rotation (backend/app/api/highlights.py), a new draw each weekly run. */
function readHighlights(): Highlight[] {
  const f = path.join(process.cwd(), "public", "data", "highlights.json");
  return fs.existsSync(f) ? (JSON.parse(fs.readFileSync(f, "utf8")).items as Highlight[]) : [];
}

const dateShort = (iso: string | null) => (iso ? longDate(iso).replace(/^(\d+) (\w{3})\w* (\d{4})$/, "$1 $2 $3") : "");

export default function Landing() {
  const lang = getLanguage();
  const facts = getSiteFacts().libraries;
  const libs = getLibraries().libraries;
  const tiles = libraryTiles();
  const counts = kindCounts();
  const feat = featuredOpen();
  const heroSlug = feat?.lib.slug ?? tiles[0]?.slug;
  const terrain = heroSlug ? getTerrain(heroSlug) : null;
  const papers = facts.reduce((n, f) => n + f.papers, 0);
  const updated = facts.map((f) => f.built).filter(Boolean).sort().slice(-1)[0];
  const lastRun = latestEvents(1)[0]?.date ?? updated;
  const fup = followUpCheck();
  const specs = specimens();
  const spec = specs[0] ?? null;
  const limit = limitSpecimen();
  const method = methodSpecimen();
  const zero = emptyCheck();
  const events = latestEvents(4);
  const mark = feat && terrain?.marks.find((m) => m.id === feat.record.qid);
  const where = mark ? { x: (mark.pts[0][0] / (terrain?.W ?? 1000)) * 100, y: (mark.pts[0][1] / (terrain?.H ?? 620)) * 100 } : null;
  const hl = feat?.source && feat.record.title ? highlightedSentence(plain(feat.record.title), feat.source.abstract) : null;
  const cards = readHighlights().filter((h) => h.qid !== feat?.record.qid && h.qid !== spec?.qid).slice(0, 4);
  const sampleProof = hl ?? (spec ? highlightedSentence(spec.a.claim, spec.a.paper.abstract) : null);

  return (
    <div className="home">
      {/* ---- 1. the survey reveal: a real map with a real open question pinned to it ---- */}
      <section className="hero-field field" aria-labelledby="home-h1">
        <div className="hero-copy">
          <h1 id="home-h1" className="display hero-h1">Is your research question still open?</h1>
          <p className="lead hero-lead">ResearchMap reads a field&rsquo;s papers and marks what is open, disputed or stuck,
            each traced to the sentences behind it.</p>
          <Ask lang={lang} gaps={[]} papers={[]} hero />
          <LibraryCard facts={facts} />
          <p className="hero-scope">
            <span className="live-dot" aria-hidden="true" />
            <span><strong>{papers.toLocaleString("en")}</strong> papers in {libs.length} libraries</span>
            <span>Redrawn weekly, last on {longDate(lastRun)}</span>
          </p>
          <p className="hero-tagline">Find research questions nobody has answered yet.{" "}
            <span>Open means no later paper in the library followed it up.</span></p>
          {spec && <p className="hero-example">Or open a checked example: <Link href={`/q/${spec.qid}/`}>{spec.title}</Link></p>}
          <HeroPills libs={tiles.map((t) => ({ slug: t.slug, short: t.short, papers: t.papers }))} active={heroSlug} />
        </div>
        <div className="hero-map" aria-label="A map of one library's papers">
          <div id="hero-terrain" className="hero-terrain">
            {terrain && <Terrain data={terrain} featured={feat?.record.qid} animate theme="field" />}
          </div>
          <ul className="legend" aria-label="Map key">
            <li><Glyph shape="circle" /> {KINDS.open.one}</li>
            <li><Glyph shape="diamond" /> {KINDS.real.one}</li>
            <li><Glyph shape={STATUS.unchecked.shape} /> {STATUS.unchecked.word}</li>
            <li><Glyph shape="triangle" /> {KINDS.limit.one}</li>
            <li><Glyph shape="bridge" /> {KINDS.method.one}</li>
            <li className="legend-note">Each dot is a paper. Nearby papers say similar things.</li>
          </ul>
          {feat && where && (
            <aside className="callout" style={{ "--cx": `${where.x}%`, "--cy": `${where.y}%` } as React.CSSProperties}
                   data-side={where.x > 58 ? "left" : "right"} aria-label="The featured open question">
              <p className="callout-kind"><Glyph shape="circle" />{feat.sinceYear ? `Open since ${feat.sinceYear}` : "Open question"}</p>
              <p className="lit lit-md callout-q">{plain(feat.record.title)}</p>
              <p className="callout-meta">Future-work item, as extracted{feat.sinceYear ? ` from a ${feat.sinceYear} paper` : ""}
                {feat.source ? ` in ${feat.lib.name}` : ""}.
                {feat.later != null && <> {plural(feat.later, "later paper")} came close; none followed it up.</>}</p>
              {feat.later != null && feat.later > 0 && (
                <p className="dots" aria-hidden="true">{Array.from({ length: Math.min(feat.later, 24) }, (_, i) => <i key={i} />)}</p>
              )}
              <Link className="callout-link" href={`/q/${feat.record.qid}/`}>See the evidence</Link>
              <p className="callout-note">Picked by code each week from the open questions. Not a ranking.</p>
            </aside>
          )}
        </div>
      </section>

      {/* ---- 2. what the map marks ---- */}
      <section className="sec marks-sec" aria-labelledby="marks-h">
        <h2 id="marks-h" className="sec-h">What the map marks</h2>
        <p className="sec-lead">Each mark comes from sentences in real papers. Open one to read them.</p>
        <div className="kinds">
          <input type="radio" name="kind" id="k-dis" className="kind-radio" defaultChecked={!!spec} disabled={!spec} />
          <input type="radio" name="kind" id="k-open" className="kind-radio" defaultChecked={!spec} disabled={!feat} />
          <input type="radio" name="kind" id="k-lim" className="kind-radio" disabled={!limit} />
          <input type="radio" name="kind" id="k-met" className="kind-radio" disabled={!method} />
          <fieldset className="kind-list">
            <legend className="sr-only">Kind of mark</legend>
            <label htmlFor="k-open"><Glyph shape="circle" size={18} /><span><strong>{KINDS.open.one}</strong><em className="tnum">{counts.open}</em>
              <small>{KINDS.open.blurb}</small></span></label>
            <label htmlFor="k-dis"><Glyph shape="diamond" size={18} /><span><strong>{KINDS.real.one}</strong><em className="tnum">{counts.real}</em>
              <small>{KINDS.real.blurb}</small></span></label>
            <label htmlFor="k-lim"><Glyph shape="triangle" size={18} /><span><strong>{KINDS.limit.one}</strong><em className="tnum">{counts.limits}</em>
              <small>{KINDS.limit.blurb}</small></span></label>
            <label htmlFor="k-met"><Glyph shape="bridge" size={18} /><span><strong>{KINDS.method.one}</strong><em className="tnum">{counts.methods}</em>
              <small>{KINDS.method.blurb}</small></span></label>
          </fieldset>
          <div className="specimens">
            {spec && (
              <article className="specimen sp-dis" aria-label="A disagreement, as a specimen">
                <p className="sp-status"><span className="status"><Glyph shape="diamond" /> Disagreement: real</span>
                  <span className="muted"> checked by hand against the abstracts</span>
                  <span className="sp-tag">{spec.lib.name}</span></p>
                <h3 className="sp-title">{spec.title}</h3>
                <div className="face">
                  {[spec.a, spec.b].map((s, i) => (
                    <div className="face-side" key={i}>
                      <p className="face-head"><span>Paper {i ? "B" : "A"}</span><span className="chip">{s.paper.year}</span></p>
                      <p className="small muted">Claim, as extracted</p>
                      <p className="lit lit-md">{s.claim}</p>
                      <p className="lit face-paper">{s.paper.title}</p>
                      <p className="small muted">{[s.paper.venue, s.paper.year].filter(Boolean).join(", ")}</p>
                    </div>
                  ))}
                  <svg className="fault" viewBox="0 0 26 300" preserveAspectRatio="none" aria-hidden="true">
                    <path className="trace" pathLength={1} fill="none" stroke="var(--fault)" strokeWidth={2.2}
                      d="M13 0 L13 50 L6 62 L20 76 L6 90 L20 104 L6 118 L20 132 L6 146 L20 160 L6 174 L20 188 L6 202 L13 214 L13 300" />
                  </svg>
                </div>
                <div className="sp-foot">
                  <p className="small">{spec.citesBoth != null && <><strong>{spec.citesBoth.toLocaleString("en")}</strong> papers cite both. </>}
                    {spec.lib.not_advice_note ? "Research analysis, not medical advice." : ""}</p>
                  <Link className="btn btn-dark" href={`/q/${spec.qid}/`}>Open the question</Link>
                </div>
              </article>
            )}
            {feat && (
              <article className="specimen sp-open" aria-label="An open question, as a specimen">
                <p className="sp-status"><span className="status"><Glyph shape="circle" /> Open</span>
                  <span className="muted"> no later paper here followed it up</span>
                  <span className="sp-tag">{feat.lib.name}</span></p>
                <p className="small muted">Future-work item, as extracted{feat.sinceYear ? ` from a ${feat.sinceYear} paper` : ""}</p>
                <h3 className="sp-title lit lit-lg">{plain(feat.record.title)}</h3>
                <div className="sp-foot"><p className="small">{feat.later != null && <>{plural(feat.later, "later paper")} came close; none followed it up.</>}</p>
                  <Link className="btn btn-dark" href={`/q/${feat.record.qid}/`}>Open the question</Link></div>
              </article>
            )}
            {limit && (
              <article className="specimen sp-lim" aria-label="A recurring limit, as a specimen">
                <p className="sp-status"><span className="status"><Glyph shape="triangle" /> Recurring limit</span>
                  <span className="muted"> several teams report the same wall</span>
                  <span className="sp-tag">{limit.lib.name}</span></p>
                <h3 className="sp-title">{plain(limit.record.title)}</h3>
                <div className="sp-foot"><p className="small">{plural(limit.record.paper_ids.length, "paper")} report it.</p>
                  <Link className="btn btn-dark" href={`/q/${limit.record.qid}/`}>Open the question</Link></div>
              </article>
            )}
            {method && (
              <article className="specimen sp-met" aria-label="A method that might transfer, as a specimen">
                <p className="sp-status"><span className="status"><Glyph shape="bridge" /> Method that might transfer</span>
                  <span className="muted"> not yet verified</span>
                  <span className="sp-tag">{method.lib.name}</span></p>
                <h3 className="sp-title">{method.headline}</h3>
                <div className="sp-foot"><p className="small">Proposed by code from similar wording. No one has checked it.</p>
                  <Link className="btn btn-dark" href={`/gap/${method.slug}/`}>Open the lead</Link></div>
              </article>
            )}
          </div>
        </div>
      </section>

      <p className="what-it-does">Each library holds the papers on one subject. ResearchMap marks the {KINDS.open.many.toLowerCase()}, {KINDS.real.many.toLowerCase()}, {KINDS.limit.many.toLowerCase()} and {KINDS.method.many.toLowerCase()} it finds in them, and only in them. A starting point for reading, not a verdict.</p>

      {cards.length > 0 && (
        <section className="sec sec-tight" aria-labelledby="picked-h">
          <h2 id="picked-h" className="sec-h sec-h-sm">From the libraries this week</h2>
          <p className="sec-lead">Picked by code in rotation from the question records, a new set each weekly update. Not a ranking.</p>
          <ul className="picked">
            {cards.map((c) => (
              <li key={c.qid} className="highlight-card">
                <p className="small muted">{c.kind === "open question" ? KINDS.open.one : c.kind === "disagreement" ? KINDS.real.one : c.kind === "limitation" ? KINDS.limit.one : c.label} · {libs.find((l) => l.slug === c.library)?.name}</p>
                <p className={c.kind === "open question" ? "lit picked-t" : "picked-t"}><Link href={`/q/${c.qid}/`} title={c.title_full}>{plain(c.title)}</Link></p>
                <p className="small muted">First seen {longDate(c.first_seen)} · record {c.qid}</p>
              </li>
            ))}
          </ul>
        </section>
      )}

      {/* ---- 3. built to be checked ---- */}
      <section className="sec" aria-labelledby="checked-h">
        <h2 id="checked-h" className="sec-h">Built to be checked</h2>
        <p className="sec-lead">A gap you can&rsquo;t verify is a guess. Everything here can be traced and tested.</p>
        <div className="proofs">
          <div className="proof">
            <div className="proof-vis flow" aria-hidden="true">
              <span className="flow-box">A paper&rsquo;s future-work line</span><span className="flow-arrow" />
              <span className="flow-box">Checked against {feat?.later != null ? plural(feat.later, "later paper") : "later papers"}</span>
              <span className="flow-arrow" /><span className="status"><Glyph shape="circle" /> Open</span>
            </div>
            <h3>Code decides, not a chatbot</h3>
            <p>Language models only lift sentences out of papers. Published rules decide what counts as open.</p>
          </div>
          <div className="proof">
            <div className="proof-vis quote">
              <p className="small">From the abstract</p>
              {sampleProof
                ? <p className="lit lit-md">{sampleProof.before} <mark className="hit">{sampleProof.hit}</mark> {sampleProof.after}</p>
                : <p className="lit lit-md">Each claim links to the sentence it came from.</p>}
            </div>
            <h3>Every mark shows its receipts</h3>
            <p>Open any mark to see the extracted claims, the abstract or full text they came from, and how the result was checked.</p>
          </div>
          <div className="proof">
            <div className="proof-vis zero">
              <span className="zero-n">0</span>
              <span className="small">{zero ? <>real disagreements in {zero.classified.toLocaleString("en")} closely matched claim pairs</> : "real disagreements found where none exist"}</span>
            </div>
            <h3>It says when it finds nothing</h3>
            <p>{zero ? <>In the {zero.library} library the disagreement check came back empty, so the map shows none.</> : "When a check finds nothing, the map shows nothing."}</p>
          </div>
        </div>
        <dl className="ledger" aria-label="How to check this site">
          <div className="ledger-row">
            <dt>Where the papers come from</dt>
            <dd>
              <p>{lang.attribution.intro}</p>
              <ul className="ledger-sources">
                {lang.attribution.items.map(([name, url, note]) => (
                  <li key={name}><a href={url} target="_blank" rel="noopener noreferrer">{name}</a>
                    <span className="muted">, {note}</span></li>
                ))}
              </ul>
            </dd>
          </div>
          <div className="ledger-row">
            <dt>Who decides</dt>
            <dd><p>Language models only lift sentences out of papers. What counts as open, disputed or stuck is decided by
              published code rules. <Link href="/method/">Read the method</Link>.</p></dd>
          </div>
          <div className="ledger-row">
            <dt>Where each mark leads</dt>
            <dd><p>Each mark opens a record: the claim as extracted, the paper it came from and, where code can find one, the
              closest sentence in that paper&rsquo;s abstract.{" "}
              {spec ? <Link href={`/q/${spec.qid}/#evidence`}>See the evidence on one record</Link> : null}</p></dd>
          </div>
          <div className="ledger-row">
            <dt>How often the check is right</dt>
            <dd><p>{fup
              ? <>When the follow-up check says a later paper takes up a question, a hand check agreed in about {fup.pct} of 100
                cases{fup.n ? ` (${fup.n} pairs, labelled by ${fup.by})` : ""}.</>
              : "The follow-up check has not been measured."}{" "}
              <strong>Not yet validated.</strong> <Link href="/accuracy/">See what has and hasn&rsquo;t been measured</Link>.</p></dd>
          </div>
        </dl>
      </section>

      {/* ---- 4. redrawn every week ---- */}
      <section className="sec" aria-labelledby="weekly-h">
        <h2 id="weekly-h" className="sec-h">The map is redrawn every week</h2>
        <p className="sec-lead">Questions are tracked, not made up on the spot. Each keeps a dated history, including the day a newer paper answers it.</p>
        <ol className="week-log">
          {events.map((e) => (
            <li key={e.qid + e.date + e.line}>
              <time dateTime={e.date}>{dateShort(e.date)}</time>
              <p className="status"><Glyph shape={STATUS[e.status].shape} /> {e.label}</p>
              <p className="lit"><Link href={`/q/${e.qid}/`} title={e.titleFull}>{e.title}</Link></p>
              <p className="small muted">{e.line}</p>
            </li>
          ))}
        </ol>
        <WatchBar />
      </section>

      {/* ---- 5. fields mapped so far ---- */}
      <section className="sec" aria-labelledby="fields-h">
        <h2 id="fields-h" className="sec-h">{plural(libs.length, "library", "libraries")} mapped so far</h2>
        <p className="sec-lead">Each map is drawn from that library&rsquo;s own papers.</p>
        <p className="trust-line"><strong>{libs.length}</strong> libraries <span aria-hidden="true">·</span> <strong>{papers.toLocaleString("en")}</strong> papers read
          <span aria-hidden="true"> ·</span> <strong>{getRecords().length}</strong> questions tracked, each with a dated history
          {updated && <> <span aria-hidden="true">·</span> last updated <strong>{longDate(updated)}</strong></>}</p>
        <div className="tiles">
          {tiles.map((t) => {
            const tr = getTerrain(t.slug);
            return (
              <Link key={t.slug} href={`/library/${t.slug}/`} className="tile">
                <span className="tile-map">{tr && <img src={`/data/terrain/${t.slug}.svg`} alt="" width={400} height={170} loading="lazy" decoding="async" />}</span>
                <span className="tile-body">
                  <strong>{t.name}</strong>
                  <span className="muted">{plural(t.papers, "paper")}</span>
                  <span className="tile-counts">
                    {t.real > 0 && <span><Glyph shape="diamond" /> {plural(t.real, "disagreement")}</span>}
                    <span><Glyph shape="circle" /> {plural(t.open, "open question")}</span>
                    {t.limits > 0 && <span><Glyph shape="triangle" /> {plural(t.limits, "recurring limit")}</span>}
                    {t.methods > 0 && <span><Glyph shape="bridge" /> {plural(t.methods, "method")} that might transfer</span>}
                  </span>
                </span>
              </Link>
            );
          })}
          <div className="tile tile-ask">
            <strong>Your field isn&rsquo;t here yet?</strong>
            <p>Requests decide which field gets mapped next. Tell us the topic and what you&rsquo;re trying to find out.</p>
            <a className="btn btn-dark request-link" href={requestMailto("home page")}>Ask for a field</a>
          </div>
        </div>
      </section>
    </div>
  );
}
