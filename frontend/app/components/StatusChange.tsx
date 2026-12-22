// "Retire, never remove" (backend/app/api/retirement.py): a result or paper
// that left its library keeps its page, with this dated status line at the
// top, the reason, and links to the papers that caused the change. Rendered
// at build time, so it is in the page's HTML without JavaScript.
import Link from "next/link";

export interface StatusChangeRecord {
  date: string;
  status: string;
  reason: string;
  cause_paper_ids?: string[];
}

const MONTHS = ["January", "February", "March", "April", "May", "June", "July",
                "August", "September", "October", "November", "December"];

/** 2026-12-07 -> 7 December 2026 (no locale: the same on every machine). */
export function longDate(iso: string): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso);
  return m ? `${Number(m[3])} ${MONTHS[Number(m[2]) - 1]} ${m[1]}` : iso;
}

/** 2026-12-07 -> 7 Dec 2026 (tight UI: lists, tables, meta lines). */
export function shortDate(iso: string | null | undefined): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso ?? "");
  return m ? `${Number(m[3])} ${MONTHS[Number(m[2]) - 1].slice(0, 3)} ${m[1]}` : (iso || "unknown date");
}

export function statusLine(s: StatusChangeRecord): string {
  return `Status changed on ${longDate(s.date)}: ${s.status}`;
}

export default function StatusChange({ change, what }: {
  change: StatusChangeRecord; what: "result" | "paper";
}) {
  const papers = (change.cause_paper_ids || []).map((p) => p.split(":").pop() as string);
  return (
    <div className="status-change not-advice" role="status" data-status={change.status}>
      <p><strong>{statusLine(change)}</strong></p>
      <p>{change.reason}</p>
      {papers.length > 0 && (
        <p className="small">
          {papers.length === 1 ? "The paper behind this change: " : "The papers behind this change: "}
          {papers.map((w, i) => (
            <span key={w}>{i > 0 && ", "}<Link prefetch={false} href={`/paper/${w}/`}>{w}</Link></span>
          ))}
        </p>
      )}
      <p className="small muted">
        {what === "result"
          ? "It is no longer in this library's list of results or its counts. This page stays, as it was, below."
          : "It is no longer counted in this library. This page stays, as it was, below."}
      </p>
    </div>
  );
}
