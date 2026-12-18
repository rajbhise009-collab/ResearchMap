"use client";
// The landing page's primary action. It answers the pointer: a soft light follows it across the button, the arrow
// leans forward on hover, the button presses in on click, and once after the page settles a single sheen crosses it.
// Transform, opacity and a background position only. Reduced motion: no sheen, no light, no lean.
import Link from "next/link";
import type { ReactNode } from "react";

export default function CtaButton({ href, children, size = "lg", track, id }: {
  href: string; children: ReactNode; size?: "lg" | "sm"; track?: string; id?: string;
}) {
  return (
    <Link prefetch={false} href={href} id={id} className={`cta-main cta-${size}`} data-track={track}
          onPointerMove={(e) => {
            const r = e.currentTarget.getBoundingClientRect();
            e.currentTarget.style.setProperty("--mx", `${e.clientX - r.left}px`);
            e.currentTarget.style.setProperty("--my", `${e.clientY - r.top}px`);
          }}>
      <span className="cta-label">{children}</span>
      <span className="cta-arrow" aria-hidden="true">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round"><path d="M5 12h14M13 6l6 6-6 6" /></svg>
      </span>
    </Link>
  );
}
