"use client";
// Cite / export controls for a gap or paper page. Client-side only —
// works on the static export without a backend.
//
// - "Copy BibTeX" / "Download .bib" / "Download .ris" for the paper(s) behind this page.
// - "Download .csv" for a gap's evidence (paper metadata + short
//   extracted claim/limitation/future-work text + verdict).
// - "How to cite this page" line — ResearchMap analysis-tool citation
//   with URL + access date, states the output has not been validated.

import CopyState from "./CopyState";
import { toast } from "../../lib/toast";
import { useEffect, useState } from "react";
import {
  PaperLike, papersToBibtex, paperToBibtex, papersToRis, papersToMarkdown, citeKey, dedupeCiteKeys,
  toCsv, downloadText,
} from "../../lib/exports";
import { absUrl, site } from "../../lib/site";
import { bareDoi } from "../../lib/doi";

async function copy(text: string): Promise<boolean> {
  try {
    if (navigator.clipboard) {
      await navigator.clipboard.writeText(text);
      return true;
    }
  } catch {}
  return false;
}

interface EvidenceRow {
  paper_id: string;
  title: string | null;
  year: number | null;
  doi: string | null;
  short_text: string;
  verdict?: string;
}

export function BibtexButtons({ papers, filename, heading }: {
  papers: PaperLike[]; filename: string;
  /** heading for "Copy as Markdown" (e.g. the page's title) */
  heading?: string;
}) {
  const [copied, setCopied] = useState<"ok" | "blocked" | null>(null);
  const [mdCopied, setMdCopied] = useState<"ok" | "blocked" | null>(null);
  if (papers.length === 0) return null;
  const bib = papersToBibtex(papers);
  return (
    <div className="cite-actions">
      <button
        type="button"
        className="cite-btn" data-act="exported"
        onClick={async () => {
          toast("Copied BibTeX");
          const ok = await copy(bib);
          setCopied(ok ? "ok" : "blocked");
          setTimeout(() => setCopied(null), 2400);
        }}
      >
        <CopyState done={copied === "ok"} /> {copied === "ok" ? "Copied BibTeX" : "Cite"}
      </button>
      <button
        type="button"
        className="cite-btn" data-act="exported"
        onClick={() => { toast("Downloading the .bib file"); downloadText(filename, "application/x-bibtex", bib); }}
      >
        Download .bib
      </button>
      <button
        type="button"
        className="cite-btn" data-act="exported"
        onClick={() => downloadText(filename.replace(/\.bib$/, "") + ".ris",
                                    "application/x-research-info-systems", papersToRis(papers))}
      >
        Download .ris
      </button>
      <button
        type="button"
        className="cite-btn" data-act="exported"
        onClick={async () => {
          toast("Copied as Markdown");
          const ok = await copy(papersToMarkdown(papers, heading, canonicalPageUrl() || undefined));
          setMdCopied(ok ? "ok" : "blocked");
          setTimeout(() => setMdCopied(null), 2400);
        }}
      >
        <CopyState done={mdCopied === "ok"} /> {mdCopied === "ok" ? "Copied Markdown" : "Copy as Markdown"}
      </button>
      <span className="small muted" role="status" aria-live="polite">
        {copied === "blocked" ? "Your browser blocked copying. Use “Download .bib” instead."
          : mdCopied === "blocked" ? "Your browser blocked copying. Use “Download .ris” instead." : ""}
      </span>
    </div>
  );
}

export function CsvDownload({ headers, rows, filename }: {
  headers: string[]; rows: Array<Array<unknown>>; filename: string;
}) {
  if (rows.length === 0) return null;
  return (
    <button
      type="button"
      className="cite-btn" data-act="exported"
      onClick={() => downloadText(filename, "text/csv", toCsv(headers, rows))}
    >
      Download .csv
    </button>
  );
}

/** Canonical, shareable URL of the current page: the configured site URL
 *  (never the preview host), the path, and ?lib=<active library> when the
 *  page is library-scoped. */
export function canonicalPageUrl(): string {
  if (typeof window === "undefined") return "";
  const base = (process.env.NEXT_PUBLIC_BASE_PATH || "").replace(/\/$/, "");
  let path = window.location.pathname;
  if (base && path.startsWith(base)) path = path.slice(base.length) || "/";
  const lib = new URLSearchParams(window.location.search).get("lib");
  return absUrl(path, lib);
}

