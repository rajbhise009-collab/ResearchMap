// Effect sizes for the two papers of a disagreement: a plain side-by-side table and a dot-and-interval chart, each value
// linked to the sentence it was read from. No pooled estimate, no meta-analysis, no verdict. Server component.
import type { EffectPair, EffectRecord, EffectField } from "../../lib/effects";
import "./effects.css";

const RATIOS = ["risk ratio", "hazard ratio", "odds ratio"];
const ROWS: Array<[string, string]> = [["effect_measure", "Measure"], ["effect_value", "Estimate"], ["ci", "Confidence interval"],
  ["standard_error", "Standard error"], ["n", "n (people or units analysed)"], ["direction", "Direction reported"]];

const num = (f: EffectField | undefined) => (f && f.status !== "not reported" && typeof f.value === "number" ? (f.value as number) : null);
const ciOf = (r: EffectRecord | null): [number, number] | null => {
  const f = r?.fields.ci;
  return f && f.status !== "not reported" && Array.isArray(f.value) && f.value.length === 2 ? [Number(f.value[0]), Number(f.value[1])] : null;
};

function cell(r: EffectRecord | null, key: string, side: string) {
  const f = r?.fields[key];
  if (!r || !f || f.status === "not reported") return <span className="muted">Not reported</span>;
  let shown: string;
  if (key === "ci" && Array.isArray(f.value)) {
    const lvl = r.fields.ci_level;
    const lv = lvl && lvl.status !== "not reported" ? ` (${lvl.value}%)` : "";
    shown = `${f.value[0]} to ${f.value[1]}${lv}`;
  } else shown = String(f.value);
  return (
    <>
      <a href={`#es-${side}-${key}`} className="es-val">{shown}</a>
      {f.status === "not yet verified" && <span className="es-nv"> Not yet verified</span>}
    </>
  );
}

function Chart({ a, b }: { a: EffectRecord; b: EffectRecord }) {
  const ma = String(a.fields.effect_measure?.value), mb = String(b.fields.effect_measure?.value);
  const rows = [{ n: "A", r: a }, { n: "B", r: b }].map(({ n, r }) => ({ n, v: num(r.fields.effect_value), ci: ciOf(r) }));
  const ratio = RATIOS.includes(ma);
  const vals = rows.flatMap((r) => [r.v, ...(r.ci ?? [])]).filter((x): x is number => x != null && (!ratio || x > 0));
  const W = 560, L = 40, R = 20, H = 110;
  const t = (x: number) => (ratio ? Math.log(x) : x);
  const lo = Math.min(...vals.map(t), t(ratio ? 1 : 0)), hi = Math.max(...vals.map(t), t(ratio ? 1 : 0));
  const pad = (hi - lo || 1) * 0.1;
  const x = (v: number) => L + ((t(v) - (lo - pad)) / (hi - lo + 2 * pad)) * (W - L - R);
  const nullX = x(ratio ? 1 : 0);
  return (
    <figure className="es-chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img"
           aria-label={`Estimates and confidence intervals for Paper A and Paper B, ${ma}. ${ratio ? "Log scale. " : ""}The same numbers are in the table above.`}>
        <line x1={nullX} x2={nullX} y1={8} y2={H - 28} className="es-null" />
        <text x={nullX} y={H - 10} textAnchor="middle" className="es-axis">{ratio ? "1 = no difference" : "0 = no difference"}</text>
        {rows.map((r, i) => {
          const y = 30 + i * 36;
          return (
            <g key={r.n}>
              <text x={0} y={y + 4} className="es-axis">{r.n}</text>
              {r.ci && <line x1={x(r.ci[0])} x2={x(r.ci[1])} y1={y} y2={y} className="es-ci" />}
              {r.v != null && (i === 0
                ? <circle cx={x(r.v)} cy={y} r={5} className="es-dot" />
                : <rect x={x(r.v) - 5} y={y - 5} width={10} height={10} transform={`rotate(45 ${x(r.v)} ${y})`} className="es-dot" />)}
            </g>
          );
        })}
      </svg>
      <figcaption className="small muted">Paper A (circle) and Paper B (diamond), {ma}{ma !== mb ? ` and ${mb}` : ""}; the line is the reported
        confidence interval where there is one. Each paper&apos;s own estimate, not combined.</figcaption>
    </figure>
  );
}

export default function EffectSizes({ pair }: { pair: EffectPair }) {
  const { a, b } = pair;
  const comparable = (() => {
    if (!a || !b) return false;
    const ma = a.fields.effect_measure, mb = b.fields.effect_measure;
    if (!ma || !mb || ma.status === "not reported" || mb.status === "not reported" || ma.value !== mb.value) return false;
    const ok = (r: EffectRecord) => r.fields.effect_value.status === "reported" && (r.fields.ci.status !== "not yet verified");
    return num(a.fields.effect_value) != null && num(b.fields.effect_value) != null && ok(a) && ok(b);
  })();
  const sentences = (r: EffectRecord | null, side: string) => r ? ROWS.concat([["ci_level", "Interval level"]]).flatMap(([k, label]) => {
    const f = r.fields[k];
    return f && f.status !== "not reported" ? [<li key={`${side}${k}`} id={`es-${side}-${k}`}><strong>Paper {side.toUpperCase()}, {label.toLowerCase()}:</strong>{" "}
      <q data-from-paper="">{f.source_sentence}</q>{f.note ? <span className="muted"> Not yet verified: {f.note}.</span> : null}</li>] : [];
  }) : [];
  return (
    <section className="block effect-sizes" aria-labelledby="effect-sizes">
      <h2 id="effect-sizes">Effect sizes, side by side</h2>
      <p className="small muted">Read from each paper by a language model; code then checked every value against the paper&apos;s text. A value the
        paper does not give is shown as &ldquo;Not reported&rdquo;, never worked out. A value that failed a check is kept and marked
        &ldquo;Not yet verified&rdquo;. Nothing is combined, and this table does not say which paper is right.</p>
      <div className="table-scroll" role="region" aria-label="Effect sizes of the two papers (scrolls sideways on a narrow screen)" tabIndex={0}>
        <table className="data-table es-table">
          <caption className="sr-only">Effect size of Paper A and Paper B, field by field</caption>
          <thead><tr><th scope="col">Field</th><th scope="col">Paper A</th><th scope="col">Paper B</th></tr></thead>
          <tbody>
            {ROWS.map(([k, label]) => <tr key={k}><th scope="row">{label}</th><td>{cell(a, k, "a")}</td><td>{cell(b, k, "b")}</td></tr>)}
            <tr><th scope="row">Code checks</th>
              {[a, b].map((r, i) => <td key={i}>{!r ? <span className="muted">Not extracted</span>
                : r.verification === "verified" ? "All passed"
                : r.verification === "not reported" ? <span className="muted">No effect size reported</span>
                : <>Not yet verified: {r.checks.filter((c) => !c.ok).map((c) => c.detail).join("; ") || "a quoted sentence was not found in the paper"}</>}</td>)}
            </tr>
          </tbody>
        </table>
      </div>
      {comparable && a && b
        ? <Chart a={a} b={b} />
        : <p className="small muted">Not charted: a chart needs both papers to report the same effect measure with an estimate, and the two do not
            (or one is missing or not yet verified), so their numbers are not on one scale.</p>}
      <h3 className="small">The sentences</h3>
      <ul className="small es-sentences">{[...sentences(a, "a"), ...sentences(b, "b")]}</ul>
    </section>
  );
}
