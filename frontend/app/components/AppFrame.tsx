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
import { RESEARCH, TRUST, MORE, icon, P, type NavItem } from "./navItems";

type Item = NavItem;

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
        <Link prefetch={false} href="/" className="side-link side-home" data-tip="Home"><span className="side-ic">{icon(P.home)}</span><span className="side-tx">Home</span></Link>
        <Group label="Research" items={RESEARCH} path={path} />
        <Group label="How it is checked" items={TRUST} path={path} />
        <details className="side-more">
          <summary className="side-link"><span className="side-ic">{icon(P.more)}</span><span className="side-tx">More</span></summary>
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
