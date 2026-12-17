"use client";
// Mask reveal, used only for the home page's section headings (.mask-in) and, in CSS alone, the library map's legend.
// A heading that is below the fold when the page loads waits behind its mask and slides up into place when it scrolls
// into view (transform, 640 ms soft ease-out). Headings already on screen at load are never hidden, so nothing flashes;
// without JavaScript or under reduced motion every heading is simply there.
import { useEffect } from "react";
import { usePathname } from "next/navigation";

export default function MaskReveal() {
  const path = usePathname();
  useEffect(() => {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches || typeof IntersectionObserver === "undefined") return;
    const els = [...document.querySelectorAll<HTMLElement>(".mask-in")]
      .filter((el) => el.getBoundingClientRect().top > innerHeight);
    if (!els.length) return;
    els.forEach((el) => el.setAttribute("data-pending", ""));
    const io = new IntersectionObserver((entries) => {
      // in view, or already scrolled past (a jump or a fast fling): never leave a heading hidden
      for (const e of entries) if (e.isIntersecting || e.boundingClientRect.bottom < 0) { e.target.removeAttribute("data-pending"); io.unobserve(e.target); }
    }, { threshold: 0.5 });
    els.forEach((el) => io.observe(el));
    return () => { io.disconnect(); els.forEach((el) => el.removeAttribute("data-pending")); };
  }, [path]);
  return null;
}
