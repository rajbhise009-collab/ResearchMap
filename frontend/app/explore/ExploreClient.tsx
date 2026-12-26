"use client";
// The coverage map: libraries down the side; across the top either the kinds of result or the limitation categories
// papers report. Each cell is a button with its count; an empty cell says "None in this corpus". Choosing a cell fills the
// inspector (a right panel; a bottom sheet on a phone). The view and the library filter live in the address (#view, #lib).
import Link from "next/link";
import { useMemo, useState } from "react";
import type { Coverage, CovLibrary } from "../../lib/coverageTypes";
import { catLabel } from "../../lib/coverageTypes";
import { useHashParam } from "../../lib/urlstate";
import { Select } from "../components/Controls";
import { StatusLabel, type Role } from "../components/ui-kit";
import { Workspace } from "../components/ui-interactive";
import Glide from "../components/Glide";

type Sel = { lib: string; col: string } | null;
const KIND_COLS: Array<{ id: keyof CovLibrary["kinds"]; role: Role; label: string; qkind?: string; qstatus?: string;
  means: string }> = [
  { id: "open", role: "open", label: "Open questions", qkind: "open question", qstatus: "open",
    means: "A paper said this needed studying, and we found no later paper in the library that took it up." },
  { id: "real", role: "conflict", label: "Disagreements", qkind: "disagreement", qstatus: "real",
    means: "Two papers' findings conflict; an AI check during the build found the conflict likely. No person has reviewed it yet." },
  { id: "limit", role: "limit", label: "Recurring limits", qkind: "limitation", qstatus: "limit",
    means: "Several independent teams report the same limitation." },
  { id: "method", role: "transfer", label: "Might transfer",
    means: "A method from one area looks related to a problem in another. Not yet verified." },
];

