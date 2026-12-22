"use client";
// A select whose list grows out of the button that opened it (origin-aware: it unfolds from the button's edge, down or
// up depending on the room below; opens in 250 ms from 0.95 scale, closes in 150 ms; transform and opacity). Keyboard: Enter, Space or the arrow keys open it;
// arrows move, Home and End jump, a letter jumps to the next option starting with it, Enter picks, Escape or Tab
// closes and returns focus. A click outside closes it. The chosen option carries a check, and the list is drawn in the
// theme's own colours. ARIA: a button with aria-haspopup="listbox" and a listbox with options.
import { useEffect, useId, useLayoutEffect, useRef, useState } from "react";

export interface MenuOption { value: string; label: string; hint?: string }

export default function MenuSelect({ value, options, onChange, label, className = "" }: {
  value: string; options: MenuOption[]; onChange: (v: string) => void; label: string; className?: string;
}) {
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const [up, setUp] = useState(false);
  const btn = useRef<HTMLButtonElement>(null);
  const list = useRef<HTMLUListElement>(null);
  const id = useId();
  const current = options.find((o) => o.value === value) ?? options[0];

  const closing = useRef(0);
  const openAt = (i: number) => {
    window.clearTimeout(closing.current); list.current?.classList.remove("pop-out");   // reopened mid-exit
    const b = btn.current?.getBoundingClientRect();
    setUp(!!b && innerHeight - b.bottom < Math.min(360, options.length * 48 + 16) && b.top > innerHeight - b.bottom);
    setActive(Math.max(0, i)); setOpen(true);
  };
  const close = (focus = true) => {
    if (focus) btn.current?.focus();
    const l = list.current;
    // a short exit (150 ms, motion.css .pop-out), then the list goes; none under reduced motion
    if (l && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
      l.classList.add("pop-out");
      closing.current = window.setTimeout(() => setOpen(false), 150);
    } else setOpen(false);
  };
  const pick = (i: number) => { const o = options[i]; close(); if (o && o.value !== value) onChange(o.value); };

  useLayoutEffect(() => { if (open) list.current?.focus(); }, [open]);
  useEffect(() => {
    if (!open) return;
    const out = (e: PointerEvent) => {
      if (!list.current?.contains(e.target as Node) && !btn.current?.contains(e.target as Node)) close(false);
    };
    document.addEventListener("pointerdown", out);
    return () => document.removeEventListener("pointerdown", out);
  }, [open]);
  useEffect(() => { list.current?.querySelector<HTMLElement>(`[data-i="${active}"]`)?.scrollIntoView({ block: "nearest" }); }, [active, open]);

  const onListKey = (e: React.KeyboardEvent) => {
    const n = options.length;
    if (e.key === "ArrowDown") { e.preventDefault(); setActive((a) => (a + 1) % n); }
    else if (e.key === "ArrowUp") { e.preventDefault(); setActive((a) => (a - 1 + n) % n); }
    else if (e.key === "Home") { e.preventDefault(); setActive(0); }
    else if (e.key === "End") { e.preventDefault(); setActive(n - 1); }
    else if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(active); }
    else if (e.key === "Escape") { e.preventDefault(); close(); }
    else if (e.key === "Tab") { close(false); }
    else if (e.key.length === 1 && /\S/.test(e.key)) {
      const k = e.key.toLowerCase();
      for (let j = 1; j <= n; j++) { const i = (active + j) % n; if (options[i].label.toLowerCase().startsWith(k)) { setActive(i); break; } }
    }
  };

  return (
    <span className={`menu-select ${className}`.trim()} data-open={open || undefined}>
      <button ref={btn} type="button" className="ctl-select menu-select-btn" aria-haspopup="listbox" aria-expanded={open}
              aria-controls={`${id}-list`} aria-label={`${label}: ${current?.label ?? ""}`}
              onClick={() => (open ? close() : openAt(options.indexOf(current)))}
              onKeyDown={(e) => { if (["ArrowDown", "ArrowUp"].includes(e.key)) { e.preventDefault(); openAt(options.indexOf(current)); } }}>
        <span className="menu-select-value">{current?.label}</span>
        <svg className="menu-select-chev" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2"
             strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6" /></svg>
      </button>
      {open && (
        <ul ref={list} id={`${id}-list`} role="listbox" tabIndex={-1} aria-label={label}
            aria-activedescendant={`${id}-o${active}`} className="menu-select-list pop-origin" data-up={up || undefined}
            style={{ ["--pop-x" as string]: "24px", ["--pop-y" as string]: up ? "100%" : "0" }} onKeyDown={onListKey}>
          {options.map((o, i) => (
            <li key={o.value} id={`${id}-o${i}`} data-i={i} data-value={o.value} role="option" aria-selected={o.value === value}
                data-active={i === active || undefined} onPointerEnter={() => setActive(i)} onClick={() => pick(i)}>
              <span className="menu-select-check" aria-hidden="true">{o.value === value ? "✓" : ""}</span>
              <span>{o.label}</span>{o.hint && <span className="menu-select-hint small muted">{o.hint}</span>}
            </li>
          ))}
        </ul>
      )}
    </span>
  );
}
