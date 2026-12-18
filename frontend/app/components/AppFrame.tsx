"use client";
// The application shell (plan §3): a left sidebar of sections, the main workspace, and (on pages that have one) a
// collapsible right inspector (ui-interactive.tsx Workspace). The landing page (/) is the public site: no sidebar, and
// the masthead carries the public links instead (SiteNav.tsx).
// - Desktop: the full sidebar. Tablet (901 to 1180 px): a narrow rail of icons, each with its name as a tooltip.
// - Phone (900 px and narrower): no sidebar; the masthead's menu button opens it as a drawer.
// The sidebar is server-rendered for each page (its links work without JavaScript), and one indicator glides to the
// current section (Glide.tsx). Groups keep each list to 5 to 7 choices (Hick); the rest is under "More".
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import Glide from "./Glide";

type Item = { href: string; label: string; also: string[]; icon: ReactNode };
const I = (d: string) => <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
  strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={d} /></svg>;
const RESEARCH: Item[] = [
  { href: "/overview/", label: "Overview", also: [], icon: I("M4 13h6V4H4zM14 20h6v-9h-6zM14 4h6v4h-6zM4 20h6v-3H4z") },
  { href: "/library/", label: "Libraries", also: ["/gaps/"], icon: I("M5 4v16M10 4v16M15 5l4 14.5M3 20h18") },
  { href: "/explore/", label: "Explore evidence", also: ["/matrix/"], icon: I("M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM17.5 14v7M14 17.5h7") },
  { href: "/questions/", label: "Questions", also: ["/q/", "/gap/"], icon: I("M9.1 9a3 3 0 1 1 4.2 2.7c-.8.4-1.3 1.1-1.3 2V15M12 18.5h.01M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20z") },
  { href: "/papers/", label: "Papers", also: ["/paper/"], icon: I("M14 3H6a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8zM14 3v5h5M8.5 13h7M8.5 17h5") },
  { href: "/saved/", label: "Saved", also: [], icon: I("M6 3h12v18l-6-4-6 4z") },
];
const TRUST: Item[] = [
  { href: "/method/", label: "Methodology", also: ["/docs/"], icon: I("M4 6h16M4 12h10M4 18h7M17 15l2 2 3-4") },
  { href: "/accuracy/", label: "Accuracy", also: ["/findings/"], icon: I("M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6zM9 12l2 2 4-4") },
];
const MORE: Array<[string, string]> = [["/briefs/", "Proposal check"], ["/docs/", "Documentation"], ["/about/", "About"], ["/contact/", "Contact"]];

function isOn(path: string, it: Item) { return path.startsWith(it.href) || it.also.some((a) => path.startsWith(a)); }

function Group({ label, items, path }: { label: string; items: Item[]; path: string }) {
  return (
    <div className="side-group" role="group" aria-label={label}>
      <p className="side-h" aria-hidden="true">{label}</p>
      <div className="side-list">
        <Glide active=".on" />
        {items.map((it) => {
          const on = isOn(path, it);
          return (
            <Link prefetch={false} key={it.href} href={it.href} className={on ? "side-link on" : "side-link"}
                  aria-current={on ? "page" : undefined} data-tip={it.label}>
              <span className="side-ic">{it.icon}</span><span className="side-tx">{it.label}</span>
            </Link>
          );
        })}
      </div>
    </div>
  );
}

export default function AppFrame({ children }: { children: ReactNode }) {
  const path = usePathname() || "/";
  const site = path === "/";
  return (
    <div className="frame" data-frame={site ? "site" : "app"}>
      <nav id="site-nav" className="side-nav" aria-label="Main">
        <Group label="Research" items={RESEARCH} path={path} />
        <Group label="How it is checked" items={TRUST} path={path} />
        <details className="side-more">
          <summary className="side-link"><span className="side-ic">{I("M5 12h.01M12 12h.01M19 12h.01")}</span><span className="side-tx">More</span></summary>
          <div className="side-more-list">
            {MORE.map(([href, label]) => (
              <Link prefetch={false} key={href} href={href} className={path.startsWith(href) ? "side-link sm on" : "side-link sm"}
                    aria-current={path.startsWith(href) ? "page" : undefined}><span className="side-tx">{label}</span></Link>
            ))}
          </div>
        </details>
        <Link prefetch={false} href="/accuracy/" className="side-note">
          <strong>Research preview.</strong> <span>Not yet validated: see what has been measured.</span>
        </Link>
      </nav>
      <div className="frame-main">{children}</div>
    </div>
  );
}
