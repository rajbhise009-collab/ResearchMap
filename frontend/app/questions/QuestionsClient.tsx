"use client";
import Capped from "../components/Capped";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import ExportButtons from "../components/ExportButtons";
import StatusLine from "../components/StatusLine";
import TitleSource from "../components/TitleSource";
import { shortDate } from "../components/StatusChange";
import { Glyph } from "../components/Glyph";
import { STATUS, type StatusKey } from "../../lib/status";
import { Select, TextInput } from "../components/Controls";

interface Item { qid: string; kind: string; library: string; title: string; title_full?: string; first_seen: string | null;
                 statusKey: string; events: number; raised?: number | null;
                 word?: string; title_by?: "ai"; paper_words?: string }
// The kind as a visitor names it (the spec's vocabulary). A title is set as the paper's own words only where nobody rewrote it.
const KIND: Record<string, string> = { "open question": "Open question", disagreement: "Disagreement", limitation: "Recurring limit" };

/** Each explained in one sentence above the list whenever it holds any. */
const EXPLAINED: StatusKey[] = ["less-sure", "set-aside", "study-note"];

const saysKind = (status: string | undefined, kind: string) =>
  !!status && (status.startsWith(KIND[kind] ?? kind) || (KIND[kind] ?? kind).startsWith(status));

export default function QuestionsClient({ items, libs, statuses }: {
  items: Item[]; libs: Array<{ slug: string; name: string }>; statuses: Record<string, string>;
}) {
  const [lib, setLib] = useState("");
  const [kind, setKind] = useState("");
  const [status, setStatus] = useState("");
  const [q, setQ] = useState("");
  const libName = useMemo(() => new Map(libs.map((l) => [l.slug, l.name])), [libs]);
  // The filters live in the address (?lib, ?kind, ?status), so they survive Back, a reload and a shared link.
  // The search text never goes into the address: what a reader types stays on their device.
  const [ready, setReady] = useState(false);
  useEffect(() => {
    const sp = new URLSearchParams(window.location.search);
    const l = sp.get("lib"); if (l && libs.some((x) => x.slug === l)) setLib(l);
    const k = sp.get("kind"); if (k && ["open question", "disagreement", "limitation"].includes(k)) setKind(k);
    const st = sp.get("status"); if (st && st in statuses) setStatus(st);
    setReady(true);
  }, [libs, statuses]);
  useEffect(() => {
    if (!ready) return;
    const u = new URL(window.location.href);
    for (const [key, v] of [["lib", lib], ["kind", kind], ["status", status]] as const) { if (v) u.searchParams.set(key, v); else u.searchParams.delete(key); }
    if (u.href !== window.location.href) history.replaceState(history.state, "", u.pathname + u.search + u.hash);
  }, [ready, lib, kind, status]);
  const shown = items.filter((i) => (!lib || i.library === lib) && (!kind || i.kind === kind)
    && (status ? i.statusKey === status : i.statusKey !== "study-note")
    && (!q || `${i.title} ${i.paper_words ?? ""}`.toLowerCase().includes(q.toLowerCase())));
  const notes = items.filter((i) => i.statusKey === "study-note").length;
  const counts = shown.reduce<Record<string, number>>((m, i) => ({ ...m, [i.statusKey]: (m[i.statusKey] || 0) + 1 }), {});
  const about = [...EXPLAINED.filter((k) => counts[k]).map((k) => STATUS[k].explain),
    ...(!status && notes > 0 ? [`${notes} study-specific notes are not in this list. Choose that status to see them.`] : [])].join(" ");
  return (
    <>
      <form className="filters" role="search" onSubmit={(e) => e.preventDefault()}>
        <label>Search the titles<TextInput type="search" value={q} onChange={(e) => setQ(e.target.value)}
                                         placeholder="e.g. red meat" /></label>
        <label>Library<Select value={lib} onChange={(e) => setLib(e.target.value)}>
          <option value="">All libraries</option>
          {libs.map((l) => <option key={l.slug} value={l.slug}>{l.name}</option>)}</Select></label>
        <label>Kind<Select value={kind} onChange={(e) => setKind(e.target.value)}>
          <option value="">All kinds</option><option value="open question">Open questions</option>
          <option value="disagreement">Disagreements</option><option value="limitation">Recurring limits</option></Select></label>
        <label>Status<Select value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">Any status</option>
          {Object.entries(statuses).map(([k, w]) => <option key={k} value={k}>{w}</option>)}</Select></label>
      </form>
      <div className="list-toolbar">
      <p className="counts" aria-live="polite">
        <strong>{shown.length.toLocaleString("en")} of {items.length.toLocaleString("en")} records</strong>
        {Object.entries(counts).map(([k, n]) => <span key={k} className="status"><Glyph shape={STATUS[k as StatusKey].shape} />{statuses[k]}: {n.toLocaleString("en")}</span>)}
        {(counts.unchecked ?? 0) > 0 && shown.length > counts.unchecked &&
          <span className="counts-note">Flagged pairs that nobody has checked yet come last.</span>}
      </p>
        <ExportButtons name="researchmap-questions" rows={() => shown.map((i) => ({ record: i.qid, title: i.title, title_by: i.title_by ? "AI" : "", paper_words: i.paper_words ?? "", kind: i.kind,
          library: libName.get(i.library) ?? i.library, status: i.word ?? statuses[i.statusKey] ?? i.statusKey, first_seen: i.first_seen ?? "", link: `/q/${i.qid}/` }))} />
      </div>
      {about && <p className="small muted">{about}</p>}
      {shown.length === 0 ? (
        <p className="empty-state">No record matches these filters. Clear the search or choose “All”.</p>
      ) : (
        <Capped total={shown.length} resetKey={[lib, kind, status, q].join("|")} noun={["record", "records"]}>
        <ul className="record-list cap-list stagger">
          {shown.map((i) => (
            <li key={i.qid}>
              <span className="rl-meta">{i.word
                ? <span className={`status status-${i.statusKey}`}><Glyph shape={STATUS[i.statusKey as StatusKey].shape} /><span>{i.word}</span></span>
                : <StatusLine status={i.statusKey as StatusKey} />}
                {i.statusKey === "study-note" || saysKind(statuses[i.statusKey], i.kind) ? "" : ` · ${KIND[i.kind] ?? i.kind}`} · {libName.get(i.library) ?? i.library}
                {i.kind === "open question" && ` · Raised in ${i.raised ? `a ${i.raised} paper` : "a paper"}, as extracted`}</span>
              <Link prefetch={false} className={i.kind === "open question" && !i.title_by ? "rl-title" : "rl-title rl-ours"} href={`/q/${i.qid}/`} title={i.title_full}>{i.title}</Link>
              <TitleSource by={i.title_by} words={i.paper_words} />
              <span className="rl-meta">Record {i.qid} · first seen {shortDate(i.first_seen)} · {i.events} event{i.events === 1 ? "" : "s"}</span>
            </li>
          ))}
        </ul>
        </Capped>
      )}
    </>
  );
}
