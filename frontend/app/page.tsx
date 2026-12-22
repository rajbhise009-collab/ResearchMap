import Link from "next/link";
import Odometer from "./components/Odometer";
import Terrain from "./components/Terrain";
import HomeMapPills from "./components/HomeMapPills";
import { getTerrain } from "../lib/terrainServer";
import { getLanguage, getSiteFacts, getLibraries } from "../lib/data";
import { plain, longDate, getRecords, getRecord, STATUS } from "../lib/records";
import {
  featuredOpen, specimens, kindCounts, followUpCheck, latestEvents, libraryTiles,
  emptyCheck, highlightedSentence, plural,
} from "../lib/survey";
import Ask from "./components/Ask";
import LibraryCard from "./components/LibraryCard";
// below the fold: loads when it scrolls near, so it never counts against the home page's first JavaScript
import WatchLazy from "./components/WatchLazy";
import { Glyph } from "./components/Glyph";
import { StatusLabel } from "./components/ui-kit";
import { histLine } from "../lib/histLine";
import MiniRail from "./components/MiniRail";
import { pageMeta } from "../lib/meta";
import { site, SITE_URL } from "../lib/site";
import JsonLd from "./components/JsonLd";
import { requestMailto } from "./components/RequestLink";
import CtaButton from "./components/CtaButton";
import { RESEARCH, icon, P } from "./components/navItems";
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
  const lastRun = latestEvents(1)[0]?.date ?? facts.map((f) => f.built).filter(Boolean).sort().slice(-1)[0];
  const fup = followUpCheck();
  const specs = specimens();
  const spec = specs[0] ?? null;
  const zero = emptyCheck();
  const events = latestEvents(4);
  const hl = feat?.source && feat.record.title ? highlightedSentence(plain(feat.record.title), feat.source.abstract) : null;
  const sampleProof = hl ?? (spec ? highlightedSentence(spec.a.claim, spec.a.paper.abstract) : null);
  const living = [...getRecords()].sort((a, b) => b.events - a.events || a.qid.localeCompare(b.qid))[0];
  const livingRec = living ? getRecord(living.qid) : null;
  const spec2 = specs[1] ?? spec;
  const maxPapers = Math.max(1, ...facts.map((f) => f.papers));
  const tracked = getRecords().filter((r) => r.status === "listed").length;
  const capIcon = (href: string) => href === "/briefs/" ? icon(P.brief) : RESEARCH.find((x) => x.href === href)?.icon;

  return (
    <div className="home lp">
      <JsonLd data={{ "@context": "https://schema.org", "@type": "WebSite", name: site.siteName, url: `${SITE_URL}/`,
        description: "Find research questions nobody has answered yet: open questions, apparent disagreements and recurring limits across the papers of one subject, each traced to its source." }} />

      {/* ---- 1. hero: one promise, one action, and the real product under it ---- */}
      <section className="lp-hero" aria-labelledby="home-h1">
        {terrain && (
          <svg className="lp-topo" aria-hidden="true" preserveAspectRatio="xMidYMid slice"
               viewBox={`${terrain.bbox[0]} ${terrain.bbox[1]} ${terrain.bbox[2] - terrain.bbox[0]} ${terrain.bbox[3] - terrain.bbox[1]}`}>
            <use href="#home-contours" />
          </svg>
        )}
        <p className="lp-kicker"><span className="live-dot" aria-hidden="true" />Find research questions nobody has answered yet.</p>
        <h1 id="home-h1" className="lp-h1">Understand the evidence.<br /> <span className="lp-h1-2">Uncover what the research misses.</span></h1>
        <p className="lp-sub">{site.siteName} maps the scientific evidence in a field, shows where findings conflict and what
          remains unknown, and links every claim to the paper it came from.</p>
        <div className="lp-actions">
          <CtaButton href="/overview/" id="hero-cta" track="cta-explore-hero">Explore ResearchMap</CtaButton>
          <a className="lp-link" href="#how-it-works">See how it works</a>
        </div>
        <p className="lp-meta"><span>No account</span><span aria-hidden="true">·</span><span>Searches stay in your browser</span>
          <span aria-hidden="true">·</span><Link prefetch={false} href="/accuracy/">Research preview, not yet validated</Link></p>
      </section>

      {spec && (
        <figure className="lp-window" aria-label="A real question record, inside the application">
          <div className="app-window">
            <div className="win-bar" aria-hidden="true">
              <span className="win-name">{site.siteName}</span>
              <span className="win-crumb">{spec.lib.name} <span>›</span> Record <span className="mono">{spec.qid}</span></span>
            </div>
            <MiniRail />
            <article className="specimen sp-dis">
              <p className="sp-status"><span className="status"><Glyph shape="diamond" /> Disagreement: real</span>
                <span className="muted"> audited by AI against the abstracts during the build</span></p>
              <h2 className="sp-title">{spec.title}</h2>
              <div className="face">
                {[spec.a, spec.b].map((x, i) => (
                  <div className="face-side" key={i}>
                    <p className="face-head"><span>Paper {i ? "B" : "A"}</span><span className="chip">{x.paper.year}</span></p>
                    <p className="small muted">Claim, as extracted</p>
                    <p className="lit lit-md">{x.claim}</p>
                    <p className="small muted">{[x.paper.venue, x.paper.year].filter(Boolean).join(", ")}</p>
                  </div>
                ))}
                <svg className="fault" viewBox="0 0 26 300" preserveAspectRatio="none" aria-hidden="true">
                  <path className="trace" pathLength={1} fill="none" stroke="var(--fault)" strokeWidth={2.2}
                    d="M13 0 L13 50 L6 62 L20 76 L6 90 L20 104 L6 118 L20 132 L6 146 L20 160 L6 174 L20 188 L6 202 L13 214 L13 300" />
                </svg>
              </div>
              <div className="sp-foot">
                <p className="small">{spec.citesBoth != null && <><strong className="mono">{spec.citesBoth.toLocaleString("en")}</strong> papers cite both. </>}
                  The site does not pick a side.</p>
                <Link prefetch={false} className="btn btn-dark" href={`/q/${spec.qid}/`}>Open the record</Link>
              </div>
            </article>
          </div>
          <figcaption className="small muted">A real record from the {spec.lib.name} library, as it appears in the application.</figcaption>
        </figure>
      )}

      {/* ---- 2. the scale, in four real numbers ---- */}
      <dl className="lp-stats" aria-label="What is mapped today">
        <div><dt>Papers read</dt><dd className="mono"><Odometer value={papers} /></dd></div>
        <div><dt>Fields mapped</dt><dd className="mono"><Odometer value={libs.length} /></dd></div>
        <div><dt>Questions tracked</dt><dd className="mono"><Odometer value={tracked} /></dd></div>
        <div><dt>Last weekly redraw</dt><dd className="lp-date">{longDate(lastRun)}</dd></div>
      </dl>

      {/* ---- 3. how it works, and step one to try right here ---- */}
      <section className="lp-sec" id="how-it-works" aria-labelledby="how-h">
        <header className="lp-head"><p className="lp-k">How it works</p>
          <h2 id="how-h" className="lp-h2">From a question to the evidence behind it</h2></header>
        <div className="lp-how">
          <ol className="lp-steps">
            <li><span className="step-n mono" aria-hidden="true">1</span><div><h3>Define a research question</h3>
              <p>Choose a library (one subject, read the same way) and type your question. You see what it holds, or a plain statement that it holds nothing.</p></div></li>
            <li><span className="step-n mono" aria-hidden="true">2</span><div><h3>Explore and organise the evidence</h3>
              <p>See the papers on a map and in a matrix of findings, filter them, and save what matters on this device.</p></div></li>
            <li><span className="step-n mono" aria-hidden="true">3</span><div><h3>Understand what is known and what is not</h3>
              <p>Every record lists the claims, the papers and the sentences they came from, its limits, and a dated history.</p></div></li>
          </ol>
          <div className="lp-try" id="try">
            <p className="lp-try-k">Step 1, right here</p>
            <Ask lang={lang} gaps={[]} papers={[]} hero />
            <LibraryCard facts={facts} />
          </div>
        </div>
      </section>

      {/* ---- 4. the three ideas, each drawn from this build's data ---- */}
      <section className="lp-sec" id="product" aria-labelledby="concepts-h">
        <header className="lp-head"><p className="lp-k">The product</p>
          <h2 id="concepts-h" className="lp-h2">Three things no reading list shows you</h2></header>
        <div className="concept-grid">
          <article className="card concept">
            <p className="concept-k">Evidence boundaries</p>
            <h3 className="card-h">What each library holds, and what it does not</h3>
            <ul className="bounds" aria-label="Papers per library, full text and abstract only">
              {facts.map((f) => (
                <li key={f.slug}>
                  <Link prefetch={false} href={`/library/${f.slug}/`} className="bounds-name">{f.short_name ?? f.name}</Link>
                  <span className="bounds-bar" aria-hidden="true" style={{ width: `${(f.papers / maxPapers) * 100}%` }}>
                    <span className="bb-full" style={{ width: `${f.papers ? (f.full_text / f.papers) * 100 : 0}%` }} />
                  </span>
                  <span className="bounds-n mono">{f.papers}</span>
                  <span className="sr-only">{f.papers} papers: {f.full_text} read in full text, {f.abstract_only} from the abstract only</span>
                </li>
              ))}
            </ul>
            <p className="small muted"><span className="key-swatch full" aria-hidden="true" /> full text
              <span className="key-swatch abs" aria-hidden="true" /> abstract only. Nothing outside a library is searched.</p>
          </article>
          {spec2 && (
            <article className="card concept">
              <p className="concept-k">Disagreements</p>
              <h3 className="card-h">Two papers side by side, with no verdict</h3>
              <div className="mini-face">
                {[spec2.a, spec2.b].map((x, i) => (
                  <p key={i} className="mini-side"><span className="mini-tag mono">{i ? "B" : "A"} · {x.paper.year ?? "n.d."}</span>
                    <span className="lit">{x.claim.length > 150 ? x.claim.slice(0, 147).replace(/\s+\S*$/, "") + "…" : x.claim}</span></p>
                ))}
              </div>
              <p className="small muted"><StatusLabel role="conflict" /> in {spec2.lib.name}. <Link prefetch={false} href={`/q/${spec2.qid}/`}>Compare them</Link></p>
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
              <p className="small muted">Record <span className="mono">{livingRec.qid}</span>. <Link prefetch={false} href={`/q/${livingRec.qid}/`}>Open it</Link></p>
            </article>
          )}
        </div>
      </section>

      {/* ---- 5. the map ---- */}
      {terrain && mapSlug && (
        <section className="lp-sec home-map" aria-labelledby="map-h">
          <header className="lp-head"><p className="lp-k">The map</p>
            <h2 id="map-h" className="lp-h2">See a whole field at once</h2>
            <p className="lp-lead">Each dot is a paper; papers that say similar things sit close together. The marks show what is
              still open, where findings disagree, and where teams keep hitting the same limit.</p></header>
          <div className="home-map-frame">
            <div className="home-map-canvas">
              <div id="home-terrain" className="home-terrain">
                <Terrain data={terrain} featured={feat?.record.qid} animate theme="chart" crop contoursId="home-contours" />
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
                    Picked by code each week; not a ranking.</p>
                  <Link prefetch={false} className="callout-link" href={`/q/${feat.record.qid}/`}>See the evidence</Link>
                </aside>
              )}
            </div>
          </div>
        </section>
      )}

      {/* ---- 6. capabilities: the application's own sections, with the sidebar's icons; planned kept apart ---- */}
      <section className="lp-sec" id="capabilities" aria-labelledby="caps-h">
        <header className="lp-head"><p className="lp-k">Capabilities</p>
          <h2 id="caps-h" className="lp-h2">Everything you can do today</h2>
          <p className="lp-lead">Four kinds of result: <strong className="mono">{counts.open}</strong> open questions,{" "}
            <strong className="mono">{counts.real}</strong> confirmed disagreements, <strong className="mono">{counts.limits}</strong> recurring limits
            and <strong className="mono">{counts.methods}</strong> methods that might transfer.</p></header>
        <ul className="cap-grid">
          {[["/library/", "Search one field's papers", "Typo-forgiving, in your browser; says plainly when nothing matches."],
            ["/explore/", "Explore the evidence", "A coverage map by library, and a sortable matrix of findings by paper."],
            ["/questions/", "Read question records", "Status, why it has that status, the papers behind it and a dated history."],
            ["/papers/", "Check a paper", "What was extracted, what was not, and the closest source sentence for each claim."],
            ["/briefs/", "Check a proposal", "Describe a research idea; see what is still open, disputed or stuck near it."],
            ["/saved/", "Save and export", "Keep questions, papers and searches on this device; export CSV or JSON."]].map(([href, t, d]) => (
            <li key={href}><Link prefetch={false} href={href}>
              <span className="cap-ic side-ic">{capIcon(href) ?? capIcon("/questions/")}</span>
              <strong>{t}</strong><span>{d}</span></Link></li>
          ))}
        </ul>
        <details className="more planned">
          <summary><span className="more-q">Planned, not built</span>
            <span className="more-a">Kept apart so nothing above is mistaken for a promise.</span></summary>
          <div className="more-body">
            <ul className="planned-list">
              <li><strong>A conclusive accuracy test.</strong> The first pre-registered test (freeze the papers at an earlier year, then check
                whether what was flagged was later studied) was <Link prefetch={false} href="/findings/validation-v1/">inconclusive</Link>: too few open questions
                to tell a useful ranking from chance. Until a test settles it, every result is <strong>not yet validated</strong>.</li>
              <li><strong>Study details on every paper.</strong> Population, study design, exposure and outcomes are on the paper pages where the
                study-design reading has run (most papers in four libraries), each with the sentence it came from. The other papers say
                &ldquo;Not extracted&rdquo; rather than guess.</li>
              <li><strong>Review by people outside the project.</strong> No result has been independently reviewed yet.</li>
            </ul>
          </div>
        </details>
      </section>

      {/* ---- 7. methodology and trust ---- */}
      <section className="lp-sec" aria-labelledby="trust-h">
        <header className="lp-head"><p className="lp-k">Methodology</p>
          <h2 id="trust-h" className="lp-h2">Built to be checked</h2>
          <p className="lp-lead">{lang.ui.what_it_does}</p></header>
        <ul className="trust-row" aria-label="Methodology and trust">
          <li><strong>Traceable</strong><span>Each claim links to its paper and the closest sentence in it.</span></li>
          <li><strong>Scoped</strong><span>Only the papers in the library you chose; never the whole literature.</span></li>
          <li><strong>Transparent</strong><span>Models only extract sentences. Ordinary, published code decides.</span></li>
          <li><strong>Limits shown</strong><span>Caveats sit next to results, not in a footnote.</span></li>
          <li><strong>Not yet validated</strong><span>Machine-checked during the build; no independent review yet. <Link prefetch={false} href="/accuracy/">What is measured</Link></span></li>
        </ul>
        <div className="more-list">
          <details className="more">
            <summary><span className="more-q">How do I know it&rsquo;s right?</span>
              <span className="more-a">Every mark leads to the papers and sentences behind it. <strong>Not yet validated</strong>: see what has been measured.</span></summary>
            <div className="more-body">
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
                <dt>How often the check is right</dt>
                <dd><p>{fup
                  ? <>When the follow-up check says a later paper takes up a question, a check of labelled pairs agreed in about {fup.pct} of 100
                    cases{fup.n ? ` (${fup.n} pairs, labelled ${fup.by})` : ""}.</>
                  : "The follow-up check has not been measured."}{" "}
                  <strong>Not yet validated.</strong> <Link prefetch={false} href="/accuracy/">See what has and hasn&rsquo;t been measured</Link>.</p></dd>
              </div>
            </dl>
            </div>
          </details>
          <details className="more">
            <summary><span className="more-q">What changed recently?</span>
              <span className="more-a">The map is redrawn every week; each question keeps a dated history.</span></summary>
            <div className="more-body">
            <ol className="week-log">
              {events.map((e) => (
                <li key={e.qid + e.date + e.line}>
                  <time dateTime={e.date}>{dateShort(e.date)}</time>
                  <p className="status"><Glyph shape={STATUS[e.status].shape} /> {e.label}</p>
                  <p className="lit"><Link prefetch={false} href={`/q/${e.qid}/`} title={e.titleFull}>{e.title}</Link></p>
                  <p className="small muted">{histLine(e.line, 200)}{e.more ? ` ${plural(e.more, "other record")} in this library changed the same way that day.` : ""}</p>
                </li>
              ))}
            </ol>
            <WatchLazy />
            </div>
          </details>
        </div>
      </section>

      {/* ---- 8. the close ---- */}
      <section className="lp-final" aria-labelledby="final-h">
        <h2 id="final-h" className="lp-h2">Start with a question you care about</h2>
        <p className="lp-lead">Results come only from the papers in the library you choose. A starting point for reading, not a verdict.</p>
        <div className="lp-actions">
          <CtaButton href="/overview/" track="cta-explore-final">Explore ResearchMap</CtaButton>
          <a className="lp-link" href={requestMailto("home page")}>Ask for a field</a>
        </div>
      </section>
    </div>
  );
}
