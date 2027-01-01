"use client";
import { useState } from "react";
import WatchButton from "./WatchButton";
import { toast } from "../../lib/toast";
import { papersToBibtex, type PaperLike } from "../../lib/exports";
import { canonicalPageUrl } from "./CiteExport";

async function copy(text: string): Promise<boolean> {
  try { await navigator.clipboard.writeText(text); return true; } catch { return false; }
}

/** Watch (primary), Cite (copies BibTeX), Share (copies the link), Print as a brief. Browser-only. */
export default function RecordActions({ qid, title, papers }: { qid: string; title: string; papers: PaperLike[] }) {
  const [msg, setMsg] = useState("");
  const say = (m: string) => { setMsg(m); toast(m); setTimeout(() => setMsg(""), 3500); };
  return (
    <div className="rec-actions">
      <WatchButton qid={qid} />
      <button type="button" className="btn" data-act="exported" onClick={async () => { toast("Copied BibTeX"); if (!(await copy(papersToBibtex(papers)))) toast("Your browser blocked copying. Use the download buttons under Cite this page.", "warn"); }}>
        <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M7 7h4v4H9v2H7zm8 0h4v4h-2v2h-2z" /></svg>Cite
      </button>
      <button type="button" className="btn" data-act="shared" onClick={async () => {
        const url = canonicalPageUrl() || window.location.href;
        const nav = navigator as Navigator & { share?: (d: { title: string; url: string }) => Promise<void> };
        if (nav.share) { try { await nav.share({ title, url }); return; } catch { /* cancelled: fall through to copy */ } }
        toast("Link copied. The share card is attached when the link is pasted.");
        if (!(await copy(url))) toast(`Copy this link: ${url}`, "warn");
      }}>
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M12 15V3m0 0L8 7m4-4 4 4M5 12v7h14v-7" /></svg>Share
      </button>
      <button type="button" className="btn" data-act="exported" onClick={() => { toast("Opening the print dialog"); setTimeout(() => window.print(), 60); }}>
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M6 9V3h12v6M6 18H4v-7h16v7h-2M7 14h10v7H7z" /></svg>Print<span className="act-long"> as a brief</span>
      </button>
      <span className="small muted" role="status" aria-live="polite">{msg}</span>
    </div>
  );
}
