"use client";
// "You are here" on every inner page: Home > section > page. The record page draws its own; the home page needs none.
import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";

const SECTIONS: Record<string, [string, string]> = {
  library: ["Libraries", "/library/"], gaps: ["Libraries", "/library/"], matrix: ["Explore evidence", "/explore/"],
  explore: ["Explore evidence", "/explore/"], overview: ["Overview", "/overview/"], documentation: ["Documentation", "/documentation/"], saved: ["Saved", "/saved/"],
  questions: ["Questions", "/questions/"], gap: ["Questions", "/questions/"],
  papers: ["Papers", "/papers/"], paper: ["Papers", "/papers/"],
  briefs: ["Proposal check", "/briefs/"], accuracy: ["Accuracy", "/accuracy/"], findings: ["Accuracy", "/accuracy/"],
  method: ["Methodology", "/method/"], about: ["About", "/about/"], privacy: ["Privacy", "/privacy/"],
  terms: ["Terms", "/terms/"], contact: ["Contact", "/contact/"], check: ["Check a record", "/check/"],
  updates: ["Email updates", "/updates/"],
};
const LEAF: Record<string, string> = { gaps: "Everything we found", matrix: "Evidence matrix", gap: "Result", paper: "Paper", findings: "Finding" };

export default function Crumbs() {
  const path = usePathname() || "/";
  const [title, setTitle] = useState("");
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);
  const seg = path.split("/").filter(Boolean);
  useEffect(() => {
    const h = document.querySelector("main h1");
    setTitle(h ? (h.textContent || "").trim().slice(0, 70) : "");
  }, [path]);
  // The slot is the same on the server and in the browser (so hydration always agrees, even on a 404 whose address the
  // server never saw); it keeps its height so filling it in never moves the page. CSS hides it on the home page, the
  // record page (which draws its own) and the 404 page.
  if (!mounted || !seg.length || seg[0] === "q" || !SECTIONS[seg[0]]) return <div className="crumbs-slot" aria-hidden="true" />;
  const [label, href] = SECTIONS[seg[0]];
  const leaf = seg.length > 1 || LEAF[seg[0]] ? (title || LEAF[seg[0]] || label) : null;
  return (
    <div className="crumbs-slot"><nav className="crumbs crumbs-global" aria-label="Breadcrumb">
      <Link prefetch={false} href="/">Home</Link><span aria-hidden="true">›</span>
      {leaf && leaf !== label ? <><Link prefetch={false} href={href}>{label}</Link><span aria-hidden="true">›</span><span aria-current="page">{leaf}</span></>
                               : <span aria-current="page">{label}</span>}
    </nav></div>
  );
}
