"use client";
import Capped from "../components/Capped";
import { KINDS, KIND_ORDER, KIND_OF_LANG } from "../../lib/kinds";
import { useMemo, useState, type ReactNode } from "react";
import Link from "next/link";
import type { GapDoc, LanguagePack } from "../../lib/types";
import { GapResult } from "../components/ResultCard";
import { Select } from "../components/Controls";
import { useLabels, labelOf, labelKey } from "../../lib/labels";
import { useHashParam } from "../../lib/urlstate";
import { waitingLine } from "../../lib/pairTitle";

// The list sits in the reading column; the library summary and the filters
// sit in the aside (sticky on wide screens, above the list on phones).
// `after` is anything that belongs under the list in the same column.
export default function GapsClient({ gaps, lang, aside, after, waiting = 0 }: {
  gaps: GapDoc[];
  lang: LanguagePack;
  aside?: ReactNode;
  after?: ReactNode;
  /** flagged pairs nobody has checked: then "none was flagged" would be untrue */
  waiting?: number;
}) {
  const [strength, setStrength] = useState("all");
  // the kind and label filters live in the address (#kind=method&label=machine-checked), like every other shareable state
  const lx = useLabels();
  const [labelParam, setLabelParam] = useHashParam("label");
  const label = lx.names.some((n) => labelKey(n) === labelParam) ? (labelParam as string) : "all";

  const [kindParam, setKindParam] = useHashParam("kind");
  const kind = Object.keys(KIND_OF_LANG).find((i) => KIND_OF_LANG[i] === kindParam) ?? "all";
  const setKind = (v: string) => setKindParam(KIND_OF_LANG[v] ?? null);

  const shown = gaps.filter(
    (g) =>
      (kind === "all" || g.consumer.kind_id === kind) &&
      (strength === "all" || g.consumer.strength === strength) &&
      (label === "all" || labelKey(labelOf(lx, g.slug).name) === label)
  );

  const kinds = KIND_ORDER.map((key) => ({ id: Object.keys(KIND_OF_LANG).find((i) => KIND_OF_LANG[i] === key) ?? key,
    name: KINDS[key].many, long: KINDS[key].blurb }));
  const strengths = Object.keys(lang.strength_meaning)
    .sort((a, b) => lang.strength_order[a] - lang.strength_order[b]);

  // One section per kind, so a long list of disagreements never hides the rest. Inside a section: how sure we are,
  // then limits that name something specific before broadly worded ones, then the engine's own order.
  const groups = useMemo(() => {
    const broad = (g: GapDoc) => (g.consumer.caveats.some((c) => c.label === "Broadly worded") ? 1 : 0);
    const by = (a: GapDoc, b: GapDoc) => lang.strength_order[a.consumer.strength] - lang.strength_order[b.consumer.strength]
      || broad(a) - broad(b) || Number(a.dev.rank) - Number(b.dev.rank);
    return KIND_ORDER.map((key) => ({ key, items: shown.filter((g) => KIND_OF_LANG[g.consumer.kind_id] === key).sort(by) }))
      .filter((s) => s.items.length > 0);
  }, [shown, lang.strength_order]);

  // Asking for disagreements is the one filter that can legitimately come
  // back empty, and the reason is a finding rather than a gap in the data.
  const askedForDisagreements = kind === "disagreement";

  return (
    <div className="page-grid">
      <aside className="page-aside" aria-label="This library and filters">
      {aside}
      <div className="filters">
        <label>
          Kind
          <Select value={kind} onChange={(e) => setKind(e.target.value)}>
            <option value="all">Everything</option>
            {kinds.map((k) => (
              <option key={k.id} value={k.id}>{k.name}</option>
            ))}
          </Select>
        </label>
        <label>
          How sure
          <Select value={strength} onChange={(e) => setStrength(e.target.value)}>
            <option value="all">Any</option>
            {strengths.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </Select>
        </label>
        <label>
          Checked how far
          <Select value={label} onChange={(e) => setLabelParam(e.target.value === "all" ? null : e.target.value)}>
            <option value="all">Any label</option>
            {lx.names.map((n) => <option key={n} value={labelKey(n)}>{n}</option>)}
          </Select>
        </label>
        <span className="count">{shown.length} of {gaps.length}</span>
      </div>
      </aside>
      <div className="page-main">

      {kind !== "all" && (
        <p className="small muted sans" style={{ margin: "0 0 var(--s-4)" }}>
          {kinds.find((k) => k.id === kind)?.long}
        </p>
      )}

      {shown.length === 0 ? (
        gaps.length === 0 ? (
          <div className="empty" style={{ marginTop: "2rem" }}>
            <h2 className="empty-h">No results in this library yet</h2>
            <p>Nothing here has passed our checks so far. Anything flagged but not yet checked is listed below, and is not counted as a result.</p>
          </div>
        ) : askedForDisagreements && waiting > 0 ? (
          <div className="empty" style={{ marginTop: "2rem" }}>
            <h2 className="empty-h">No checked disagreements in this library yet</h2>
            <p>{waitingLine(waiting).replace(/^./, (c) => c.toUpperCase())}. They are listed below.</p>
          </div>
        ) : askedForDisagreements ? (
          <div className="empty" style={{ marginTop: "2rem" }}>
            <h2 className="empty-h">{lang.no_disagreements.headline}</h2>
            <p>{lang.no_disagreements.body}</p>
            <p className="small">
              <Link prefetch={false} href="/library/">{lang.no_disagreements.link_label}</Link>
            </p>
          </div>
        ) : (
          <div className="empty" style={{ marginTop: "2rem" }}>
            <h2 className="empty-h">Nothing matches those filters</h2>
            <p>Widen them and everything comes back.</p>
            <p className="small">
              <button type="button" className="text-btn"
                      onClick={() => { setKind("all"); setStrength("all"); setLabelParam(null); }}>
                Show everything
              </button>
            </p>
          </div>
        )
      ) : (
        groups.map(({ key, items }) => (
          <section key={key} className="block" id={`kind-${key}`}>
            <h2>{KINDS[key].many} ({items.length})</h2>
            {kind === "all" && <p className="block-lede">{KINDS[key].blurb}</p>}
            <Capped cap={10} total={items.length} resetKey={items.length + ":" + (items[0]?.slug ?? "")}
                    noun={[KINDS[key].one.toLowerCase(), KINDS[key].many.toLowerCase()]}>
              <div className="results-list cap-list stagger">
                {items.map((g) => (
                  <GapResult key={g.slug} gap={g} readMore={lang.ui.read_more} />
                ))}
              </div>
            </Capped>
          </section>
        ))
      )}
      {after}
      </div>
    </div>
  );
}
