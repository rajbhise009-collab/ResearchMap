"use client";
// No dead ends: every inner page ends with a clear next step. Record, paper and topic pages have their own, closer to the page, and Overview is itself the list of next steps.
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

export default function NextSteps() {
  const path = usePathname() || "/";
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);
  if (!mounted || path === "/" || path.startsWith("/overview") || path.startsWith("/q/") || path.startsWith("/paper/") || /^\/topics\/./.test(path) || path.startsWith("/404")) return null;
  const steps: Array<[string, string, string]> = [
    ["/", "Search a question", "Check whether your question is still open in a library."],
    ["/library/", "Browse the libraries", "Each library drawn as a map of its papers."],
    ["/questions/", "Every question we track", "With its status and dated history."],
    ["/accuracy/", "What has been measured", "Every figure, starting with what is not yet validated."],
  ];
  return (
    <aside className="next-steps" aria-label="Where next">
      <h2 className="next-h">Where next</h2>
      <ul>
        {steps.filter(([h]) => !(h !== "/" && path.startsWith(h))).map(([href, t, d]) => (
          <li key={href}><Link prefetch={false} href={href}><strong>{t}</strong><span>{d}</span></Link></li>
        ))}
      </ul>
    </aside>
  );
}
