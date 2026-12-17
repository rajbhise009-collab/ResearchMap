"use client";
// Number odometer, for headline counts only (papers, open questions, disagreements, libraries on the home and library
// pages). The static HTML shows the final number as plain inline text (no JavaScript needed, nothing shifts, and the
// page's text, for readers, copy and paste and search engines, is the number alone). Each digit carries the digits
// below it as CSS content stacked above it (motion.css .odo-col::before). When the count first scrolls into view,
// each digit rolls up from 0 (transform only, about 640 ms with a soft ease-out, a 70 ms stagger); reduced motion: no roll.
import { useEffect, useRef } from "react";

const DIGITS = "0123456789".split("");

export default function Odometer({ value, className = "" }: { value: number; className?: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const text = value.toLocaleString("en");
  useEffect(() => {
    const el = ref.current;
    if (!el || matchMedia("(prefers-reduced-motion: reduce)").matches || typeof IntersectionObserver === "undefined") return;
    const io = new IntersectionObserver((entries) => {
      if (!entries.some((e) => e.isIntersecting)) return;
      io.disconnect();
      el.querySelectorAll<HTMLElement>(".odo-col").forEach((col, i, all) => {
        const d = Number(col.textContent);
        if (!d) return;
        col.animate([{ transform: `translateY(${d * 1.2}em)` }, { transform: "none" }],
                    { duration: 640 + d * 20, delay: (all.length - 1 - i) * 70, easing: "cubic-bezier(0.22, 1, 0.36, 1)", fill: "backwards" });
      });
    }, { threshold: 0.6 });
    io.observe(el);
    return () => io.disconnect();
  }, [value]);
  return (
    <span ref={ref} className={`odo ${className}`.trim()}>
      {text.split("").map((ch, i) => /\d/.test(ch)
        ? <span key={i} className="odo-d"><span className="odo-col" data-seq={DIGITS.slice(0, Number(ch)).join("\n")}>{ch}</span></span>
        : <span key={i}>{ch}</span>)}
    </span>
  );
}
