import Link from "next/link";
import Odometer from "./components/Odometer";
import Terrain from "./components/Terrain";
import HomeMapPills from "./components/HomeMapPills";
import { getTerrain } from "../lib/terrainServer";
import { getLanguage, getSiteFacts, getLibraries } from "../lib/data";
import { plain, longDate, getRecords, getRecord, STATUS } from "../lib/records";
import {
  featuredOpen, specimens, limitSpecimen, methodSpecimen, kindCounts, followUpCheck, latestEvents, libraryTiles,
  emptyCheck, highlightedSentence, plural,
} from "../lib/survey";
import Ask from "./components/Ask";
import LibraryCard from "./components/LibraryCard";
// below the fold: loads when it scrolls near, so it never counts against the home page's first JavaScript
import WatchLazy from "./components/WatchLazy";
import { Glyph } from "./components/Glyph";
import { StatusLabel } from "./components/ui-kit";
import { histLine } from "../lib/histLine";
import AppDoor from "./components/AppDoor";
import MiniRail from "./components/MiniRail";
import { pageMeta } from "../lib/meta";
import { site, SITE_URL } from "../lib/site";
import JsonLd from "./components/JsonLd";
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
  const mapSlug = feat?.lib.slug ?? tiles[0]?.slug;
  const terrain = mapSlug ? getTerrain(mapSlug) : null;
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
  const hl = feat?.source && feat.record.title ? highlightedSentence(plain(feat.record.title), feat.source.abstract) : null;
  const cards = readHighlights().filter((h) => h.qid !== feat?.record.qid && h.qid !== spec?.qid).slice(0, 4);
  const sampleProof = hl ?? (spec ? highlightedSentence(spec.a.claim, spec.a.paper.abstract) : null);
  // the record with the longest dated history: the "living record" shown below (picked by count, not by judgement)
  const living = [...getRecords()].sort((a, b) => b.events - a.events || a.qid.localeCompare(b.qid))[0];
  const livingRec = living ? getRecord(living.qid) : null;
  const spec2 = specs[1] ?? spec;
  const maxPapers = Math.max(1, ...facts.map((f) => f.papers));

  return (
    <div className="home">
      <JsonLd data={{ "@context": "https://schema.org", "@type": "WebSite", name: site.siteName, url: `${SITE_URL}/`,
        description: "Find research questions nobody has answered yet: open questions, apparent disagreements and recurring limits across the papers of one subject, each traced to its source." }} />
      {/* ---- 1. hero: the promise, the search, and a real question record as the product preview ---- */}
      <section className="home-hero" aria-labelledby="home-h1">
        <div className="home-hero-copy">
          <p className="eyebrow"><span className="live-dot" aria-hidden="true" /><span><Odometer value={papers} /> papers read in <Odometer value={libs.length} /> fields</span></p>
          <h1 id="home-h1" className="display hero-h1">Understand the evidence. Uncover what the research misses.</h1>
          <p className="lead hero-lead">{site.siteName} helps researchers map scientific evidence, investigate conflicting
            findings and identify what remains unknown, with every claim traceable to its source paper.</p>
          <p className="hero-promise">Find research questions nobody has answered yet.</p>
          <Ask lang={lang} gaps={[]} papers={[]} hero />
          <LibraryCard facts={facts} />
          <p className="cta-row">
            <Link className="btn btn-primary" href="/overview/" data-track="cta-explore-hero">Explore ResearchMap</Link>
            <Link className="btn btn-quiet" href="/method/">Discover the methodology</Link>
          </p>
          <p className="hero-scope small muted">Redrawn weekly, last on {longDate(lastRun)}. Open means no later paper in the library followed it up.</p>
        </div>
        {spec ? (
          <aside className="home-preview" aria-label="A real question record">
            <p className="preview-label small muted">A real question record, where it lives in the application</p>
            <div className="app-window">
            <MiniRail />
            <article className="specimen sp-dis">
              <p className="sp-status"><span className="status"><Glyph shape="diamond" /> Disagreement: real</span>
                <span className="muted"> audited by AI against the abstracts during the build</span></p>
              <h2 className="sp-title">{spec.title}</h2>
              <div className="face">
                {[spec.a, spec.b].map((s, i) => (
                  <div className="face-side" key={i}>
                    <p className="face-head"><span>Paper {i ? "B" : "A"}</span><span className="chip">{s.paper.year}</span></p>
                    <p className="small muted">Claim, as extracted</p>
                    <p className="lit lit-md">{s.claim}</p>
                    <p className="small muted">{[s.paper.venue, s.paper.year].filter(Boolean).join(", ")}</p>
                  </div>
                ))}
                <svg className="fault" viewBox="0 0 26 300" preserveAspectRatio="none" aria-hidden="true">
                  <path className="trace" pathLength={1} fill="none" stroke="var(--fault)" strokeWidth={2.2}
                    d="M13 0 L13 50 L6 62 L20 76 L6 90 L20 104 L6 118 L20 132 L6 146 L20 160 L6 174 L20 188 L6 202 L13 214 L13 300" />
                </svg>
              </div>
              <div className="sp-foot">
                <p className="small">{spec.citesBoth != null && <><strong className="mono">{spec.citesBoth.toLocaleString("en")}</strong> papers cite both. </>}
                  Record <span className="mono">{spec.qid}</span> in {spec.lib.name}.</p>
                <Link className="btn btn-dark" href={`/q/${spec.qid}/`}>Open the record</Link>
              </div>
            </article>
            </div>
          </aside>
        ) : feat ? (
          <aside className="home-preview" aria-label="A real question record">
            <p className="preview-label small muted">A real question record</p>
            <article className="specimen sp-open">
              <p className="sp-status"><span className="status"><Glyph shape="circle" /> Open</span>
                <span className="muted"> no later paper here followed it up</span></p>
              <h2 className="sp-title lit lit-lg">{plain(feat.record.title)}</h2>
              <div className="sp-foot"><p className="small">Record <span className="mono">{feat.record.qid}</span> in {feat.lib.name}.</p>
                <Link className="btn btn-dark" href={`/q/${feat.record.qid}/`}>Open the record</Link></div>
            </article>
          </aside>
        ) : null}
      </section>

      {/* ---- 1a. the way in: the application's sections, drawn as the sidebar draws them ---- */}
      <AppDoor counts={{
        "/library/": `${libs.length}`, "/questions/": `${getRecords().filter((r) => r.status === "listed").length}`,
        "/papers/": papers.toLocaleString("en"),
      }} />

      {/* ---- 1c. the product in three concepts, each drawn from real data in this build (not pictures) ---- */}
      <section className="sec concepts" id="product" aria-labelledby="concepts-h">
        <h2 id="concepts-h" className="sec-h"><span className="mask-in"><span>Three things it shows you</span></span></h2>
        <div className="concept-grid">
          <article className="card concept">
            <p className="concept-k">Evidence boundaries</p>
            <h3 className="card-h">What each library holds, and what it does not</h3>
            <ul className="bounds" aria-label="Papers per library, full text and abstract only">
              {facts.map((f) => (
                <li key={f.slug}>
                  <Link href={`/library/${f.slug}/`} className="bounds-name">{f.short_name ?? f.name}</Link>
                  <span className="bounds-bar" aria-hidden="true" style={{ width: `${(f.papers / maxPapers) * 100}%` }}>
                    <span className="bb-full" style={{ width: `${f.papers ? (f.full_text / f.papers) * 100 : 0}%` }} />
                  </span>
                  <span className="bounds-n mono">{f.papers}</span>
                  <span className="sr-only">{f.papers} papers: {f.full_text} read in full text, {f.abstract_only} from the abstract only</span>
                </li>
              ))}
            </ul>
            <p className="small muted"><span className="key-swatch full" aria-hidden="true" /> read in full text
              <span className="key-swatch abs" aria-hidden="true" /> abstract only. Papers outside a library are never searched, and the page says so.</p>
          </article>
          {spec2 && (
            <article className="card concept">
              <p className="concept-k">Disagreements</p>
              <h3 className="card-h">Two papers, side by side, with no verdict</h3>
              <div className="mini-face">
                {[spec2.a, spec2.b].map((s, i) => (
                  <p key={i} className="mini-side"><span className="mini-tag mono">{i ? "B" : "A"} · {s.paper.year ?? "n.d."}</span>
                    <span className="lit">{s.claim.length > 150 ? s.claim.slice(0, 147).replace(/\s+\S*$/, "") + "…" : s.claim}</span></p>
                ))}
              </div>
              <p className="small muted"><StatusLabel role="conflict" /> in {spec2.lib.name}. You read both; the site does not pick a side.{" "}
                <Link href={`/q/${spec2.qid}/`}>Compare them</Link></p>
            </article>
          )}
          {livingRec && (
            <article className="card concept">
              <p className="concept-k">A living record</p>
              <h3 className="card-h">Every question keeps a dated history</h3>
              <ol className="mini-hist">
                {livingRec.history.filter((e) => e.date).slice(-4).map((e, i) => (
                  <li key={i}><time className="mono" dateTime={e.date ?? undefined}>{dateShort(e.date)}</time> <span>{histLine(e.detail)}</span></li>
                ))}
              </ol>
              <p className="small muted">Record <span className="mono">{livingRec.qid}</span>: {plain(livingRec.title).slice(0, 90)}{plain(livingRec.title).length > 90 ? "…" : ""}{" "}
                <Link href={`/q/${livingRec.qid}/`}>Open it</Link></p>
            </article>
          )}
        </div>
      </section>

      {/* ---- 2. how it works ---- */}
      <section className="sec how-strip" id="how-it-works" aria-labelledby="how-h">
        <h2 id="how-h" className="sec-h sec-h-sm">How it works</h2>
        <ol className="steps">
          <li><span className="step-n mono" aria-hidden="true">1</span><h3>Define a research question</h3>
            <p>Choose a library (one subject, read the same way) and type your question. You see what it holds on it, or a plain statement that it holds nothing.</p></li>
          <li><span className="step-n mono" aria-hidden="true">2</span><h3>Explore and organise the evidence</h3>
            <p>See the papers on a map and in a matrix of findings, filter them, and save what matters on this device.</p></li>
          <li><span className="step-n mono" aria-hidden="true">3</span><h3>Understand what is known and what is not</h3>
            <p>Every record lists the claims, the papers and the sentences they came from, its limits, and a dated history.</p></li>
        </ol>
      </section>

      {/* ---- 1b. the map: one library drawn as a map of its papers; pills redraw it ---- */}
      {terrain && mapSlug && (
        <section className="sec home-map" aria-labelledby="map-h">
          <h2 id="map-h" className="sec-h"><span className="mask-in"><span>See a field as a map</span></span></h2>
          <p className="sec-lead">Each dot is a paper; papers that say similar things sit close together. The marks show
            what is still open, where findings disagree, and where teams keep hitting the same limit. Pick a field to redraw it.</p>
          <div className="home-map-frame">
            <div className="home-map-canvas">
              <div id="home-terrain" className="home-terrain">
                <Terrain data={terrain} featured={feat?.record.qid} animate theme="chart" crop />
              </div>
              <ul className="legend" aria-label="Map key">
                <li><Glyph shape="circle" /> Open question</li>
                <li><Glyph shape="diamond" /> Disagreement</li>
                <li><Glyph shape={STATUS.unchecked.shape} /> {STATUS.unchecked.word}</li>
                <li><Glyph shape="triangle" /> Recurring limit</li>
                <li><Glyph shape="bridge" /> Might transfer</li>
              </ul>
            </div>
            <div className="home-map-aside">
              <HomeMapPills active={mapSlug}
                libs={tiles.map((t) => ({ slug: t.slug, name: t.name, short: t.short, papers: t.papers, open: t.open, real: t.real, limits: t.limits }))} />
              {feat && (
                <aside className="map-callout" aria-label="The featured open question">
                  <p className="callout-kind small"><Glyph shape="circle" /> {feat.sinceYear ? `Open since ${feat.sinceYear}` : "Open question"}, pinned on the map</p>
                  <p className="lit callout-q">{plain(feat.record.title)}</p>
                  <p className="small muted">{feat.later != null ? `${plural(feat.later, "later paper")} came close; none followed it up. ` : ""}
                    Picked by code each week from the open questions; not a ranking.</p>
                  <Link className="callout-link" href={`/q/${feat.record.qid}/`}>See the evidence</Link>
                </aside>
              )}
            </div>
          </div>
        </section>
      )}

      {/* ---- 2b. capabilities: what works today; what is planned is separate and folded ---- */}
      <section className="sec caps" id="capabilities" aria-labelledby="caps-h">
        <h2 id="caps-h" className="sec-h"><span className="mask-in"><span>What you can do today</span></span></h2>
        <ul className="cap-grid">
          <li><Link href="/library/"><strong>Search one field&rsquo;s papers</strong><span>Typo-forgiving, in your browser; says plainly when nothing matches.</span></Link></li>
          <li><Link href="/explore/"><strong>Explore the evidence</strong><span>A coverage map of kinds of result by library, and a sortable matrix of findings by paper.</span></Link></li>
          <li><Link href="/questions/"><strong>Read question records</strong><span>Status, why it has that status, the papers behind it and a dated history.</span></Link></li>
          <li><Link href="/papers/"><strong>Check a paper</strong><span>What was extracted, what was not, and the closest source sentence for each claim.</span></Link></li>
          <li><Link href="/briefs/"><strong>Check a proposal</strong><span>Paste a research idea; see what in the library is still open, disputed or stuck near it.</span></Link></li>
          <li><Link href="/saved/"><strong>Save and export</strong><span>Keep questions, papers and searches on this device; export CSV or JSON.</span></Link></li>
        </ul>
        <details className="more planned">
          <summary><span className="more-q">Planned, not built</span>
            <span className="more-a">Kept apart so nothing above is mistaken for a promise.</span></summary>
          <div className="more-body">
            <ul className="planned-list">
              <li><strong>A conclusive accuracy test.</strong> The first pre-registered test (freeze the papers at an earlier year, then check
                whether what was flagged was later studied) was <Link href="/findings/validation-v1/">inconclusive</Link>: too few open questions
                to tell a useful ranking from chance. Until a test settles it, every result is <strong>not yet validated</strong>.</li>
              <li><strong>Study details on every paper.</strong> Authors, study design, population, exposure and outcomes are not extracted yet; paper pages say &ldquo;Not extracted&rdquo; rather than guess.</li>
              <li><strong>Review by people outside the project.</strong> No result has been independently reviewed yet.</li>
            </ul>
          </div>
        </details>
      </section>

      {/* ---- 3. what you will find, and how to check it: the summary first, the detail one click away ---- */}
      <section className="sec marks-sec" aria-labelledby="marks-h">
        <h2 id="marks-h" className="sec-h"><span className="mask-in"><span>What it finds, and how to check it</span></span></h2>
        <p className="sec-lead">Four kinds of result. Each comes from sentences in real papers, and each says in words what it is.</p>
        <ul className="kind-cards">
          <li><Glyph shape="circle" size={18} /><strong>Open question</strong><em className="tnum mono"><Odometer value={counts.open} /></em>
            <small>A paper said it needed studying. Nothing later in the library followed it up.</small></li>
          <li><Glyph shape="diamond" size={18} /><strong>Disagreement</strong><em className="tnum mono"><Odometer value={counts.real} /></em>
            <small>Two papers&rsquo; findings conflict; an AI audit during the build confirmed it (no person has reviewed it yet).</small></li>
          <li><Glyph shape="triangle" size={18} /><strong>Recurring limit</strong><em className="tnum mono">{counts.limits}</em>
            <small>Several independent teams hit the same wall.</small></li>
          <li><Glyph shape="bridge" size={18} /><strong>Method that might transfer</strong><em className="tnum mono">{counts.methods}</em>
            <small>A method from one area looks related to a problem in another. Not yet verified.</small></li>
        </ul>
        <p className="what-it-does">{lang.ui.what_it_does}</p>
        <ul className="trust-row" aria-label="Methodology and trust">
          <li><strong>Traceable</strong><span>Each claim links to its paper and the closest sentence in it.</span></li>
          <li><strong>Scoped</strong><span>Only the papers in the library you chose; never the whole literature.</span></li>
          <li><strong>Transparent</strong><span>Models only extract sentences. Ordinary, published code decides.</span></li>
          <li><strong>Limits shown</strong><span>Caveats sit next to results, not in a footnote.</span></li>
          <li><strong>Not yet validated</strong><span>Machine-checked during the build; no independent review yet. <Link href="/accuracy/">What is measured</Link></span></li>
        </ul>
        <div className="more-list">
          <details className="more">
            <summary><span className="more-q">How do I know it&rsquo;s right?</span>
              <span className="more-a">Every mark leads to the papers and sentences behind it. <strong>Not yet validated</strong>: see what has been measured.</span></summary>
            <div className="more-body">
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
                  ? <>When the follow-up check says a later paper takes up a question, a check of labelled pairs agreed in about {fup.pct} of 100
                    cases{fup.n ? ` (${fup.n} pairs, labelled ${fup.by})` : ""}.</>
                  : "The follow-up check has not been measured."}{" "}
                  <strong>Not yet validated.</strong> <Link href="/accuracy/">See what has and hasn&rsquo;t been measured</Link>.</p></dd>
              </div>
            </dl>
            </div>
          </details>
          <details className="more">
            <summary><span className="more-q">What changed recently?</span>
              <span className="more-a">The map is redrawn every week; each question keeps a dated history.</span></summary>
            <div className="more-body">
              <p className="sec-lead">Questions are tracked, not made up on the spot. Each keeps a dated history, including the day a newer paper answers it.</p>
            <ol className="week-log">
              {events.map((e) => (
                <li key={e.qid + e.date + e.line}>
                  <time dateTime={e.date}>{dateShort(e.date)}</time>
                  <p className="status"><Glyph shape={STATUS[e.status].shape} /> {e.label}</p>
                  <p className="lit"><Link href={`/q/${e.qid}/`} title={e.titleFull}>{e.title}</Link></p>
                  <p className="small muted">{histLine(e.line, 200)}</p>
                </li>
              ))}
            </ol>
            <WatchLazy />
              {cards.length > 0 && (
                <>
                  <h3 className="more-h3">From the libraries this week</h3>
                  <p className="small muted">Picked by code in rotation from the question records, a new set each weekly update. Not a ranking.</p>
                <ul className="picked">
                  {cards.map((c) => (
                    <li key={c.qid} className="highlight-card">
                      <p className="small muted">{c.label} · {libs.find((l) => l.slug === c.library)?.name}</p>
                      <p className={c.kind === "open question" ? "lit picked-t" : "picked-t"}><Link href={`/q/${c.qid}/`} title={c.title_full}>{plain(c.title)}</Link></p>
                      <p className="small muted">First seen {longDate(c.first_seen)} · record {c.qid}</p>
                    </li>
                  ))}
                </ul>
                </>
              )}
            </div>
          </details>
          <details className="more">
            <summary><span className="more-q">{plural(libs.length, "field")} mapped so far</span>
              <span className="more-a">Each map is drawn from that library&rsquo;s own papers. Yours not here? Ask for it.</span></summary>
            <div className="more-body">
            <p className="trust-line"><strong>{libs.length}</strong> libraries <span aria-hidden="true">·</span> <strong>{papers.toLocaleString("en")}</strong> papers read
              <span aria-hidden="true"> ·</span> <strong>{getRecords().length}</strong> questions tracked, each with a dated history
              {updated && <> <span aria-hidden="true">·</span> last updated <strong>{longDate(updated)}</strong></>}</p>
            <div className="tiles">
              {tiles.map((t) => {
                return (
                  <Link key={t.slug} href={`/library/${t.slug}/`} className="tile">
                    <span className="tile-body">
                      <strong>{t.name}</strong>
                      <span className="muted">{plural(t.papers, "paper")}</span>
                      <span className="tile-counts">
                        {t.real > 0 && <span><Glyph shape="diamond" /> {plural(t.real, "real disagreement")}</span>}
                        <span><Glyph shape="circle" /> {t.open} open</span>
                        {t.limits > 0 && <span><Glyph shape="triangle" /> {t.limits} recurring</span>}
                        {t.methods > 0 && <span><Glyph shape="bridge" /> {t.methods} might transfer</span>}
                      </span>
                    </span>
                  </Link>
                );
              })}
              <div className="tile tile-ask">
                <strong>Your field isn&rsquo;t here yet?</strong>
                <p>Requests decide which field gets mapped next. Tell us the topic and what you&rsquo;re trying to find out.</p>
                <a className="btn request-link" href={requestMailto("home page")}>Ask for a field</a>
              </div>
            </div>
            </div>
          </details>
        </div>
      </section>

      <section className="sec final-cta" aria-labelledby="final-h">
        <h2 id="final-h" className="sec-h"><span className="mask-in"><span>Start with a question you care about</span></span></h2>
        <p className="sec-lead">Results come only from the papers in the library you choose. They are a starting point for reading, not a verdict.</p>
        <p className="cta-row">
          <Link className="btn btn-primary" href="/overview/" data-track="cta-explore-final">Explore ResearchMap</Link>
          <Link className="btn btn-quiet" href="/library/">Browse the libraries</Link>
          <Link className="btn btn-quiet" href="/method/">Read the method</Link>
        </p>
      </section>
    </div>
  );
}
