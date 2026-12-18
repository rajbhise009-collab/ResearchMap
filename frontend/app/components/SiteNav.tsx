"use client";
// The public site's links in the masthead, on the landing page only (plan screen 1): Product, Capabilities,
// Methodology, Documentation, and the one primary action. No sign-in or pricing (there are no accounts and nothing is
// sold). Inside the application the sidebar (AppFrame.tsx) is the navigation instead.
// The masthead's button stays quiet while the hero's own button is on screen, and fills in once it scrolls away, so
// the way into the application is always one press away without two loud buttons competing.
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import CtaButton from "./CtaButton";

export default function SiteNav() {
  const path = usePathname() || "/";
  const [lit, setLit] = useState(false);
  useEffect(() => {
    if (path !== "/") return;
    const el = document.getElementById("hero-cta");
    if (!el || typeof IntersectionObserver === "undefined") { setLit(true); return; }
    const io = new IntersectionObserver(([e]) => setLit(!e.isIntersecting), { rootMargin: "-56px 0px 0px 0px" });
    io.observe(el);
    return () => io.disconnect();
  }, [path]);
  if (path !== "/") return null;
  return (
    <>
      <nav className="site-links" aria-label="Site">
        <a href="#product">Product</a>
        <a href="#capabilities">Capabilities</a>
        <Link prefetch={false} href="/method/">Methodology</Link>
        <Link prefetch={false} href="/documentation/">Documentation</Link>
      </nav>
      <span className="site-cta" data-lit={lit || undefined}>
        <CtaButton href="/overview/" size="sm" track="cta-explore-nav">Explore ResearchMap</CtaButton>
      </span>
    </>
  );
}
