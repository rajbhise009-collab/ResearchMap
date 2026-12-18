// The application's sidebar in miniature, beside the real record preview on the landing page. The record is shown where
// it lives in the application (Questions is lit), and each icon is a working link to its section.
import Link from "next/link";
import { RESEARCH } from "./navItems";

const SHORT: Record<string, string> = { "/overview/": "Overview", "/library/": "Libraries", "/explore/": "Explore", "/questions/": "Questions", "/papers/": "Papers" };

export default function MiniRail({ on = "/questions/" }: { on?: string }) {
  return (
    <nav className="mini-rail" aria-label="Sections of the application">
      {RESEARCH.filter((it) => SHORT[it.href]).map((it) => (
        <Link prefetch={false} key={it.href} href={it.href} className={it.href === on ? "mini-link on" : "mini-link"} aria-current={it.href === on ? "true" : undefined}>
          <span className="side-ic">{it.icon}</span><span className="mini-tx">{SHORT[it.href]}</span>
        </Link>
      ))}
    </nav>
  );
}
