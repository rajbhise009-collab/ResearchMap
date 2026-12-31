// The application's sections, named and drawn once. The sidebar (AppFrame.tsx), the landing page's way in
// (AppDoor.tsx) and the overview use these same icons and words, so a reader who saw them on the landing page
// recognises them inside. Server-safe: no state.
import type { ReactNode } from "react";

export type NavItem = { href: string; label: string; also: string[]; icon: ReactNode; what: string };
export const icon = (d: string, size = 18) => <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
  strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={d} /></svg>;
export const P = {
  home: "M3 11l9-7 9 7M5 9.5V20h5v-6h4v6h5V9.5",
  overview: "M4 13h6V4H4zM14 20h6v-9h-6zM14 4h6v4h-6zM4 20h6v-3H4z",
  libraries: "M5 4v16M10 4v16M15 5l4 14.5M3 20h18",
  explore: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM17.5 14v7M14 17.5h7",
  questions: "M9.1 9a3 3 0 1 1 4.2 2.7c-.8.4-1.3 1.1-1.3 2V15M12 18.5h.01M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20z",
  papers: "M14 3H6a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8zM14 3v5h5M8.5 13h7M8.5 17h5",
  saved: "M6 3h12v18l-6-4-6 4z",
  method: "M4 6h16M4 12h10M4 18h7M17 15l2 2 3-4",
  accuracy: "M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6zM9 12l2 2 4-4",
  more: "M5 12h.01M12 12h.01M19 12h.01",
  brief: "M14 3H6a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8zM14 3v5h5M9 14.5l2 2 4-4.5",
};
export const RESEARCH: NavItem[] = [
  { href: "/overview/", label: "Overview", also: [], icon: icon(P.overview), what: "Start here: your libraries and what changed" },
  { href: "/library/", label: "Libraries", also: ["/gaps/"], icon: icon(P.libraries), what: "Search one field's papers" },
  { href: "/explore/", label: "Explore evidence", also: ["/matrix/"], icon: icon(P.explore), what: "See what each library covers" },
  { href: "/questions/", label: "Questions", also: ["/q/", "/gap/"], icon: icon(P.questions), what: "Every open question and disagreement" },
  { href: "/papers/", label: "Papers", also: ["/paper/"], icon: icon(P.papers), what: "Every paper, and what was read" },
  { href: "/saved/", label: "Saved", also: [], icon: icon(P.saved), what: "What you kept on this device" },
];
export const TRUST: NavItem[] = [
  { href: "/method/", label: "Methodology", also: [], icon: icon(P.method), what: "How results are made" },
  { href: "/accuracy/", label: "Accuracy", also: ["/findings/"], icon: icon(P.accuracy), what: "What has been measured" },
];
export const MORE: Array<[string, string]> = [["/briefs/", "Proposal check"], ["/topics/", "Topics"], ["/documentation/", "Documentation"], ["/about/", "About"], ["/contact/", "Contact"], ["/updates/", "Email updates"]];
