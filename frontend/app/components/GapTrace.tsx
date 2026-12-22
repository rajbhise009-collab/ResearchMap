// How an open question was found, drawn from its own record: the paper that raised it, every later paper in the library by
// year (one dot each), and the question still open at the end. Server-rendered, no script. The dots are the library's
// papers; which of them are the closely related ones is not in the data, so none is singled out.
import type { CSSProperties } from "react";
import Link from "next/link";
import type { GapTraceData } from "../../lib/survey";
import { cleanTitle } from "../../lib/text";

const PER_ROW = 3;   // dots side by side in one year

export default function GapTrace({ t, sourceLink = true }: { t: GapTraceData; sourceLink?: boolean }) {
  const last = t.years[t.years.length - 1].year;
  const ticks = t.years.length <= 4;   // few enough years to name each one under its dots
  const lib = `?lib=${encodeURIComponent(t.lib.slug)}`;
  const title = cleanTitle(t.source.title) || t.source.wid;
  return (
    <div className="gtrace">
      <p className="gt-source"><span className="mono">{t.year}</span>{" "}
        <span>Raised in {sourceLink
          ? <Link prefetch={false} href={`/paper/${t.source.wid}/${lib}`} data-from-paper="">{title}</Link>
          : <span data-from-paper="">{title}</span>}</span></p>
      <div className="gt-plot" role="img" style={{ "--n": t.years.length } as CSSProperties}
           aria-label={`A timeline from ${t.year} to ${last}: ${t.later} later papers in this library, ${t.near} of them on closely related topics. None was found to take the question up.`}>
        <span className="gt-start" />
        {t.years.map(({ year, n }, i) => {
          const rows = Math.floor(n / PER_ROW), rest = n % PER_ROW;
          return (
            <span className="gt-year" key={year} style={{ "--i": i } as CSSProperties}>
              {rest > 0 && <span className="gt-dots" style={{ "--c": rest, "--r": 1 } as CSSProperties} />}
              {rows > 0 && <span className="gt-dots" style={{ "--c": PER_ROW, "--r": rows } as CSSProperties} />}
              {ticks && <span className="gt-tick mono" aria-hidden="true">{year}</span>}
            </span>
          );
        })}
        <span className="gt-end" />
        <span className="gt-line" />
      </div>
      <p className="gt-axis mono" aria-hidden="true"><span>{t.year}</span><span><span className={ticks ? "gt-last" : undefined}>{last}, </span>still open</span></p>
      <dl className="gt-facts">
        <div><dt>later papers in this library, one dot each</dt><dd className="mono">{t.later}</dd></div>
        <div><dt>on closely related topics</dt><dd className="mono">{t.near}</dd></div>
        <div className="gt-zero"><dt>found to take it up</dt><dd className="mono">0</dd></div>
      </dl>
    </div>
  );
}
