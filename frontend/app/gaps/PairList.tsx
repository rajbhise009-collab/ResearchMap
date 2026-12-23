"use client";
import type { ReactNode } from "react";
import Link from "next/link";
import Capped from "../components/Capped";
import { useLibraryData } from "../components/useLibraryData";
import { namePairs, unnamedPair, type PairPaper } from "../../lib/pairTitle";
import type { GapDoc } from "../../lib/types";

export interface PairItem { slug: string; verdict?: string; consumer: GapDoc["consumer"] }

/** The names of one library's flagged pairs, by result slug. Give it every item of the library: "flag 2 of 5" counts them
 *  all, as on the pair's own page. */
export function usePairNames(all: PairItem[]): Map<string, string> {
  const res = useLibraryData<{ items: Array<PairPaper & { wid: string }> }>("papers.json");
  const papers = new Map((res.state === "ready" ? res.data.items : []).map((p) => [p.wid.toUpperCase(), p]));
  return namePairs(all.filter((o) => unnamedPair(o.verdict, o.consumer.headline))
    .map((o) => ({ slug: o.slug, verdict: o.verdict, title: o.consumer.headline })), (w) => papers.get(w));
}

/** Flagged pairs that are not results: not checked yet, or set aside. A pair without a title of its own is named by its two
 *  papers (as on Questions and on its own page). */
export default function PairList({ title, lede, items, all, suffix, children }: {
  title: string; lede: string; items: PairItem[]; all: PairItem[]; suffix: string;
  children: (o: PairItem) => ReactNode;
}) {
  const names = usePairNames(all);
  return (
    <section className="block set-aside">
      <h2>{title} ({items.length.toLocaleString("en")})</h2>
      <p className="block-lede">{lede}</p>
      <Capped total={items.length} resetKey={suffix} noun={["item", "items"]} cap={10}>
        <div className="cap-list">
          {items.map((o) => (
            <div className="evidence-item" key={o.slug}>
              <div className="src">
                <strong title={names.has(o.slug) ? undefined : o.consumer.headline_full}>{names.get(o.slug) ?? o.consumer.headline}</strong>
                <Link prefetch={false} href={`/gap/${o.slug}/${suffix}`}>see the flagged pair</Link>
              </div>
              {children(o)}
            </div>
          ))}
        </div>
      </Capped>
    </section>
  );
}
