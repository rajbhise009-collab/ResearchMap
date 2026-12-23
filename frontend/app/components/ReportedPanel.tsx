// "What this paper reports": design, datasets, conditions and counts as extracted, then the study details (population,
// exposure, outcomes...) from the study-design pass. Each row is marked in words and a shape: Reported (something was
// extracted), Not reported (nothing was), Not accepted (the model's quote was not found in the text, so the value is
// not shown), Not extracted (the pass has not run on this paper). Server-safe: no state, no data of its own.
import { InfoState } from "./ui-kit";
import type { PaperDetail, SDField } from "../../lib/types";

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

// The study-design pass's fields, in reading order, with the plan's names.
const SD_ROWS: [keyof NonNullable<PaperDetail["study_design"]>["fields"], string][] = [
  ["design", "Kind of study"],
  ["population", "Population studied"],
  ["sample_size", "Sample size"],
  ["follow_up", "Follow-up"],
  ["exposure_or_intervention", "Exposure or intervention"],
  ["outcome_definition", "Outcomes measured"],
  ["measurement", "How it was measured"],
];

function show(v: unknown): string {
  if (Array.isArray(v)) return v.map(String).join("; ");
  if (v == null) return "";
  return String(v);
}

function SDValue({ f }: { f: SDField | undefined }) {
  if (!f || f.status !== "reported") {
    if (f?.note) {
      return <><InfoState state="unverified">Not accepted</InfoState>{" "}
        <span className="muted small">{f.note}, so the value is not shown</span></>;
    }
    return <InfoState state="missing">Not reported</InfoState>;
  }
  return (
    <>
      <InfoState state="reported" />{" "}<span data-from-paper="">{show(f.value)}</span>
      {f.source_sentence && f.source_sentence !== "not reported" && (
        <details className="src-passage sd-src">
          <summary>The sentence it came from</summary>
          <p><q className="lit" data-from-paper="">{f.source_sentence}</q></p>
        </details>
      )}
    </>
  );
}

export default function ReportedPanel({ p }: { p: PaperDetail }) {
  const list = rows(p);
  const sd = p.study_design ?? null;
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
                ? <><InfoState state="reported" />{" "}
                    {r.values.length === 1 && /^\d+$/.test(r.values[0])
                      ? <span className="tnum mono">{r.values[0]}</span> : <span data-from-paper="">{r.values.join("; ")}</span>}</>
                : <InfoState state="missing">Not reported</InfoState>}
            </dd>
          </div>
        ))}
      </dl>
      <h3 className="reported-sub">Study details</h3>
      {sd ? (
        <p className="muted small">
          Each value was copied from one sentence of the {sd.input_source === "fulltext" ? "full text" : "abstract"}, shown
          under it. Code checked that each sentence is in that text; a value whose sentence was not found is not shown.
        </p>
      ) : (
        <p className="muted small">The study details have not been read from this paper yet.</p>
      )}
      <dl className="reported-list">
        {SD_ROWS.map(([k, label]) => (
          <div className="reported-row" key={k}>
            <dt>{label}</dt>
            <dd>
              {sd ? <SDValue f={sd.fields[k]} />
                  : <><InfoState state="missing">Not extracted</InfoState> <span className="muted small">not read from this paper yet</span></>}
            </dd>
          </div>
        ))}
      </dl>
      <p className="reported-verify small"><InfoState state="unverified" />{" "}
        These rows were extracted by a language model. Nobody has checked them against the paper by hand.</p>
    </section>
  );
}
