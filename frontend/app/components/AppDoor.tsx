// The way into the application from the landing page: the sidebar's own sections, laid out in a row with the same
// icons, names and hover, so what a reader picks here is what they find highlighted on the left once inside.
import Link from "next/link";
import { RESEARCH } from "./navItems";

export default function AppDoor({ counts }: { counts: Record<string, string> }) {
  return (
    <nav className="app-door" aria-label="Inside ResearchMap">
      <p className="door-k"><span className="door-dot" aria-hidden="true" />Inside ResearchMap</p>
      <ul className="door-list">
        {RESEARCH.filter((it) => it.href !== "/saved/").map((it, i) => (
          <li key={it.href} style={{ ["--i" as string]: i }}>
            <Link prefetch={false} href={it.href} className="door-link" data-track={`door-${it.label.toLowerCase().replace(/\s+/g, "-")}`}>
              <span className="side-ic door-ic">{it.icon}</span>
              <span className="door-tx"><strong>{it.label}</strong><span>{it.what}</span></span>
              {counts[it.href] && <span className="door-n mono">{counts[it.href]}</span>}
              <svg className="door-arrow" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6" /></svg>
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
