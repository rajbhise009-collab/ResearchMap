// "You are here": the one list of sections, used by the crumbs people see (components/Crumbs.tsx) and by the crumbs written
// for search engines (components/CrumbsLd.tsx), so the two always say the same.
import { cleanTitle } from "./text";

export const SECTIONS: Record<string, [string, string]> = {
  library: ["Libraries", "/library/"], gaps: ["Libraries", "/library/"], matrix: ["Explore evidence", "/explore/"],
  explore: ["Explore evidence", "/explore/"], overview: ["Overview", "/overview/"], documentation: ["Documentation", "/documentation/"], saved: ["Saved", "/saved/"],
  questions: ["Questions", "/questions/"], gap: ["Questions", "/questions/"],
  papers: ["Papers", "/papers/"], paper: ["Papers", "/papers/"],
  briefs: ["Idea check", "/briefs/"], accuracy: ["Accuracy", "/accuracy/"], findings: ["Accuracy", "/accuracy/"],
  method: ["Methodology", "/method/"], about: ["About", "/about/"], privacy: ["Privacy", "/privacy/"],
  terms: ["Terms", "/terms/"], contact: ["Contact", "/contact/"], check: ["Check a record", "/check/"],
  updates: ["Email updates", "/updates/"], topics: ["Topics", "/topics/"], dataset: ["Data file", "/dataset/"], debate: ["For debates", "/debate/"],
};
export const LEAF: Record<string, string> = { gaps: "Everything we found", matrix: "Evidence matrix", gap: "Result", paper: "Paper", findings: "Finding" };

/** The last crumb: the page's own heading, at most 70 characters. */
export const crumbLeaf = (heading: string) => cleanTitle(heading).slice(0, 70);
