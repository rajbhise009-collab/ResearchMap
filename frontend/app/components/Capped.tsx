"use client";
// Progressive disclosure for very long lists (Questions, a library's results): the first 20 rows (10 for tall cards) show, then one
// button shows the rest. Every row is still in the page's HTML (only hidden by CSS), and without JavaScript nothing is
// hidden at all. A new filter or search shows its first 20 again.
import { useEffect, useState, type ReactNode } from "react";

export default function Capped({ total, resetKey, noun, children, cap = 20 }: {
  total: number; resetKey: string; noun: [string, string]; children: ReactNode; cap?: 10 | 20;
}) {
  const CAP = cap;
  const [ready, setReady] = useState(false);
  const [all, setAll] = useState(false);
  useEffect(() => setReady(true), []);
  useEffect(() => setAll(false), [resetKey]);
  const capped = ready && !all && total > CAP;
  return (
    <div className={`capped capped-${CAP}`} data-capped={capped || undefined} data-expanded={all || undefined}>
      {children}
      {ready && total > CAP && (
        <p className="capped-more">
          {all ? (
            <button type="button" className="btn btn-quiet" onClick={() => setAll(false)}>Show the first {CAP} only</button>
          ) : (
            <button type="button" className="btn" onClick={() => setAll(true)}>
              Show all {total.toLocaleString("en")} {total === 1 ? noun[0] : noun[1]} <span className="muted">({(total - CAP).toLocaleString("en")} more)</span>
            </button>
          )}
        </p>
      )}
    </div>
  );
}
