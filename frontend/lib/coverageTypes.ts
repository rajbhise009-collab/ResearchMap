// The coverage map's shapes and label helper, with no server imports, so the browser code can use them (lib/coverage.ts reads the files).
export interface CovPaper { wid: string; title: string; year: number | null }
export interface CovLibrary {
  slug: string; name: string; papers: number; fullText: number; abstractOnly: number;
  kinds: { open: number; real: number; limit: number; method: number };
  flagged: number;                         // disagreements flagged by code but not yet checked (not counted as likely disagreements)
  limits: Record<string, CovPaper[]>;     // limitation category -> the papers that report it
}
export interface Coverage { libraries: CovLibrary[]; categories: string[]; totals: { papers: number; shared: number; fullText: number } }   // papers: different papers; shared: listed in a second library as well

/** "small-sample-size" -> "Small sample size" */
export const catLabel = (c: string) => { const s = c.replace(/[-_]+/g, " ").trim(); return s.charAt(0).toUpperCase() + s.slice(1); };
