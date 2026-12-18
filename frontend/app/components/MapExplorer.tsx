"use client";
// Makes a server-rendered map and its list of marks one control. Hovering or focusing a mark lights its list row and the
// other way round; selecting one scrolls the other into view; the selection lives in the address bar (#mark=ID) so Back
// brings you back to the same highlighted mark. A tooltip opens on hover and focus (desktop); on phones a tap selects
// the mark and a bottom sheet offers "Open the question". Esc, or a tap outside, closes it. Zoom buttons scale the map.
import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { useHashParam } from "../../lib/urlstate";

interface Tip { id: string; label: string; href: string; x: number; y: number }
const markOf = (el: Element | null) => el?.closest("[data-mark]") ?? null;
/** Bring a list row into view by scrolling the LIST only. The page itself must never move under a hovering pointer. */
function reveal(row: Element | null | undefined) {
  const box = row?.closest(".mapx-list") as HTMLElement | null;
  if (!row || !box) return;
  const r = (row as HTMLElement).getBoundingClientRect(), b = box.getBoundingClientRect();
  if (r.top < b.top) box.scrollTop -= b.top - r.top + 4;
  else if (r.bottom > b.bottom) box.scrollTop += r.bottom - b.bottom + 4;
}

export default function MapExplorer({ children, list }: { children: ReactNode; list: ReactNode }) {
  const root = useRef<HTMLDivElement>(null);
  const [sel, setSel] = useHashParam("mark");
  const [hover, setHover] = useState<string | null>(null);
  const [z, setZ] = useState(1);
  const [tip, setTip] = useState<Tip | null>(null);
  const [sheet, setSheet] = useState<Tip | null>(null);
  const [phone, setPhone] = useState(false);

  useEffect(() => {
    const mq = matchMedia("(max-width: 900px), (pointer: coarse)");
    const f = () => setPhone(mq.matches);
    f(); mq.addEventListener("change", f);
    return () => mq.removeEventListener("change", f);
  }, []);

  const describe = useCallback((el: Element): Tip | null => {
    const id = el.getAttribute("data-mark");
    const a = (el.matches("a") ? el : el.querySelector("a")) as Element | null;
    if (!id || !a) return null;
    const box = root.current?.querySelector(".mapx-canvas")?.getBoundingClientRect();
    const r = el.getBoundingClientRect();
    const label = a.getAttribute("aria-label") || (a.textContent || "").trim();
    return { id, label, href: a.getAttribute("href") || "#", x: box ? Math.min(Math.max(r.left - box.left + r.width / 2, 12), box.width - 12) : 0, y: box ? r.bottom - box.top : 0 };
  }, []);

  // highlight both sides: mark and row
  useEffect(() => {
    root.current?.querySelectorAll("[data-mark]").forEach((el) => {
      const id = el.getAttribute("data-mark");
      el.classList.toggle("is-hover", id === hover);
      el.classList.toggle("is-selected", id === sel);
    });
  }, [hover, sel, children]);

  // a selection from the URL (Back, a shared link): scroll the row into view, open the sheet or the tooltip
  useEffect(() => {
    if (!sel || !root.current) return;
    const row = root.current.querySelector(`li[data-mark="${CSS.escape(sel)}"]`);
    reveal(row);
    const m = root.current.querySelector(`svg a[data-mark="${CSS.escape(sel)}"]`);
    if (m) { const d = describe(m); if (d && phone) setSheet(d); else if (d) setTip(d); }
  }, [sel, phone, describe]);

  const close = useCallback(() => { setTip(null); setSheet(null); }, []);
  useEffect(() => {
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") close(); };
    const outside = (e: Event) => { if (root.current && !root.current.contains(e.target as Node) && !(e.target as Element).closest(".sheet")) close(); };
    window.addEventListener("keydown", esc);
    document.addEventListener("pointerdown", outside);
    return () => { window.removeEventListener("keydown", esc); document.removeEventListener("pointerdown", outside); };
  }, [close]);

  const over = (e: React.SyntheticEvent) => {
    const m = markOf(e.target as Element);
    if (!m) return;
    const id = m.getAttribute("data-mark");
    setHover(id);
    if (!phone && m.closest("svg")) { const d = describe(m); if (d) setTip(d); }
    if (m.closest("svg")) reveal(root.current?.querySelector(`li[data-mark="${CSS.escape(id || "")}"]`));
  };
  const out = () => { setHover(null); if (!phone) setTip((t) => (t && t.id === sel ? t : null)); };
  const click = (e: React.MouseEvent) => {
    const m = markOf(e.target as Element);
    if (!m || !m.closest("svg")) return;                    // list rows are handled by ClientNav (selection, then a transition)
    const id = m.getAttribute("data-mark");
    const a = (m.matches("a") ? m : m.closest("a")) as Element | null;
    setSel(id);                                              // in the URL before we leave: Back restores it
    e.preventDefault();
    if (phone) {                                             // phones: select first, open from the sheet
      const d = describe(m); if (d) setSheet(d);
      reveal(root.current?.querySelector(`li[data-mark="${CSS.escape(id || "")}"]`));
      return;
    }
    const href = a?.getAttribute("href");
    const go = (window as Window & { __rmGo?: (h: string) => boolean }).__rmGo;
    if (href && !(go && go(href))) window.location.assign(href);
  };

  return (
    <div className="mapx" ref={root} onMouseOver={over} onFocus={over} onMouseOut={out} onBlur={out} onClick={click}>
      <div className="mapx-canvas mapzoom">
        <div className="mapzoom-ctl" role="group" aria-label="Zoom">
          <button type="button" aria-label="Zoom in" onClick={() => setZ((v) => Math.min(3, +(v + 0.5).toFixed(1)))}>+</button>
          <button type="button" aria-label="Zoom out" onClick={() => setZ((v) => Math.max(1, +(v - 0.5).toFixed(1)))}>−</button>
        </div>
        <div className="mapzoom-view"><div className="mapzoom-inner" style={{ transform: `scale(${z})` }}>{children}</div></div>
        {tip && !phone && (
          <div className="maptip" role="status" style={{ left: tip.x, top: tip.y + 10 }}>
            <p>{tip.label}</p><a href={tip.href}>Open the question</a>
          </div>
        )}
      </div>
      <div className="mapx-list" aria-label="The marks, as a list">{list}</div>
      {/* in document.body, so an ancestor's transform (a page or library-switch animation) never pins it inside the page */}
      {sheet && phone && createPortal(
        <div className="sheet" role="dialog" aria-label="Selected mark">
          <p>{sheet.label}</p>
          <div className="sheet-actions"><a className="btn btn-primary" href={sheet.href}>Open the question</a>
            <button type="button" className="btn" onClick={close}>Close</button></div>
        </div>, document.body
      )}
    </div>
  );
}
