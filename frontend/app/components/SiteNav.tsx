"use client";
// The public site's links in the masthead, on the landing page only (plan screen 1): Product, Capabilities,
// Methodology, Documentation, and the one primary action. No sign-in or pricing (there are no accounts and nothing is
// sold). Inside the application the sidebar (AppFrame.tsx) is the navigation instead.
import Link from "next/link";
import { usePathname } from "next/navigation";

export default function SiteNav() {
  const path = usePathname() || "/";
  if (path !== "/") return null;
  return (
    <>
      <nav className="site-links" aria-label="Site">
        <a href="#product">Product</a>
        <a href="#capabilities">Capabilities</a>
        <Link prefetch={false} href="/method/">Methodology</Link>
        <Link prefetch={false} href="/docs/">Documentation</Link>
      </nav>
      <Link prefetch={false} href="/overview/" className="btn btn-primary site-cta" data-track="cta-explore-nav">Explore ResearchMap</Link>
    </>
  );
}
