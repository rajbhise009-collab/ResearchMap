"use client";
// Tap pill glide: put <Glide /> as the first child of a group of pills (each option a button with aria-pressed, or a
// link with aria-current="page"). One indicator sits under the chosen option and slides to the next one when the
// choice changes (transform only: a FLIP from the old box to the new one, 440 ms ease-in-out with a slight stretch at
// mid-travel). Without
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
      el.style.transform = to;
      if (animate && last && !reduce.matches && (last.x !== x || last.y !== y)) {
        // ease in and out, with a little stretch at mid-travel (longer along the way it moves, slightly flatter),
        // centred on the halfway point, so it reads as one soft object sliding over
        const w = b.width, h = b.height;
        const travel = Math.hypot(x - last.x, y - last.y);
        const sxMid = (last.w / w + 1) / 2 * (1 + Math.min(0.12, travel / (w * 8)));
        const syMid = (last.h / h + 1) / 2 * (travel > 4 ? 0.94 : 1);
        const cx = (last.x + last.w / 2 + x + w / 2) / 2, cy = (last.y + last.h / 2 + y + h / 2) / 2;
        el.getAnimations().forEach((a) => a.cancel());
        el.animate([
          { transform: `translate(${last.x}px, ${last.y}px) scale(${last.w / w}, ${last.h / h})` },
          { transform: `translate(${cx - (w * sxMid) / 2}px, ${cy - (h * syMid) / 2}px) scale(${sxMid}, ${syMid})`, offset: 0.5 },
          { transform: to },
        ], { duration: 440, easing: "cubic-bezier(0.65, 0, 0.35, 1)" });
      }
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
