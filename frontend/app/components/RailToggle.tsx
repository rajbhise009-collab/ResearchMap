"use client";
// The record's side panel (history, how we know, related questions, citation). On a wide screen the button hides or
// shows it, so the record can use the full width; on a narrow screen the same panel opens as a drawer from the
// bottom. The state is one attribute on <html> (data-rail="hidden" | "open"), so the CSS does the rest and the panel
// is always in the page for readers without JavaScript and for print.
import { useEffect, useState } from "react";

const NARROW = "(max-width: 900px)";

export default function RailToggle() {
  const [narrow, setNarrow] = useState(false);
  const [on, setOn] = useState(false);          // narrow: drawer open.  wide: panel hidden.
  useEffect(() => {
    const mq = window.matchMedia(NARROW);
    const sync = () => setNarrow(mq.matches);
    sync();
    mq.addEventListener("change", sync);
    return () => mq.removeEventListener("change", sync);
  }, []);
  useEffect(() => {
    const root = document.documentElement;
    root.removeAttribute("data-rail");
    if (on) root.setAttribute("data-rail", narrow ? "open" : "hidden");
    return () => root.removeAttribute("data-rail");
  }, [on, narrow]);
  useEffect(() => {
    if (!(on && narrow)) return;
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") setOn(false); };
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, [on, narrow]);
  const label = narrow ? "History, sources and how we know" : on ? "Show the side panel" : "Hide the side panel";
  return (
    <>
      <button type="button" className="btn btn-quiet rail-toggle" aria-controls="rec-rail"
              aria-expanded={narrow ? on : !on} onClick={() => setOn((v) => !v)}>{label}</button>
      {narrow && on && <div className="rail-scrim" onClick={() => setOn(false)} aria-hidden="true" />}
    </>
  );
}
