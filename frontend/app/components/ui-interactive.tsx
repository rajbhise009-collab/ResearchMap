"use client";
// The design system's interactive pieces: tabs (with the glide), a sortable data grid (sticky header, keyboard
// selectable rows, a card list on phones), the workspace + inspector (a collapsible right panel; a bottom sheet with
// the page staged behind it on a phone), a dialog (native <dialog>, focus staged), pagination. Styles: system.css.
import { useEffect, useId, useMemo, useRef, useState, type ReactNode } from "react";
import Glide from "./Glide";

/* ---------------- Tabs ---------------- */
export function Tabs({ tabs, label, initial = 0, onChange }: {
  tabs: Array<{ id: string; label: ReactNode; panel: ReactNode }>; label: string; initial?: number;
  onChange?: (id: string) => void;
}) {
  const [i, setI] = useState(initial);
  const uid = useId();
  const refs = useRef<Array<HTMLButtonElement | null>>([]);
  const pick = (n: number, focus = false) => {
    const k = (n + tabs.length) % tabs.length;
    setI(k); onChange?.(tabs[k].id);
    if (focus) refs.current[k]?.focus();
  };
  return (
    <div className="tabs">
      <div className="tabs-list" role="tablist" aria-label={label}
           onKeyDown={(e) => {
             if (e.key === "ArrowRight") { e.preventDefault(); pick(i + 1, true); }
             if (e.key === "ArrowLeft") { e.preventDefault(); pick(i - 1, true); }
             if (e.key === "Home") { e.preventDefault(); pick(0, true); }
             if (e.key === "End") { e.preventDefault(); pick(tabs.length - 1, true); }
           }}>
        <Glide active='[aria-selected="true"]' />
        {tabs.map((t, n) => (
          <button key={t.id} ref={(el) => { refs.current[n] = el; }} role="tab" type="button" id={`${uid}-t${n}`}
                  aria-selected={n === i} aria-controls={`${uid}-p${n}`} tabIndex={n === i ? 0 : -1} onClick={() => pick(n)}>
            {t.label}
          </button>
        ))}
      </div>
      {/* every panel is rendered (so its text is in the page); only the chosen one shows */}
      {tabs.map((t, n) => (
        <div key={t.id} role="tabpanel" id={`${uid}-p${n}`} aria-labelledby={`${uid}-t${n}`} className="tab-panel" hidden={n !== i}>
          {t.panel}
        </div>
      ))}
    </div>
  );
}

