import "./components/launch-pages.css";
import Link from "next/link";
import Odometer from "./components/Odometer";
import Terrain from "./components/Terrain";
import HomeMapPills from "./components/HomeMapPills";
import { getTerrain } from "../lib/terrainServer";
import { resultsOnly } from "../lib/terrain";
import { getLanguage, getSiteFacts, readFromLibrary, siteTotals } from "../lib/data";
import type { LibraryManifest } from "../lib/types";
import { plain, longDate, getLabelsSummary, getRecord, STATUS } from "../lib/records";
import {
  featuredOpen, specimens, kindCounts, followUpCheck, latestEvents, libraryTiles,
  emptyCheck, plural, drawnTraces, limitSpecimen, methodSpecimen,
} from "../lib/survey";
import LibraryCard from "./components/LibraryCard";
import Ask from "./components/Ask";
// below the fold: loads when it scrolls near, so it never counts against the home page's first JavaScript
import WatchLazy from "./components/WatchLazy";
import { Glyph, type GlyphShape } from "./components/Glyph";
import { cleanTitle } from "../lib/text";
import { histLine } from "../lib/histLine";
import { pageMeta } from "../lib/meta";
import { site, SITE_URL } from "../lib/site";
import JsonLd from "./components/JsonLd";
import { requestMailto } from "./components/RequestLink";
import CtaButton from "./components/CtaButton";
import fs from "fs";
import path from "path";

export const metadata = pageMeta({
  title: `${site.siteName} — ${getLanguage().ui.tagline}`,
  fullTitle: true,
  description: `${site.siteName} reads one subject's research papers and lists questions they leave open, recurring limits and apparent disagreements, each linked to the papers behind it. A starting point, not a verdict.`,
  path: "/",
});

interface PaperFile { study_design?: { fields?: { design?: { value?: string | null; status?: string } } } | null }
/** Dates of what really happened, and the disagreements shown first (backend/app/grow/home.py). Absent before the first export. */
function readHome(): { flagship?: string[]; papers_added_on?: string | null } {
  const f = path.join(process.cwd(), "public", "data", "home.json");
  return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, "utf8")) : {};
}
/** What kind of study the paper is, where the study-design reading found it stated. */
function kindOfStudy(lib: LibraryManifest, wid: string): string | null {
  try {
    const d = readFromLibrary<PaperFile>(lib, `paper/${wid}.json`).study_design?.fields?.design;
    return d?.status === "reported" && d.value ? d.value : null;
  } catch { return null; }
}

const dateShort = (iso: string | null) => (iso ? longDate(iso).replace(/^(\d+) (\w{3})\w* (\d{4})$/, "$1 $2 $3") : "");

/** One kind of gap: what it is, how many there are, and a real one with the paper it came from. */
function Kind({ shape, name, n, what, href, eg }: { shape: GlyphShape; name: string; n: number; what: string; href: string;
  eg: { href: string; text: string; from: string; lit?: boolean } | null }) {
  return (
    <li className="gk-row">
      <div className="gk-what">
        <h3><Glyph shape={shape} /> {name}</h3>
        <p>{what}</p>
      </div>
      {eg && (
        <div className="gk-eg">
          <p className={eg.lit ? "gk-q lit" : "gk-q"}><Link prefetch={false} href={eg.href}>{eg.text}</Link></p>
          <p className="small muted">{eg.from}</p>
        </div>
      )}
      <Link prefetch={false} className="gk-n" href={href}><strong className="mono">{n}</strong> <span>See {n === 1 ? "it" : "all"}<span className="sr-only">: {name}</span></span></Link>
    </li>
  );
}

