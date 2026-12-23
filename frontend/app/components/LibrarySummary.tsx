"use client";
// One library's numbers, said once: a compact visible line, and the detail
// behind an accessible "How this library was built" toggle. Shared by the
// home card and the /gaps header so the wording is identical everywhere.
// Numbers come from site-facts.json (backend/app/api/site_facts.py).
import { useId, useState } from "react";
import type { SiteFactsLibrary } from "../../lib/types";
import { shortDate } from "./StatusChange";
import { waitingLine, waitingPairs } from "../../lib/pairTitle";
import { KINDS, KIND_OF_SCORER, KIND_ORDER, kindCount } from "../../lib/kinds";

const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`;

export default function LibrarySummary({ fact }: { fact: SiteFactsLibrary }) {
  const [open, setOpen] = useState(false);
  const panel = useId();
  const zero = fact.results.some((r) => KIND_OF_SCORER[r.type] === "real" && r.count === 0);
  const waiting = waitingPairs(fact);
  return (
    <div className="lib-summary">
      <p className="lib-summary-line">
        {plural(fact.papers, "paper", "papers")} · {plural(fact.results_total, "result", "results")}
      </p>
      {fact.results_total === 0 && (
        <p className="lib-summary-zero small">
          No results yet: none were found among the papers read, which is not the same as none
          existing.
        </p>
      )}
      {zero && waiting > 0 && (
        <p className="lib-summary-zero small">{KINDS.real.many}: {waitingLine(waiting)}.</p>
      )}
      {zero && waiting === 0 && (
        <p className="lib-summary-zero small">
          {KINDS.real.many}: none found{fact.disagreement_check?.classified
            ? <> among the {fact.disagreement_check.classified.toLocaleString("en")} closely matched claim pairs checked</> : null}.
          That is not the same as none existing.
        </p>
      )}
      <button type="button" className="text-btn lib-summary-toggle" aria-expanded={open}
              aria-controls={panel} onClick={() => setOpen((v) => !v)}>
        How this library was built <span aria-hidden>{open ? "▴" : "▾"}</span>
      </button>
      <div id={panel} className="lib-summary-panel" hidden={!open}>
        <ul>
          <li>Read in full: {fact.full_text} of {fact.papers}.</li>
          <li>Claims extracted from: {fact.claims_read != null ? `${fact.claims_read} of ${fact.papers}` : "no count recorded"}.</li>
          {KIND_ORDER.map((key) => {
            const r = fact.results.find((x) => KIND_OF_SCORER[x.type] === key);
            if (!r) return null;
            return (
              <li key={key}>
                {r.count === null ? (
                  <>{KINDS[key].many}: {r.note}.</>
                ) : (
                  <>{kindCount(r.count, key)}{r.note ? <> — {r.note}.</> : "."}</>
                )}
              </li>
            );
          })}
          {fact.check_line && <li>{fact.check_line}</li>}
          <li>{fact.not_run}</li>
          <li>{fact.built ? `Library built ${shortDate(fact.built)}.` : "Date not recorded."}</li>
        </ul>
      </div>
    </div>
  );
}
