"use client";
// Tap pill glide: put <Glide /> as the first child of a group of pills (each option a button with aria-pressed, or a
// link with aria-current="page"). One indicator sits under the chosen option and slides to the next one when the
// choice changes (transform only: a FLIP from the old box to the new one, settling with a small spring). Without
// JavaScript, or until it measures, the options keep their own pressed fill, so nothing is ever unstyled.
import { useEffect, useRef } from "react";

const ACTIVE = '[aria-pressed="true"], [aria-current="page"]';

/** `active`: the selector for the chosen option among the group's children (default: pressed or current page). */
export default function Glide({ active = ACTIVE }: { active?: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    const el = ref.current, host = el?.parentElement;
    if (!el || !host) return;
    host.classList.add("glide-host");
    let last: { x: number; y: number; w: number; h: number } | null = null;   // relative to the group
    const reduce = matchMedia("(prefers-reduced-motion: reduce)");
    const place = (animate: boolean) => {
      const on = host.querySelector<HTMLElement>(`:scope > :is(${active})`);
      if (!on) { el.removeAttribute("data-ready"); host.removeAttribute("data-glide"); last = null; return; }
      const hb = host.getBoundingClientRect(), b = on.getBoundingClientRect();
      const x = b.left - hb.left + host.scrollLeft, y = b.top - hb.top + host.scrollTop;
      // the indicator takes the new box at once (its own size, no layout animation); the motion is a transform
      el.style.width = `${b.width}px`; el.style.height = `${b.height}px`;
      const to = `translate(${x}px, ${y}px)`;
      if (animate && last && !reduce.matches && (last.x !== x || last.y !== y)) {
        el.removeAttribute("data-moving");
        el.style.transform = `translate(${last.x}px, ${last.y}px) scale(${last.w / b.width}, ${last.h / b.height})`;
        void el.offsetWidth;                                   // commit the start frame
        el.setAttribute("data-moving", "");
      }
      el.style.transform = to;
      el.setAttribute("data-ready", "");
      host.setAttribute("data-glide", "");
      last = { x, y, w: b.width, h: b.height };
    };
    place(false);
    const mo = new MutationObserver(() => place(true));
    mo.observe(host, { subtree: true, attributes: true, attributeFilter: ["aria-pressed", "aria-current", "class"], childList: true });
    const ro = new ResizeObserver(() => place(false));
    ro.observe(host);
    return () => { mo.disconnect(); ro.disconnect(); host.removeAttribute("data-glide"); };
  }, [active]);
  return <span ref={ref} className="glide" aria-hidden="true" />;
}
