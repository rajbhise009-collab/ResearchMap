"use client";
// Results of a search over every library: grouped by library, most matching results first, each group with its library's own
// note and at most a few cards. "See all in ..." runs the same words in that library alone (SearchResults.tsx).
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import type { GapDoc, LanguagePack, PaperDoc } from "../../lib/types";
import { fieldCards, type FieldCards, type FieldGroup, type FieldResult } from "../../lib/searchFields";
import { STATUS, statusForResult } from "../../lib/status";
import { useRecordMap } from "../../lib/recordMap";
import { saveForBack, peekForBack, justTraversed, clearForBack } from "../../lib/searchState";
import { buildSearchLink } from "../../lib/shareLink";
import { toast } from "../../lib/toast";
import { adviceLike } from "../../lib/safety";
import { echoQuery } from "../../lib/query";
import { Glyph } from "./Glyph";
import LibraryNote from "./LibraryNote";
import { PaperResult } from "./ResultCard";

const GROUPS_SHOWN = 4, GAPS_SHOWN = 4, PAPERS_SHOWN = 3;
const plural = (n: number, one: string) => `${n} ${one}${n === 1 ? "" : "s"}`;

/** What a group can show: only hits whose card is in the library's own published lists. */
function cardsOf(g: FieldGroup, c: FieldCards | undefined): { gaps: GapDoc[]; papers: PaperDoc[] } {
  const of = <T,>(type: string, m?: Map<string, T>) =>
    g.result.hits.filter((h) => h.type === type).map((h) => m?.get(h.ref)).filter((x): x is T => !!x);
  return { gaps: of("opportunity", c?.gaps), papers: of("paper", c?.papers) };
}

export default function FieldResults({ found, query, lang, onScope }: {
  found: FieldResult; query: string; lang: LanguagePack; onScope: (slug: string) => void;
}) {
  const recMap = useRecordMap();
  const shown = found.groups.slice(0, GROUPS_SHOWN), rest = found.groups.slice(GROUPS_SHOWN);
  const [data, setData] = useState<Record<string, FieldCards>>({});
  const [failed, setFailed] = useState(false);
  const key = shown.map((g) => g.lib.slug).join(",");
  useEffect(() => {
    let live = true;
    setFailed(false);
    Promise.all(shown.map(async (g) => [g.lib.slug, await fieldCards(g.lib)] as const))
      .then((rows) => { if (live) setData((d) => ({ ...d, ...Object.fromEntries(rows) })); })
      .catch(() => { if (live) setFailed(true); });
    return () => { live = false; };
  }, [key]); // eslint-disable-line react-hooks/exhaustive-deps
  const ready = shown.every((g) => data[g.lib.slug]);
  const sets = useMemo(() => shown.map((g) => cardsOf(g, data[g.lib.slug])), [found, data]); // eslint-disable-line react-hooks/exhaustive-deps

  // Back to this page: put the scroll where it was once the cards are here
  useEffect(() => {
    if (!ready || !justTraversed()) return;
    const r = peekForBack();
    if (!r) return;
    let n = 0;
    const go = () => { window.scrollTo(0, r.y); if (++n < 6) setTimeout(go, 150); else clearForBack(); };
    requestAnimationFrame(go);
  }, [ready]);

  const copy = async () => {
    let ok = false;
    try { await navigator.clipboard.writeText(buildSearchLink(query, null, null)); ok = true; } catch { /* blocked */ }
    if (ok) toast("Link copied. The search text is in the part after the # and is never sent to a server.");
    else toast("Your browser blocked copying, so no link was made.", "warn");
  };
  const status = (g: GapDoc) => {
    const k = statusForResult(g.consumer.kind_id, g.consumer.verdict, g.consumer.headline);
    return k ? STATUS[k] : { word: "Method that might transfer", shape: "bridge" as const };
  };

  return (
    <div className="res-main fields" onClickCapture={(e) => { if ((e.target as Element).closest("a[href]")) saveForBack(query, null); }}>
      <h2 className="res-h">What {found.groups.length === 1 ? "one library holds" : `${found.groups.length} libraries hold`} on <span className="lit">‘<bdi>{echoQuery(query)}</bdi>’</span></h2>
      <p className="scope-line small muted">Searched all {found.searched} libraries; {found.verdict === "borderline" ? "these are at the edge of what they cover" : "only those that cover these words are shown, most matches first"}.
        {found.failed > 0 && ` ${found.failed} did not load and ${found.failed === 1 ? "is" : "are"} not included.`}</p>
      <p><button type="button" className="cite-btn" data-act="shared" onClick={copy}>Copy link to this search</button></p>
      {failed && <p role="alert">The results did not load. The connection may have dropped; search again to retry.</p>}
      {!ready && !failed && <p className="loading-line" role="status"><span className="swatch" aria-hidden /> Loading the results…</p>}
      {ready && shown.map((g, i) => {
        const { gaps, papers } = sets[i];
        const more = gaps.length > GAPS_SHOWN || papers.length > PAPERS_SHOWN;
        return (
          <section key={g.lib.slug} className="res-group field-group" data-lib={g.lib.slug} aria-label={g.lib.name}>
            <h3 className="field-h"><Link prefetch={false} href={`/library/${g.lib.slug}/`}>{g.lib.name}</Link></h3>
            {adviceLike(query) && g.lib.health_adjacent && <p className="not-advice"><strong>This is research literature, not medical or parenting advice.</strong> It only shows what research papers report.</p>}
            <LibraryNote note={g.lib.not_advice_note} />
            {gaps.length > 0 && (
              <div className="results-list res-list">
                {gaps.slice(0, GAPS_SHOWN).map((x) => {
                  const href = `/gap/${x.slug}/`, s = status(x), c = x.consumer;
                  return (
                    <article key={x.slug} className="result res" data-mark={recMap[href] ?? x.slug}>
                      <div className="res-row">
                        <h4 className="res-title"><Link prefetch={false} href={href} title={c.headline_full}>{c.headline}</Link></h4>
                        <span className="status res-status"><Glyph shape={s.shape} />{s.word}</span>
                      </div>
                      <p className="small muted">{plural(c.paper_count, "paper")}{c.strength ? ` · ${c.strength}` : ""}
                        {recMap[href] && <> · <Link prefetch={false} href={`/q/${recMap[href]}/`}>Question record {recMap[href]}</Link></>}</p>
                    </article>
                  );
                })}
              </div>
            )}
            {papers.length > 0 && (
              <div className="results-list papers">
                {papers.slice(0, PAPERS_SHOWN).map((p) => (
                  <PaperResult key={p.wid} paper={p} fidelityLabel={lang.abstract_only.label} fidelityNote={lang.abstract_only.text} />
                ))}
              </div>
            )}
            <p><button type="button" className="btn btn-quiet" onClick={() => onScope(g.lib.slug)}>
              {more ? "See all matches in" : "Search only"} {g.lib.name}</button></p>
          </section>
        );
      })}
      {ready && rest.length > 0 && (
        <p className="field-rest">Also in {rest.map((g, i) => (
          <span key={g.lib.slug}>{i ? ", " : ""}<button type="button" className="text-btn" onClick={() => onScope(g.lib.slug)}>{g.lib.name}</button></span>))}.</p>
      )}
    </div>
  );
}
