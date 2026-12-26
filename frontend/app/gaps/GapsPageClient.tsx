"use client";
import Link from "next/link";
import { useLibraryData } from "../components/useLibraryData";
import type { GapDoc, LanguagePack, SiteFactsLibrary } from "../../lib/types";
import LibrarySummary from "../components/LibrarySummary";
import GapsClient from "./GapsClient";
import NextStepClues from "./NextStepClues";
import Capped from "../components/Capped";
import { DevKV } from "../components/DevMode";
import { LoadingCards, LoadError } from "../components/States";
import PairList, { usePairNames } from "./PairList";
import { Glyph } from "../components/Glyph";
import { STATUS } from "../../lib/status";

interface OpportunitiesFile {
  total: number;
  clues?: { partly: number; too_few: number };
  audit?: {
    raw_flagged: number; genuine: number; artifact: number;
    duplicate: number; unaudited: number; confirmed: number;
  };
  items: Array<{
    slug: string;
    rank?: number;
    gap_type?: string;
    verdict?: string;
    less_sure?: boolean;
    claims?: string[];
    consumer: GapDoc["consumer"];
  }>;
}

/** One pair the audit did not count: its two papers, what each found when we have it, and why it is here. */
function PairItem({ o, name, suffix, why }: { o: OpportunitiesFile["items"][number]; name?: string; suffix: string; why: string }) {
  return (
    <div className="evidence-item">
      {/* the heading above says the status, so the name leaves it out */}
      <div className="src"><strong title={name ? undefined : o.consumer.headline_full}>{name?.replace(/^[^:“]+: /, "") ?? o.consumer.headline}</strong></div>
      {o.claims?.map((c, i) => <p key={i} style={{ margin: "var(--s-2) 0 0" }}><strong>{i ? "The other" : "One paper"}:</strong> {c}</p>)}
      <p style={{ margin: "var(--s-2) 0 0" }}>
        <strong>{why}:</strong> {o.consumer.verdict_reason || "See detail page."}
      </p>
      <div className="src"><Link prefetch={false} href={`/gap/${o.slug}/${suffix}`}>see the flagged pair</Link></div>
    </div>
  );
}

export default function GapsPageClient({ lang, facts }: {
  lang: LanguagePack; facts: SiteFactsLibrary[];
}) {
  const res = useLibraryData<OpportunitiesFile>("opportunities.json");
  const items = res.state === "ready" ? res.data.items : [];
  const names = usePairNames(items);
  // Split by verdict. If the library has no audit (e.g. LLM-cal),
  // everything is treated as ready-to-show (verdict undefined ⇒ genuine).
  const genuine = items.filter(
    (o) => !o.verdict || o.verdict === "genuine"
  );
  // Flagged pairs the audit did not find to be a clear disagreement, in two groups (second read of 2026-12-23).
  const lessSure = items.filter((o) => o.verdict === "artifact" && o.less_sure);
  const notConflict = items.filter((o) => o.verdict === "artifact" && !o.less_sure);
  const setAside = items.filter((o) => o.verdict === "duplicate" || o.verdict === "set_aside");
  // Flagged by the classifier but not hand-checked yet: shown, never
  // counted in the headline, never mixed in with checked disagreements.
  const unchecked = items.filter((o) => o.verdict === "unaudited");
  const genuineGaps: GapDoc[] = genuine.map((o) => ({
    slug: o.slug, consumer: o.consumer,
    dev: { rank: o.rank ?? 0, gap_type: o.gap_type ?? "" },
  }));

  const libName = res.state === "ready" ? res.library.name : "this library";
  const librarySlug = res.state === "ready" ? res.library.slug : null;
  const suffix = librarySlug ? `?lib=${encodeURIComponent(librarySlug)}` : "";

  const fact = librarySlug ? facts.find((f) => f.slug === librarySlug) : undefined;

  return (
    <>
      <div className="hero page-head">
        <h1>
          {lang.ui.all_opportunities}
        </h1>
        <p className="lede">
          {res.state === "ready" && (
            <>Everything the tool found in the <em>{libName}</em> library, grouped by kind, with the ones we are surest of first in each group. Each one says how sure we are and what would undermine it.{" "}
              The same items, across every library and with their dated history, are in <Link prefetch={false} href="/questions/">Questions</Link>.</>
          )}
        </p>
        {res.state === "ready" && res.data.audit && (
          <DevKV title="Raw counts (classifier flags vs AI check)"
                 data={res.data.audit} />
        )}
      </div>

      {res.state === "loading" && <LoadingCards label="Loading the gap list…" />}
      {res.state === "error" && <LoadError what="the gap list" />}
      {res.state === "ready" && (
        <>
          <GapsClient gaps={genuineGaps} lang={lang} waiting={unchecked.length}
            aside={fact && <LibrarySummary fact={fact} />}
            after={<>
          {res.data.clues && <NextStepClues key={librarySlug} counts={res.data.clues} suffix={suffix} />}

          {unchecked.length > 0 && (
            <PairList title="Flagged by the system, not yet checked" items={unchecked} all={items} suffix={suffix}
              lede="The classifier flagged these as possible disagreements, but nothing has checked them against the source papers yet. They are not counted in the headline.">
              {() => (
                <p className="verdict-chip small sans status" data-verdict="unaudited" style={{ margin: "var(--s-2) 0 0" }}>
                  <Glyph shape="circle-dash" /> Flagged by the system, not yet checked
                </p>
              )}
            </PairList>
          )}

          {lessSure.length + notConflict.length > 0 && (
            <section className="block set-aside" id="less-sure">
              <h2>Flagged pairs that are not counted ({lessSure.length + notConflict.length})</h2>
              <p className="block-lede">
                Code flagged these pairs of papers as disagreeing. An AI read them and did not find a
                clear disagreement, and no person has checked them. They are not counted as results.
              </p>
              {lessSure.length > 0 && <>
                <h3>{STATUS["less-sure"].word} ({lessSure.length})</h3>
                <p>Less sure means the findings differ, but so does something else: who was studied, what was measured, or how.</p>
                <Capped total={lessSure.length} resetKey={librarySlug ?? ""} noun={["pair", "pairs"]}>
                  <div className="cap-list">
                    {lessSure.map((o) => <PairItem key={o.slug} o={o} name={names.get(o.slug)} suffix={suffix} why="Why less sure" />)}
                  </div>
                </Capped>
              </>}
              {notConflict.length > 0 && (
                <details>
                  <summary>{STATUS["set-aside"].word} ({notConflict.length})</summary>
                  <p>Set aside means both findings can hold at the same time.</p>
                  <Capped total={notConflict.length} resetKey={librarySlug ?? ""} noun={["pair", "pairs"]}>
                    <div className="cap-list">
                      {notConflict.map((o) => <PairItem key={o.slug} o={o} name={names.get(o.slug)} suffix={suffix} why="Why set aside" />)}
                    </div>
                  </Capped>
                </details>
              )}
            </section>
          )}

          {setAside.length > 0 && (
            <PairList title="Also set aside" items={setAside} all={items} suffix={suffix}
              lede="Set aside here means a pair that repeats another pair, or a method lead that an AI check turned down. They are not counted as results, and they stay visible so nothing is silently dropped.">
              {(o) => (
                <p style={{ margin: "var(--s-2) 0 0" }}>
                  <strong>Why set aside:</strong>{" "}
                  {o.consumer.verdict_reason || "See detail page."}
                </p>
              )}
            </PairList>
          )}
            </>} />
        </>
      )}
    </>
  );
}
