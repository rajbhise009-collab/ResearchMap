// How an open question was found, drawn from its own record: the paper that raised it, every later paper in the library by
// year (dots), and the question still open at the end. Server-rendered, no script. The dots are the library's
// papers; which of them are the closely related ones is not in the data, so none is singled out.
import type { CSSProperties } from "react";
import Link from "next/link";
import type { GapTraceData } from "../../lib/survey";
import { cleanTitle } from "../../lib/text";

const ROWS = 14;   // the tallest column, so the drawing keeps its height however many papers a library holds

/** Dots side by side in a year, and papers per dot: wider columns first (as far as the number of years leaves room), then dots that stand for several papers. */
function dotScale(years: GapTraceData["years"]): { perRow: number; per: number } {
  const most = Math.max(...years.map((y) => y.n));
  const widest = years.length <= 4 ? 8 : years.length <= 8 ? 5 : years.length <= 16 ? 3 : 2;
  const per = [1, 2, 5, 10, 20, 50, 100].find((k) => Math.ceil(most / k) <= widest * ROWS) ?? Math.ceil(most / (widest * ROWS));
  return { per, perRow: Math.min(widest, Math.max(3, Math.ceil(Math.ceil(most / per) / ROWS))) };
}

export default function GapTrace({ t, sourceLink = true }: { t: GapTraceData; sourceLink?: boolean }) {
  const last = t.years[t.years.length - 1].year;
  const ticks = t.years.length <= 4;   // few enough years to name each one under its dots, where the card is wide enough (CSS)
  const { perRow, per } = dotScale(t.years);
  const lib = `?lib=${encodeURIComponent(t.lib.slug)}`;
  const title = cleanTitle(t.source.title) || t.source.wid;
  return (
    <div className="gtrace" data-years={ticks ? t.years.length : undefined}>
      <p className="gt-source"><span className="mono">{t.year}</span>{" "}
        <span>Raised in {sourceLink
          ? <Link prefetch={false} href={`/paper/${t.source.wid}/${lib}`} data-from-paper="">{title}</Link>
          : <span data-from-paper="">{title}</span>}</span></p>
      <div className="gt-plot" role="img" style={{ "--n": t.years.length, "--w": perRow } as CSSProperties}
           aria-label={`A timeline from ${t.year} to ${last}: ${t.later} later papers in this library, ${t.near} of them on closely related topics. None was found to take the question up.`}>
        <span className="gt-start" />
        {t.years.map(({ year, n }, i) => {
          const rows = Math.floor(Math.ceil(n / per) / perRow), rest = Math.ceil(n / per) % perRow;
          return (
            <span className="gt-year" key={year} style={{ "--i": i } as CSSProperties}>
              {rest > 0 && <span className="gt-dots" style={{ "--c": rest, "--r": 1 } as CSSProperties} />}
              {rows > 0 && <span className="gt-dots" style={{ "--c": perRow, "--r": rows } as CSSProperties} />}
              {ticks && <span className="gt-tick mono" aria-hidden="true">{year}</span>}
            </span>
          );
        })}
        <span className="gt-end" />
        <span className="gt-line" />
      </div>
      <p className="gt-axis mono" aria-hidden="true"><span>{t.year}</span><span><span className={ticks ? "gt-last" : undefined}>{last}, </span>still open</span></p>
      <dl className="gt-facts">
        <div><dt>later papers in this library, {per === 1 ? "one dot each" : `up to ${per} to a dot`}</dt><dd className="mono">{t.later}</dd></div>
        <div><dt>on closely related topics</dt><dd className="mono">{t.near}</dd></div>
        {t.compared != null && <div><dt>closest ones, compared with it</dt><dd className="mono">{t.compared}</dd></div>}
        <div className="gt-zero"><dt>found to take it up</dt><dd className="mono">0</dd></div>
      </dl>
      <p className="gt-scope small">Checked only within this library&rsquo;s {t.lib.n_papers} papers. Someone outside them may have answered it.</p>
    </div>
  );
}
