"use client";
// Sticky in-page nav. Highlights the section being read (lib/scrollSpy.ts).
import { useScrollSpy } from "../../../lib/scrollSpy";

export default function GapSidebar({ sections }: { sections: [string, string][] }) {
  const active = useScrollSpy(sections.map(([id]) => id)) ?? sections[0]?.[0];
  return (
    <nav className="detail-sidebar" aria-label="On this page">
      <div className="kicker">On this page</div>
      <ol>
        {sections.map(([id, label]) => (
          <li key={id}>
            <a href={`#${id}`} className={active === id ? "on" : undefined}>
              {label}
            </a>
          </li>
        ))}
      </ol>
    </nav>
  );
}