export default function ExploreClient({ cov }: { cov: Coverage }) {
  const [viewP, setView] = useHashParam("view");
  const view = viewP === "limits" ? "limits" : "kinds";
  const [libP, setLib] = useHashParam("lib");
  const libs = useMemo(() => cov.libraries.filter((l) => !libP || l.slug === libP), [cov, libP]);
  const [sel, setSel] = useState<Sel>(null);
  // A paper in two libraries is one paper: the whole site is counted in different papers, as on every other page.
  const all = libs.length === cov.libraries.length;
  const shown = all ? cov.totals.papers : libs.reduce((s, l) => s + l.papers, 0);
  const cols = view === "kinds" ? KIND_COLS.map((k) => k.id as string) : cov.categories;

  const selLib = sel ? cov.libraries.find((l) => l.slug === sel.lib) : null;
  const kindCol = sel ? KIND_COLS.find((k) => k.id === sel.col) : null;
  const pick = (lib: string, col: string) => setSel((s) => (s?.lib === lib && s.col === col ? null : { lib, col }));

  const inspector = !sel || !selLib ? (
    <p className="insp-empty">Pick a cell to see what it counts, what it means and where to read it.</p>
  ) : kindCol ? (
    <>
      <section>
        <span className="insp-k">{selLib.name}</span>
        <h3><StatusLabel role={kindCol.role} n={selLib.kinds[kindCol.id]}>{kindCol.label}</StatusLabel></h3>
        <p>{kindCol.means}</p>
        {selLib.kinds[kindCol.id] === 0 && (kindCol.id === "real" && selLib.flagged > 0
          ? <p><strong>None confirmed.</strong> {selLib.flagged} {selLib.flagged === 1 ? "pair is" : "pairs are"} flagged by code and not yet audited; they are not counted here.</p>
          : <p><strong>None in this corpus.</strong> That is a statement about these {selLib.papers} papers only.</p>)}
      </section>
      <section>
        <span className="insp-k">Read them</span>
        {kindCol.qkind
          ? <Link prefetch={false} className="btn" href={`/questions/?lib=${selLib.slug}&kind=${encodeURIComponent(kindCol.qkind)}${kindCol.qstatus ? `&status=${kindCol.qstatus}` : ""}`}>Open these records</Link>
          : <Link prefetch={false} className="btn" href={`/library/${selLib.slug}/`}>Open the library</Link>}
      </section>
    </>
  ) : (
    <>
      <section>
        <span className="insp-k">{selLib.name} · reported limitation</span>
        <h3>{catLabel(sel.col)}</h3>
        <p>{(selLib.limits[sel.col] ?? []).length
          ? <>Reported by {(selLib.limits[sel.col] ?? []).length} of {selLib.papers} papers, in the category the extraction gave it. Similar categories with other names are not merged.</>
          : <><strong>None in this corpus.</strong> No paper in this library reports a limitation in this category.</>}</p>
      </section>
      {(selLib.limits[sel.col] ?? []).length > 0 && (
        <section>
          <span className="insp-k">Papers</span>
          <ul className="insp-list">
            {(selLib.limits[sel.col] ?? []).slice(0, 12).map((p) => (
              <li key={p.wid}><Link prefetch={false} href={`/paper/${p.wid}/`}>{p.title}</Link> <span className="muted mono">{p.year ?? ""}</span></li>
            ))}
          </ul>
        </section>
      )}
    </>
  );

  return (
    <>
      <div className="filterbar explore-bar">
        <div className="tabs-list" role="tablist" aria-label="What the columns show">
          <Glide active='[aria-selected="true"]' />
          {(["kinds", "limits"] as const).map((v) => (
            <button key={v} role="tab" type="button" aria-selected={view === v} onClick={() => { setView(v === "kinds" ? null : v); setSel(null); }}>
              {v === "kinds" ? "Kinds of result" : "Reported limitations"}
            </button>
          ))}
        </div>
        <label>Library
          <Select value={libP ?? ""} onChange={(e) => { setLib(e.target.value || null); setSel(null); }}>
            <option value="">All libraries</option>
            {cov.libraries.map((l) => <option key={l.slug} value={l.slug}>{l.name}</option>)}
          </Select>
        </label>
        <p className="explore-scope small" aria-live="polite"><strong className="mono">{shown.toLocaleString("en")}</strong> {all ? "different papers" : "papers"} in
          {" "}{libs.length === 1 ? "one library" : `${libs.length} libraries`}; only these are counted.{all && cov.totals.shared > 0
            ? ` ${cov.totals.shared} of them are in more than one library, so the rows below add up to ${(shown + cov.totals.shared).toLocaleString("en")}.` : ""}</p>
      </div>
      <Workspace title="Details" hasSelection={!!sel} onClose={() => setSel(null)} inspector={inspector}>
        <div className="cov-wrap">
          <table className="cov">
            <caption className="sr-only">Coverage: {view === "kinds" ? "kinds of result" : "reported limitations"} by library</caption>
            <thead>
              <tr>
                <th scope="col">Library</th>
                <th scope="col" className="cov-text">Text read</th>
                {view === "kinds"
                  ? KIND_COLS.map((k) => <th scope="col" key={k.id}><StatusLabel role={k.role}>{k.label}</StatusLabel></th>)
                  : cov.categories.map((c) => <th scope="col" key={c}>{catLabel(c)}</th>)}
              </tr>
            </thead>
            <tbody>
              {libs.map((l) => (
                <tr key={l.slug}>
                  <th scope="row"><Link prefetch={false} href={`/library/${l.slug}/`}>{l.name}</Link><span className="muted small"> {l.papers} papers</span></th>
                  <td className="cov-text" data-label="Text read">
                    <span className="cov-ft" aria-hidden="true"><span style={{ width: `${l.papers ? (l.fullText / l.papers) * 100 : 0}%` }} /></span>
                    <span className="small"><span className="mono">{l.fullText}</span> full text, <span className="mono">{l.abstractOnly}</span> abstract only</span>
                  </td>
                  {cols.map((c) => {
                    const n = view === "kinds" ? l.kinds[c as keyof CovLibrary["kinds"]] : (l.limits[c] ?? []).length;
                    const on = sel?.lib === l.slug && sel.col === c;
                    return (
                      <td key={c} className={n ? "cov-cell" : "cov-cell cov-none"} data-label={view === "kinds" ? KIND_COLS.find((k) => k.id === c)?.label : catLabel(c)}>
                        <button type="button" aria-pressed={on} onClick={() => pick(l.slug, c)}
                                aria-label={`${l.name}: ${n ? n : view === "kinds" && c === "real" && l.flagged > 0 ? "none confirmed" : "none in this corpus"} — ${view === "kinds" ? KIND_COLS.find((k) => k.id === c)?.label : catLabel(c)}`}>
                          {n ? <span className="mono cov-n">{n}</span>
                            : <span className="cov-empty">{view === "kinds" && c === "real" && l.flagged > 0 ? "None confirmed" : "None in this corpus"}</span>}
                        </button>
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="small muted cov-note">Counts, not grades: no cell is darker because it matters more. {view === "limits"
          ? "Limitation categories are the eight reported by the most papers across all libraries, as the extraction named them."
          : "Disagreements count only the ones an AI audit confirmed; flagged ones not yet checked are on each library page."}</p>
      </Workspace>
    </>
  );
}
