"use client";
// The phone menu button (390 px and narrower than 621 px): the masthead stays one row of brand, quick search, theme and
// menu, and the six sections open as a list under it. The open state lives on <html data-menu="open"> so the CSS in
// survey.css can show the nav without any other component knowing about it. Without JavaScript the button is not
// drawn and the nav simply wraps under the brand, so every destination stays reachable.
import { useEffect, useState } from "react";
import { usePathname } from "next/navigation";

export default function MenuButton() {
  const [open, setOpen] = useState(false);
  const path = usePathname();
  useEffect(() => {
    const root = document.documentElement;
    if (open) root.setAttribute("data-menu", "open"); else root.removeAttribute("data-menu");
    return () => root.removeAttribute("data-menu");
  }, [open]);
  useEffect(() => { setOpen(false); }, [path]);          // choosing a section closes the list
  useEffect(() => {
    if (!open) return;
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") setOpen(false); };
    // a press outside the drawer (on the dimmed page) closes it
    const out = (e: PointerEvent) => {
      const t = e.target as Element | null;
      if (t && !t.closest("#site-nav") && !t.closest(".menu-btn")) setOpen(false);
    };
    window.addEventListener("keydown", esc);
    document.addEventListener("pointerdown", out);
    return () => { window.removeEventListener("keydown", esc); document.removeEventListener("pointerdown", out); };
  }, [open]);
  return (
    <button type="button" className="menu-btn" aria-expanded={open} aria-controls="site-nav"
            aria-label="Menu" onClick={() => setOpen((v) => !v)}>
      <span className="swap" aria-hidden="true">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round"
             data-off={open ? "" : undefined}><path d="M4 7h16M4 12h16M4 17h16" /></svg>
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round"
             data-off={open ? undefined : ""}><path d="M6 6l12 12M18 6L6 18" /></svg>
      </span>
    </button>
  );
}
