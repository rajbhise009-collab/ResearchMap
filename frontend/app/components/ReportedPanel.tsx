// "What this paper reports": design, datasets, conditions and counts as extracted, each row marked in words and a
// shape as Reported (something was extracted), Not reported (nothing was) — and one standing line that none of it
// has been checked by hand: Not yet verified. Server-safe: no state, no data of its own.
import { Glyph } from "./Glyph";
import type { PaperDetail } from "../../lib/types";

type Row = { label: string; values: string[]; note?: string };

function rows(p: PaperDetail): Row[] {
  const uniq = (xs: (string | null | undefined)[]) => [...new Set(xs.map((x) => (x ?? "").trim()).filter(Boolean))];
  return [
    { label: "Study design and methods", values: uniq(p.methodologies.map((m) => m.name)) },
    { label: "Datasets named", values: uniq(p.methodologies.flatMap((m) => m.datasets ?? [])) },
    { label: "Conditions", values: uniq(p.methodologies.flatMap((m) => (Array.isArray(m.conditions) ? m.conditions : [m.conditions as unknown as string]))) },
    { label: "Findings extracted", values: p.claims.length ? [`${p.claims.length}`] : [] },
    { label: "Limitations the authors state", values: p.limitations.length ? [`${p.limitations.length}`] : [] },
    { label: "Future work the authors name", values: p.future_work.length ? [`${p.future_work.length}`] : [] },
  ];
}

export default function ReportedPanel({ p }: { p: PaperDetail }) {
  const list = rows(p);
  return (
    <section id="reported" className="block reported" aria-labelledby="reported-h">
      <h2 id="reported-h">What this paper reports</h2>
      <p className="muted small">
        Read from {p.abstract_only ? "the summary (abstract) only" : "the full text"}. A row says <em>Reported</em> when something was
        extracted and <em>Not reported</em> when nothing was; it does not say the paper never mentions it.
      </p>
      <dl className="reported-list">
        {list.map((r) => (
          <div className="reported-row" key={r.label}>
            <dt>{r.label}</dt>
            <dd>
              {r.values.length
                ? <><span className="status"><Glyph shape="dot" /> Reported</span>{" "}
                    {r.values.length === 1 && /^\d+$/.test(r.values[0])
                      ? <span className="tnum mono">{r.values[0]}</span> : <span>{r.values.join("; ")}</span>}</>
                : <span className="status status-none"><Glyph shape="dash" /> Not reported</span>}
            </dd>
          </div>
        ))}
      </dl>
      <p className="reported-verify small"><span className="status"><Glyph shape="circle-dash" /> Not yet verified</span>{" "}
        These rows were extracted by a language model. Nobody has checked them against the paper by hand.</p>
    </section>
  );
}
