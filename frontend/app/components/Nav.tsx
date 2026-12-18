"use client";
import { useEffect, useRef } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import Glide from "./Glide";

// what each section is for, in one line (the link's title, shown on hover)
const PURPOSE: Record<string, string> = {
  "/library/": "Explore one field: its map, what was read and what it found",
  "/questions/": "Every tracked question across all fields, with its history",
  "/briefs/": "Check a research idea against one library before you commit to it",
  "/accuracy/": "What has been measured about how right the tool is, and what has not",
  "/method/": "How a paper becomes a mark on the map, step by step",
  "/about/": "Who makes this and why",
};
const LINKS: Array<[string, string, string[]]> = [
  // [href, label, other routes that belong to this section]
  ["/library/", "Libraries", ["/gaps/", "/papers/", "/paper/", "/matrix/"]],
  ["/questions/", "Questions", ["/q/", "/gap/"]],
  ["/briefs/", "Proposal check", []],
  ["/accuracy/", "Accuracy", ["/findings/"]],
  ["/method/", "Method", []],
  ["/about/", "About", []],
];

export default function Nav() {
  const path = usePathname() || "/";
  const navRef = useRef<HTMLElement>(null);
  useEffect(() => {
    // Phones: the nav wraps to its own row (nothing hidden); if a very narrow
    // screen still scrolls it, keep the current page in view.
    const nav = navRef.current;
    const on = nav?.querySelector<HTMLElement>("a.on");
    if (nav && on && nav.scrollWidth > nav.clientWidth) {
      nav.scrollLeft = on.offsetLeft - (nav.clientWidth - on.offsetWidth) / 2;
    }
  }, [path]);
  return (
    <nav id="site-nav" aria-label="Main" ref={navRef}>
      <Glide active=".on" />
      {LINKS.map(([href, label, also]) => {
        const on = path.startsWith(href) || also.some((a) => path.startsWith(a));
        return (
        <Link prefetch={false} key={href} href={href} title={PURPOSE[href]}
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
