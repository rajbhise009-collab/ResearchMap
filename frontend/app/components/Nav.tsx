"use client";
import { useEffect, useRef } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import Glide from "./Glide";

const LINKS: Array<[string, string, string[]]> = [
  // [href, label, other routes that belong to this section]
  ["/library/", "Libraries", ["/gaps/", "/papers/", "/paper/", "/matrix/"]],
  ["/questions/", "Questions", ["/q/", "/gap/"]],
  ["/briefs/", "Briefs", []],
  ["/accuracy/", "Accuracy", ["/findings/"]],
  ["/method/", "Method", []],
  ["/about/", "About", []],
];

export default function Nav() {
  const path = usePathname() || "/";
  // After the first in-app page change, pages fade in (globals.css
  // html[data-nav]); the first load never animates.
  const first = useRef(true);
  const navRef = useRef<HTMLElement>(null);
  useEffect(() => {
    // Phones: the nav wraps to its own row (nothing hidden); if a very narrow
    // screen still scrolls it, keep the current page in view.
    const nav = navRef.current;
    const on = nav?.querySelector<HTMLElement>("a.on");
    if (nav && on && nav.scrollWidth > nav.clientWidth) {
      nav.scrollLeft = on.offsetLeft - (nav.clientWidth - on.offsetWidth) / 2;
    }
    if (first.current) { first.current = false; return; }
    document.documentElement.setAttribute("data-nav", "");
  }, [path]);
  return (
    <nav id="site-nav" aria-label="Main" ref={navRef}>
      <Glide active=".on" />
      {LINKS.map(([href, label, also]) => {
        const on = path.startsWith(href) || also.some((a) => path.startsWith(a));
        return (
        <Link prefetch={false} key={href} href={href}
          aria-current={path.startsWith(href) ? "page" : undefined}
          className={on ? "on" : undefined}
          // A mouse or touch click (detail > 0) gives up focus after it
          // navigates, so some browsers do not draw the keyboard focus ring
          // on the current page's link. Keyboard activation keeps focus.
          onClick={(e) => { if (e.detail > 0) e.currentTarget.blur(); }}>
          {label}
        </Link>
        );
      })}
    </nav>
  );
}