/** "How to cite THIS page" — the site as an analysis tool + canonical URL +
 *  date. Always states the output has not been validated. */
export function HowToCite({ pageName, note, open }: {
  pageName: string;
  note?: string;
  /** show the citation at once, under a heading of its own */
  open?: boolean;
}) {
  const [url, setUrl] = useState("");
  const [status, setStatus] = useState("");
  const BLOCKED = "Your browser blocked copying. Select the text above and copy it by hand.";
  const flash = (m: string) => { setStatus(m); setTimeout(() => setStatus(""), 4000); };
  // Set in the browser: a date built into the page differs from the reader's date from the next day on.
  const [today, setToday] = useState("");
  useEffect(() => { setUrl(canonicalPageUrl()); setToday(new Date().toISOString().slice(0, 10)); }, []);
  const cite =
    `${site.siteName}. "${pageName}${/[.?!]$/.test(pageName) ? "" : "."}" Literature-analysis tool. ` +
    `Retrieved ${today} from ${url}. ` +
    `Its output has not been independently validated and should not be ` +
    `cited as a primary research finding.`;
  return (
    <div className="how-to-cite">
      <details open={open}>
        <summary>How to cite this page</summary>
        <p className="small">{cite}</p>
        {note && <p className="small muted">{note}</p>}
        <button
          type="button"
          className="cite-btn" data-act="exported"
          onClick={async () => { flash((await copy(cite)) ? "Citation copied." : BLOCKED); }}
        >
          Cite
        </button>{" "}
        <button
          type="button"
          className="cite-btn" data-act="exported"
          onClick={async () => { flash((await copy(canonicalPageUrl())) ? "Link copied." : BLOCKED); }}
        >
          Share
        </button>
        <p className="small muted" role="status" aria-live="polite">{status}</p>
      </details>
    </div>
  );
}

export function GapExport({
  gapSlug, contradictionExplanation, verdict, papers,
}: {
  gapSlug: string;
  contradictionExplanation?: string;
  verdict?: string;
  papers: Array<{
    paper_id?: string; title?: string | null;
    year?: number | null; doi?: string | null; venue?: string | null;
    authors?: string[] | null; short_text?: string;
  }>;
}) {
  const bibPapers = papers.map((p) => ({
    paper_id: p.paper_id, title: p.title, year: p.year,
    doi: p.doi, venue: p.venue, authors: p.authors ?? undefined,
  } as PaperLike));
  const csvHeaders = [
    "paper_id", "title", "year", "doi", "short_text", "verdict",
  ];
  const csvRows = papers.map((p) => [
    p.paper_id ?? "", p.title ?? "", p.year ?? "",
    bareDoi(p.doi) ?? "", p.short_text ?? "", verdict ?? "",
  ]);
  return (
    <section className="block cite-block">
      <h2>Cite this gap</h2>
      <p className="block-lede">
        Export the papers behind this gap as BibTeX, or the evidence table
        as CSV. Files are generated in your browser — no server round-trip.
      </p>
      <div className="cite-row">
        <BibtexButtons papers={bibPapers} filename={`${gapSlug}.bib`} heading={`Papers behind ${gapSlug}`} />
        <CsvDownload headers={csvHeaders} rows={csvRows}
                     filename={`${gapSlug}-evidence.csv`} />
      </div>
      <HowToCite
        pageName={contradictionExplanation
          ? `Flagged contradiction: ${contradictionExplanation.slice(0, 80)}`
          : `Gap ${gapSlug}`}
        note="Possible disagreements are flagged by code. The AI check result was made during the build, not by a person or an expert."
      />
    </section>
  );
}

export function PaperExport({ paper }: { paper: PaperLike }) {
  const key = citeKey(paper);
  const bib = paperToBibtex(paper, key);
  return (
    <section className="block cite-block">
      <h2>Cite this paper</h2>
      <p className="block-lede">
        Single-entry BibTeX below. Cite key <code>{key}</code>.
      </p>
      <pre className="bib-preview" tabIndex={0} aria-label="BibTeX preview"><code>{bib}</code></pre>
      <BibtexButtons papers={[paper]} filename={`${key}.bib`} />
      <HowToCite pageName={paper.title || (paper.wid ?? "paper")} />
    </section>
  );
}