export default function Landing() {
  const lang = getLanguage();
  const facts = getSiteFacts().libraries;
  const home = readHome();
  const tiles = libraryTiles();
  const counts = kindCounts();
  const feat = featuredOpen();
  const mapSlug = feat?.lib.slug ?? tiles[0]?.slug;
  const terrain = mapSlug ? getTerrain(mapSlug) : null;
  const total = siteTotals();
  const addedOn = home.papers_added_on ?? facts.map((f) => f.growth?.last_added ?? null).filter(Boolean).sort().slice(-1)[0] ?? null;
  const fup = followUpCheck();
  const zero = emptyCheck();
  const maxPapers = Math.max(1, ...facts.map((f) => f.papers));
  // the disagreement at the top: the first of config/flagship.json that is still listed as one, else the first listed
  const specs = specimens();
  const spec = (home.flagship ?? []).map((q) => specs.find((s) => s.qid === q)).find(Boolean) ?? specs[0] ?? null;
  const specRec = spec ? getRecord(spec.qid) : null;
  const disputed = specRec?.title_full && /…/.test(specRec.title) ? plain(specRec.title_full) : spec?.title;
  const otherDis = specs.find((s) => s.lib.slug !== spec?.lib.slug) ?? specs.find((s) => s !== spec) ?? null;
  const byPerson = Object.values(getLabelsSummary().counts).some((c) => c["Researcher-reviewed"] > 0);
  const events = latestEvents(4);
  const traces = drawnTraces();
  const example = traces.find((t) => t.qid !== feat?.record.qid) ?? traces[0] ?? null;      // not the one pinned on the map
  const limit = limitSpecimen(), method = methodSpecimen();

  return (
    <div className="home lp">
      <JsonLd data={{ "@context": "https://schema.org", "@type": "WebSite", name: site.siteName, alternateName: ["Research Map", "research-map.com"], url: `${SITE_URL}/`,
        description: "Find research questions nobody has answered yet: open questions, apparent disagreements and recurring limits across the papers of one subject, each traced to its source.", publisher: { "@id": `${SITE_URL}/#organization` } }} />
      <JsonLd data={{ "@context": "https://schema.org", "@type": "Organization", "@id": `${SITE_URL}/#organization`, name: site.siteName, url: `${SITE_URL}/`, logo: `${SITE_URL}/icon-512.png`,
        email: site.contactEmail, sameAs: [...(site.repoIsPublic ? [site.repoUrl] : []), ...(site.profiles ?? [])] }} />

      {/* ---- 1. hero: the lead message, one action, and one real disagreement under it ---- */}
      <section className="lp-hero" aria-labelledby="home-h1">
        {terrain && (
          <svg className="lp-topo" aria-hidden="true" preserveAspectRatio="xMidYMid slice"
               viewBox={`${terrain.bbox[0]} ${terrain.bbox[1]} ${terrain.bbox[2] - terrain.bbox[0]} ${terrain.bbox[3] - terrain.bbox[1]}`}>
            <use href="#home-contours" />
          </svg>
        )}
        <h1 id="home-h1" className="lp-h1 fs-h1">See where the research disagrees, and why.</h1>
        <p className="fs-claim"><strong>Find research questions nobody has answered yet.</strong> <span>Within the papers in each library.</span></p>
        <p className="lp-sub">{site.siteName} has read <strong>{total.papers.toLocaleString("en")} papers</strong> in {total.libraries} fields, most from their
          abstracts. It puts papers that conflict side by side, lists the questions papers leave open, and links each result to the papers behind it.</p>
        <div className="lp-actions">
          <CtaButton href="/overview/" id="hero-cta" track="cta-explore-hero">Explore ResearchMap</CtaButton>
          <a className="lp-link" href="#how-it-works">See how it works</a>
        </div>
        <p className="lp-meta"><span>No account</span><span aria-hidden="true">·</span><span>Searches stay in your browser</span>
          <span aria-hidden="true">·</span><Link prefetch={false} href="/accuracy/">Research preview, not yet validated</Link></p>
      </section>

      {spec && (
        <section className="fs" aria-labelledby="fs-h">
          <p className="fs-status"><span className="status"><Glyph shape={STATUS.real.shape} /> {STATUS.real.word}</span>
            <span className="muted">{spec.lib.name}</span></p>
          <h2 id="fs-h" className="fs-q">{disputed}</h2>
          <div className="face fs-pair">
            {[spec.a, spec.b].map((x, i) => {
              const kind = kindOfStudy(spec.lib, x.paper.wid);
              return (
                <article className="face-side" key={x.paper.wid} aria-label={`Paper ${i ? "B" : "A"}`}>
                  <h3 className="fs-paper"><Link prefetch={false} href={`/paper/${x.paper.wid}/`} data-from-paper="">{cleanTitle(x.paper.title)}</Link></h3>
                  <p className="small muted fs-src">{[x.paper.year, x.paper.venue].filter(Boolean).join(" · ")}</p>
                  <p className="small muted fs-k">What it claims</p>
                  <p className="lit lit-md" data-from-paper="">{x.claim}</p>
                  <dl className="fs-facts">
                    {kind && <div><dt>Kind of study</dt><dd data-from-paper="">{kind}</dd></div>}
                    <div><dt>Read from</dt><dd>{x.paper.fullText ? "the full text" : "the abstract"}</dd></div>
                  </dl>
                </article>
              );
            })}
            <svg className="fault" viewBox="0 0 26 300" preserveAspectRatio="none" aria-hidden="true">
              <path className="trace" pathLength={1} fill="none" stroke="var(--fault)" strokeWidth={2.2}
                d="M13 0 L13 50 L6 62 L20 76 L6 90 L20 104 L6 118 L20 132 L6 146 L20 160 L6 174 L20 188 L6 202 L13 214 L13 300" />
            </svg>
          </div>
          <div className="fs-foot">
            <p className="small muted">{(specRec as { title_by?: string } | null)?.title_by === "ai" ? "Title written by AI. " : ""}Claims as an AI extracted them. {spec.citesBoth ? `${plural(spec.citesBoth, "later paper")} cite${spec.citesBoth === 1 ? "s" : ""} both. ` : ""}The site does not pick a side.</p>
            <Link prefetch={false} className="btn btn-dark" href={`/q/${spec.qid}/`}>Open the full record</Link>
          </div>
        </section>
      )}

      {/* ---- 2. the scale, in four real numbers: always one row ---- */}
      <div className="fs-strip">
        <dl aria-label="What is mapped today">
          <div><dd className="mono"><Odometer value={total.papers} /></dd><dt>Papers read</dt></div>
          <div><dd className="mono"><Odometer value={counts.real} /></dd><dt>Likely disagree&shy;ments</dt></div>
          <div><dd className="mono"><Odometer value={counts.open} /></dd><dt>Open questions</dt></div>
          {addedOn && <div><dd className="mono"><time dateTime={addedOn}>{dateShort(addedOn).replace(/ \d{4}$/, "")}<span className="fs-year"> {addedOn.slice(0, 4)}</span></time></dd><dt>Papers last added</dt></div>}
        </dl>
        <p className="small muted">{total.fullText.toLocaleString("en")} papers were read in full text, the rest from their abstracts.{byPerson ? "" : " Every check of a result so far was made by AI."}</p>
      </div>

      {/* ---- 3. how it works, and a search to try right here ---- */}
      <section className="lp-sec" id="how-it-works" aria-labelledby="how-h">
        <header className="lp-head"><p className="lp-k">How it works</p>
          <h2 id="how-h" className="lp-h2">How a result is found</h2>
          <p className="lp-lead">Nothing here is brainstormed. Each result starts in a published paper, and you can follow it back there.</p></header>
        <div className="lp-how">
          <ol className="lp-steps">
            <li><span className="step-n mono" aria-hidden="true">1</span><div><h3>Read the papers</h3>
              <p>For each paper in a field, a language model notes what it claims, what held it back, and what it says still needs studying.</p></div></li>
            <li><span className="step-n mono" aria-hidden="true">2</span><div><h3>Compare them with each other</h3>
              <p>Did a later paper take the question up? Do two papers conflict? A language model answers for one close pair at a time; written rules decide what is shown.</p></div></li>
            <li><span className="step-n mono" aria-hidden="true">3</span><div><h3>Show what is still open</h3>
              <p>Each gap is listed with the papers it came from, how it was checked, its limits, and a dated history.</p></div></li>
          </ol>
          <div className="lp-try" id="try">
            <p className="lp-try-k">Try it: search every library for what is still open</p>
            <Ask lang={lang} gaps={[]} papers={[]} hero />
            <LibraryCard facts={facts} />
          </div>
        </div>
      </section>

      {/* ---- 4. the kinds of gap, each with a real one and the paper behind it ---- */}
      <section className="lp-sec" id="product" aria-labelledby="concepts-h">
        <header className="lp-head"><p className="lp-k">The product</p>
          <h2 id="concepts-h" className="lp-h2">Four kinds of gap, all drawn from the papers</h2></header>
        <ul className="gapkinds">
          <Kind shape="circle" name="Open questions" n={counts.open} href="/questions/?status=open"
                what="A paper said it needed studying, and no later paper in the library was found to take it up."
                eg={example && { href: `/q/${example.qid}/`, text: example.question, lit: true, from: `Raised in ${cleanTitle(example.source.title)} (${example.year})` }} />
          <Kind shape="diamond" name="Disagreements" n={counts.real} href="/questions/?status=real"
                what="Two papers report findings that conflict. Both are shown; the site does not pick a side."
                eg={otherDis && { href: `/q/${otherDis.qid}/`, text: otherDis.title, from: `Between ${[otherDis.a, otherDis.b].map((x) => [x.paper.venue, x.paper.year].filter(Boolean).join(", ")).join(" and ")}` }} />
          <Kind shape="triangle" name="Recurring limits" n={counts.limits} href="/questions/?status=limit"
                what="Several separate teams report the same thing getting in their way."
                eg={limit && { href: `/q/${limit.record.qid}/`, text: plain(limit.record.title), from: `From ${plural(limit.record.paper_ids.length, "paper")} in ${limit.lib.name}` }} />
          {method && (
            <Kind shape="bridge" name="Methods that might transfer" n={counts.methods} href={`/gaps/?lib=${method.lib.slug}#kind=method`}
                  what="A method in one paper looks related to a problem reported in another. Not yet checked by a person."
                  eg={{ href: `/gap/${method.slug}/`, text: method.headline, from: `In ${method.lib.name}` }} />
          )}
        </ul>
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
                <Terrain data={resultsOnly(terrain)} featured={feat?.record.qid} animate theme="chart" crop contoursId="home-contours" />
              </div>
              <ul className="legend" aria-label="Map key">
                <li><Glyph shape="circle" /> Open question</li>
                <li><Glyph shape="diamond" /> Disagreement</li>
                <li><Glyph shape="triangle" /> Recurring limit</li>
                <li><Glyph shape="bridge" /> Might transfer</li>
              </ul>
              <p className="map-note small muted">Flagged pairs that are less sure, set aside or not yet checked are on each library&rsquo;s own map.</p>
            </div>
            <div className="home-map-aside">
              <HomeMapPills active={mapSlug}
                libs={tiles.map((t) => ({ slug: t.slug, name: t.name, short: t.short, papers: t.papers, open: t.open, real: t.real, limits: t.limits }))} />
              {feat && (
                <aside className="map-callout" aria-label="The featured open question">
                  <p className="callout-kind small"><Glyph shape="circle" /> {feat.sinceYear ? `Open since ${feat.sinceYear}` : "Open question"}, pinned on the map</p>
                  <p className="lit callout-q">{plain(feat.record.title)}</p>
                  <p className="small muted">{feat.later != null ? `${plural(feat.later, "later paper")} on close topics; none found to follow it up. ` : ""}
                    Picked by code; not a ranking.</p>
                  <Link prefetch={false} className="callout-link" href={`/q/${feat.record.qid}/`}>See the evidence</Link>
                </aside>
              )}
            </div>
          </div>
        </section>
      )}

      {/* ---- 6. methodology and trust ---- */}
      <section className="lp-sec" aria-labelledby="trust-h">
        <header className="lp-head"><p className="lp-k">Methodology</p>
          <h2 id="trust-h" className="lp-h2">Built to be checked</h2>
          <p className="lp-lead">Follow any result back to the papers it came from, with its limits beside it.</p></header>
        <ul className="trust-row" aria-label="Methodology and trust">
          <li><strong>Traceable</strong><span>Each claim links to its paper and the closest sentence in it.</span></li>
          <li><strong>Scoped</strong><span>Only the papers in the library you chose; never the whole literature.</span></li>
          <li><strong>Transparent</strong><span>Models take notes and answer narrow questions. Written rules decide what is shown.</span></li>
          <li><strong>Limits shown</strong><span>Caveats sit next to results, not in a footnote.</span></li>
          <li><strong>Not yet validated</strong><span>Machine-checked during the build; no independent review yet. <Link prefetch={false} href="/accuracy/">What is measured</Link></span></li>
        </ul>
        <div className="more-list">
          <details className="more">
            <summary><span className="more-q">How do I know it&rsquo;s right?</span>
              <span className="more-a">Every mark leads to the papers and sentences behind it. <strong>Not yet validated</strong>: see what has been measured.</span></summary>
            <div className="more-body">
            <p>{lang.ui.what_it_does}</p>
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
              {zero && (
                <div className="ledger-row">
                  <dt>When it finds nothing</dt>
                  <dd><p>In the {zero.library} library the check found 0 disagreements in {zero.classified.toLocaleString("en")} closely
                    matched claim pairs, so the map shows none.</p></dd>
                </div>
              )}
            </dl>
            </div>
          </details>
          <details className="more">
            <summary><span className="more-q">What changed recently?</span>
              <span className="more-a">Each question keeps a dated history{addedOn ? <>. Papers last joined a library on {longDate(addedOn)}</> : null}.</span></summary>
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
        </div>
      </section>

      {/* ---- 7. where to go next: each part of the site once, and a way to ask for what is missing ---- */}
      <section className="lp-sec" id="capabilities" aria-labelledby="final-h">
        <header className="lp-head"><p className="lp-k">Capabilities</p>
          <h2 id="final-h" className="lp-h2">Start with a question you care about</h2></header>
        <ul className="fs-do">
          {[["/library/", "Open one field", "Its map, its papers and everything found in it, with the limits stated."],
            ["/explore/", "Explore the evidence", "A coverage map by library, and a sortable matrix of findings by paper."],
            ["/questions/", "Read question records", "Status, why it has that status, the papers behind it and a dated history."],
            ["/papers/", "Check a paper", "What was extracted, what was not, and the closest source sentence for each claim."],
            ["/check/", "Check us in ten minutes", "How to test any record against its papers, and how to report what you find."],
            ["/briefs/", "Check a research idea", "Describe it in your own words; see matching questions, disagreements, limits and papers. It runs in your browser."],
            ["/saved/", "Save and export", "Keep questions, papers and searches on this device; export CSV or JSON."]].map(([href, t, d]) => (
            <li key={href}><Link prefetch={false} href={href}>{t}</Link><span>{d}</span></li>
          ))}
          <li><a href={requestMailto("home page")}>Ask for a field</a><span>Your subject is not here? This opens an email with a short form to fill in.</span></li>
        </ul>
      </section>
    </div>
  );
}