/* ---------------- Data grid ---------------- */
export interface Column<T> {
  id: string; label: string; num?: boolean;
  cell: (row: T) => ReactNode;
  sort?: (row: T) => string | number;
}
export function DataGrid<T>({ rows, columns, rowKey, caption, onSelect, selected, initialSort, cards = true }: {
  rows: T[]; columns: Column<T>[]; rowKey: (r: T) => string; caption: string;
  onSelect?: (r: T) => void; selected?: string | null; initialSort?: { id: string; dir: 1 | -1 }; cards?: boolean;
}) {
  const [sort, setSort] = useState(initialSort ?? null);
  const sorted = useMemo(() => {
    if (!sort) return rows;
    const col = columns.find((c) => c.id === sort.id);
    if (!col?.sort) return rows;
    const f = col.sort;
    return [...rows].sort((a, b) => { const x = f(a), y = f(b); return (x < y ? -1 : x > y ? 1 : 0) * sort.dir; });
  }, [rows, columns, sort]);
  return (
    <div className="grid-wrap" data-cards={cards || undefined}>
      <table className="grid">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr>
            {columns.map((c) => {
              const dir = sort?.id === c.id ? (sort.dir === 1 ? "ascending" : "descending") : "none";
              return (
                <th key={c.id} scope="col" className={c.num ? "num" : undefined} aria-sort={c.sort ? dir : undefined}>
                  {c.sort ? (
                    <button type="button" onClick={() => setSort((s) => (s?.id === c.id ? { id: c.id, dir: (s.dir === 1 ? -1 : 1) as 1 | -1 } : { id: c.id, dir: c.num ? -1 : 1 }))}>
                      {c.label}<span className="sort-ind" aria-hidden="true" />
                    </button>
                  ) : c.label}
                </th>
              );
            })}
          </tr>
        </thead>
        <tbody>
          {sorted.map((r) => {
            const k = rowKey(r);
            return (
              <tr key={k} className={onSelect ? "clickable" : undefined} aria-selected={onSelect ? selected === k : undefined}
                  tabIndex={onSelect ? 0 : undefined}
                  onClick={onSelect ? () => onSelect(r) : undefined}
                  onKeyDown={onSelect ? (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onSelect(r); } } : undefined}>
                {columns.map((c) => <td key={c.id} className={c.num ? "num" : undefined} data-label={c.label}>{c.cell(r)}</td>)}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

/* ---------------- Workspace + inspector ---------------- */
export function Workspace({ children, inspector, title = "Details", hasSelection, onClose }: {
  children: ReactNode; inspector: ReactNode; title?: string; hasSelection: boolean; onClose?: () => void;
}) {
  const [open, setOpen] = useState(true);
  useEffect(() => { if (hasSelection) setOpen(true); }, [hasSelection]);
  const close = () => { setOpen(false); onClose?.(); };
  useEffect(() => {
    if (!open || !hasSelection) return;
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape" && innerWidth <= 1100) close(); };
    addEventListener("keydown", esc); return () => removeEventListener("keydown", esc);
  });
  return (
    <div className="workspace" data-insp={open ? "open" : "closed"} data-sel={hasSelection || undefined}>
      <div className="ws-main">
        {!open && (
          <p className="small" style={{ textAlign: "right", margin: "0 0 var(--s-2)" }}>
            <button type="button" className="btn btn-quiet insp-toggle" onClick={() => setOpen(true)}>Show {title.toLowerCase()}</button>
          </p>
        )}
        {children}
      </div>
      <div className="insp-scrim" aria-hidden="true" onClick={close} />
      <aside className="inspector" aria-label={title}>
        <div className="insp-head">
          <h2 className="insp-title">{title}</h2>
          <button type="button" className="btn btn-quiet insp-toggle" onClick={close} aria-label={`Hide ${title.toLowerCase()}`}>Hide</button>
        </div>
        <div className="insp-body">{inspector}</div>
      </aside>
    </div>
  );
}

/* ---------------- Dialog ---------------- */
export function Dialog({ open, onClose, title, children, actions }: {
  open: boolean; onClose: () => void; title: string; children: ReactNode; actions?: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const uid = useId();
  useEffect(() => {
    const d = ref.current; if (!d) return;
    if (open && !d.open) d.showModal();
    if (!open && d.open) d.close();
  }, [open]);
  return (
    <dialog ref={ref} className="dlg" aria-labelledby={`${uid}-h`} onClose={onClose}
            onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <div className="dlg-head"><h2 id={`${uid}-h`}>{title}</h2></div>
      <div className="dlg-body">{children}</div>
      <div className="dlg-foot">{actions ?? <button type="button" className="btn" onClick={onClose}>Close</button>}</div>
    </dialog>
  );
}

/* ---------------- Pagination ---------------- */
export function Pagination({ page, pages, onPage, label = "Pages" }: { page: number; pages: number; onPage: (p: number) => void; label?: string }) {
  if (pages <= 1) return null;
  return (
    <nav className="pager" aria-label={label}>
      <button type="button" className="btn btn-quiet" disabled={page <= 1} onClick={() => onPage(page - 1)}>Previous</button>
      <span className="pg-info" aria-live="polite">Page {page} of {pages}</span>
      <button type="button" className="btn btn-quiet" disabled={page >= pages} onClick={() => onPage(page + 1)}>Next</button>
    </nav>
  );
}
