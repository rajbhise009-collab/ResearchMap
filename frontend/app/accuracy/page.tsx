import Fold from "../components/Fold";
import "../components/pages.css";
import "../components/launch.css";
import Link from "next/link";
import type { Metadata } from "next";
import { getAccuracy, getLabelsSummary, longDate } from "../../lib/records";
import { pageMeta } from "../../lib/meta";
import { getLibraries, siteTotals } from "../../lib/data";

export const metadata: Metadata = pageMeta({
  title: "Accuracy: what is measured, and what is not",
  description: "Every figure ResearchMap has measured about itself, read from its data: validation, audits, "
    + "lead stability, coverage, and what is not yet measured. Not yet validated.",
  path: "/accuracy/",
});

const judge = (v: string) => (/^0 of 0$/.test(v) ? "none old enough to judge yet" : v);
const pct = (x: number | null | undefined) => (x == null ? "no figure recorded" : `${Math.round(x * 100)}%`);

/** AUC dot plot with 95% intervals; 0.5 is chance. Text table below carries the same numbers. On a phone the
 *  labels sit above their lines so the whole axis fits without scrolling sideways. */
function AucPlot({ rows, narrow = false }: { rows: Array<{ ranking: string; auc: number; ci: [number, number] | null }>; narrow?: boolean }) {
  const W = narrow ? 300 : 560, L = narrow ? 8 : 170, R = narrow ? 14 : 20, rowH = narrow ? 46 : 34;
  const top = narrow ? 34 : 22, H = rows.length * rowH + (narrow ? 50 : 36);
  const x = (v: number) => L + ((v - 0.3) / 0.5) * (W - L - R);      // axis 0.3 .. 0.8
  return (
    <svg className={`auc-plot ${narrow ? "auc-narrow" : "auc-wide"}`} viewBox={`0 0 ${W} ${H}`} role="img"
         aria-label="Area under the curve for each ranking, with 95% intervals; 0.5 is chance. Same numbers as the table below.">
      <line x1={x(0.5)} x2={x(0.5)} y1={8} y2={H - (narrow ? 38 : 26)} className="auc-chance" />
      {narrow ? <>
        <text x={x(0.5)} y={H - 22} className="auc-axis" textAnchor="middle">0.5</text>
        <text x={x(0.5)} y={H - 8} className="auc-axis" textAnchor="middle">chance</text>
      </> : <text x={x(0.5)} y={H - 10} className="auc-axis" textAnchor="middle">0.5 = chance</text>}
      {[0.3, 0.4, 0.6, 0.7, 0.8].map((t) => (
        <text key={t} x={x(t)} y={H - (narrow ? 22 : 10)} className="auc-axis" textAnchor="middle">{t.toFixed(1)}</text>
      ))}
      {rows.map((r, i) => {
        const y = top + i * rowH;
        return (
          <g key={r.ranking}>
            <text x={narrow ? L : 0} y={narrow ? y - 12 : y + 4} className="auc-label">{r.ranking}</text>
            {r.ci && <line x1={x(r.ci[0])} x2={x(r.ci[1])} y1={y} y2={y} className="auc-ci" />}
            <circle cx={x(r.auc)} cy={y} r={5} className="auc-dot" />
          </g>
        );
      })}
    </svg>
  );
}

export default function AccuracyPage() {
  const a = getAccuracy();
  const lab = getLabelsSummary();
  const total = siteTotals();
  const kinds = ["finding", "disagreement", "limitation", "open question", "lead"];
  const fullName = new Map(getLibraries().libraries.map((l) => [l.slug, l.name]));   // one name per library, everywhere
  const v = a.validation_v1;
  const au = a.disagreement_audit;
  const mt = a.method_transfer_confirmations;
  return (
    <article className="doc accuracy"><Fold scope=".accuracy" open={1} />
      <div className="acc-hero">
        <div>
          <p className="eyebrow">How accurate is ResearchMap?</p>
          <h1 className="acc-verdict">Not yet validated.</h1>
          <p className="status-banner" role="note"><strong>{a.status_line}</strong> Every figure on this page is
            read from the site&apos;s own data files. Nothing here is an estimate unless it says so.</p>
        </div>
        <dl className="stamp" aria-label="Four facts">
          <div><dt>The pre-registered test</dt><dd>{v.verdict}</dd></div>
          <div><dt>Open questions tested</dt><dd>{v.n}, of which {v.addressed} were later addressed</dd></div>
          <div><dt>Disagreements audited by AI during the build</dt><dd>{au.audited}, {au.by_verdict.genuine ?? 0} likely disagreements (Claude, in build sessions; no person has reviewed them)</dd></div>
          <div><dt>Independent expert benchmark</dt><dd>{a.benchmark.status}</dd></div>
        </dl>
      </div>

      <section className="block" aria-labelledby="v1">
        <h2 id="v1">Does the ranking beat a simple guess?<span className="h2-sub">The pre-registered test (validation v1)</span></h2>
        <p><strong>Result: {v.verdict}.</strong> {v.plain}</p>
        <p className="small muted">{v.n} open questions were tested, {v.addressed} of them later addressed. The test needed about {v.n_required} to
          tell a useful ranking from chance; with {v.n}, its power was {pct(v.power)}. Protocol fixed in commit <code>{v.protocol_commit}</code>{" "}
          before the test ran. <Link prefetch={false} href={v.links.result}>The full result</Link> · <Link prefetch={false} href={v.links.protocol}>the protocol</Link>.</p>
        <div className="plot-fit"><AucPlot rows={v.rows.filter((r) => r.auc != null)} /><AucPlot narrow rows={v.rows.filter((r) => r.auc != null)} /></div>
        <table className="data-table">
          <caption>How well each ranking picked the questions a later paper took up (area under the curve; 0.5 is chance)</caption>
          <thead><tr><th scope="col">Ranking</th><th scope="col">AUC</th><th scope="col">95% interval</th></tr></thead>
          <tbody>{v.rows.map((r) => (
            <tr key={r.ranking}><th scope="row">{r.ranking}</th><td>{r.auc?.toFixed(3)}</td>
              <td>{r.ci ? `${r.ci[0].toFixed(3)} to ${r.ci[1].toFixed(3)}` : "not computed"}</td></tr>
          ))}</tbody>
        </table>
      </section>

      <section className="block" aria-labelledby="bench">
        <h2 id="bench">Have outside experts checked it?<span className="h2-sub">Independent experts: the registered benchmark</span></h2>
        <p><strong>Status: {a.benchmark.status}.</strong> {a.benchmark.raters}. The plan, including what counts as a
          pass, was registered before any item is drawn: <a href={`https://github.com/rajbhise009-collab/ResearchMap/blob/${a.benchmark.registration_commit}/${a.benchmark.document}`}>
          the pre-registration</a>, commit <code>{a.benchmark.registration_commit.slice(0, 12)}</code>.</p>
        <table className="data-table">
          <caption>What the benchmark will test</caption>
          <thead><tr><th scope="col">Rule</th><th scope="col">Measure</th><th scope="col">Passes if</th></tr></thead>
          <tbody>{a.benchmark.rules.map((r) => (
            <tr key={r.rule}><th scope="row">{r.rule}</th><td>{r.measure}</td><td>{r.passes_if}</td></tr>
          ))}</tbody>
        </table>
      </section>

      <section className="block" aria-labelledby="audits">
        <h2 id="audits">Are the disagreements real?<span className="h2-sub">Audits so far, all by AI</span></h2>
        <p><strong>Disagreements.</strong> Of {au.audited} disagreements the code flagged and an AI
          audited during the build, {au.by_verdict.genuine ?? 0} were likely disagreements ({pct(au.genuine_share)}). The others were
          set aside: {au.by_verdict.artifact ?? 0} compared different things or had compatible results ({au.less_sure} of them may still be disagreements, and are listed as less sure, not counted), {au.by_verdict.duplicate ?? 0} restated the same finding.
          {" "}These audits were done by Claude in build sessions. The pairs counted as likely disagreements were checked twice, the second time against passages from the papers&apos; full text where a free copy could be read and against the abstracts otherwise; most of the others were set aside from the claims and titles alone, then read a second time. No person and no expert has reviewed them, so none is labelled Researcher-reviewed.</p>
        <p><strong>Method-transfer leads.</strong> A language model read {mt.checked} leads the code proposed:
          {" "}{mt.by_verdict.substantive ?? 0} looked worth a look ({pct(mt.worth_a_look_share)}), {mt.by_verdict.not_addressing ?? 0} did not.
          The similarity shortlist alone is a weak signal, which is why every lead is checked before it is shown.</p>
        <p><strong>Open questions.</strong> Since 23 December 2026 most suggested next steps have been compared with the closest later papers (up to four each) by
          Claude in a build session, not by the matcher measured below. No person has reviewed those readings and their precision has not been measured.</p>
        {a.measurements.map((m) => (
          <div key={m.id}>
            <p><strong>{m.what}</strong> Measured {longDate(m.measured_on)} on {m.method} (source: <code>{m.source}</code>).</p>
            <table className="data-table">
              <caption>Precision: of the matches made, the share that were right. Recall: of the right matches, the share found.</caption>
              <thead><tr><th scope="col">Matcher</th><th scope="col">Precision</th><th scope="col">Recall</th><th scope="col">F1</th></tr></thead>
              <tbody>{m.rows.map((r) => (
                <tr key={r.matcher}><th scope="row">{r.matcher}{r.matcher === m.used_on_site ? " (used on the site)" : ""}</th>
                  <td>{r.precision.toFixed(2)}</td><td>{r.recall.toFixed(2)}</td><td>{r.f1.toFixed(2)}</td></tr>
              ))}</tbody>
            </table>
          </div>
        ))}
      </section>

      {a.lead_churn && (
        <section className="block" aria-labelledby="churn">
          <h2 id="churn">Method-transfer leads: week-to-week stability</h2>
          <p>Replayed over the last six weekly runs, before and after the method change of 8 December 2026
            (<Link prefetch={false} href="/findings/method-transfer-stability/">the finding</Link>).</p>
          <table className="data-table">
            <thead><tr><th scope="col"><span className="sr-only">Measure</span></th><th scope="col">Before</th><th scope="col">After</th></tr></thead>
            <tbody>{Object.keys(a.lead_churn.before).map((k) => (
              <tr key={k}><th scope="row">{k}</th><td>{judge(a.lead_churn!.before[k])}</td><td>{judge(a.lead_churn!.after[k])}</td></tr>
            ))}</tbody>
          </table>
        </section>
      )}

      <section className="block" aria-labelledby="coverage">
        <h2 id="coverage">What was read</h2>
        <table className="data-table">
          <caption>Papers per library, and how much of each was read</caption>
          <thead><tr><th scope="col">Library</th><th scope="col">Papers</th><th scope="col">Full text</th><th scope="col">Abstract only</th></tr></thead>
          <tbody>{a.coverage.libraries.map((l) => (
            <tr key={l.library}><th scope="row">{fullName.get(l.library) ?? l.name}</th><td>{l.papers}</td><td>{l.full_text}</td><td>{l.abstract_only}</td></tr>
          ))}
            <tr className="total"><th scope="row">All libraries</th><td>{a.coverage.total.papers.toLocaleString("en")}</td>
              <td>{a.coverage.total.full_text.toLocaleString("en")}</td><td>{a.coverage.total.abstract_only.toLocaleString("en")}</td></tr></tbody>
        </table>
        {total.shared > 0 && <p className="small">{total.shared} of these are a paper counted in more than one library: {total.papers.toLocaleString("en")} different papers in all, {total.fullText.toLocaleString("en")} read in full text.</p>}
        <p className="small">Retractions: {a.paper_flags.retracted_openalex} paper flagged as retracted by OpenAlex
          (checked {longDate(a.paper_flags.retraction_checked_on)}).
          {a.paper_flags.crossref_events ? ` Crossref lists ${a.paper_flags.crossref_events} correction or update notices for papers in the libraries.` : ""}</p>
      </section>

      {a.brief_costs && a.brief_costs.length > 0 && (
        <section className="block" aria-labelledby="brief-cost">
          <h2 id="brief-cost">What a test brief costs to make</h2>
          <p>Test briefs made to measure their cost, kept private and not checked by an expert. Model fees only,
            from the spend ledger; the projection is what the code expected before anything ran.</p>
          <table className="data-table">
            <caption>Test briefs: papers read, projected and actual model fees (₹)</caption>
            <thead><tr><th scope="col">Brief</th><th scope="col">Made</th><th scope="col">Papers read</th>
              <th scope="col">Projected</th><th scope="col">Actual</th><th scope="col">Per paper</th></tr></thead>
            <tbody>{a.brief_costs.map((b) => (
              <tr key={b.brief}><th scope="row">{b.brief}</th><td>{longDate(b.made_on)}</td><td>{b.papers_read}</td>
                <td>{b.projected_inr == null ? "not recorded" : `₹${b.projected_inr.toFixed(2)}`}</td>
                <td>₹{b.actual_inr.toFixed(2)}</td><td>₹{b.per_paper_inr.toFixed(2)}</td></tr>
            ))}</tbody>
          </table>
        </section>
      )}

      <section className="block" aria-labelledby="labels">
        <h2 id="labels">How far has each item been checked?<span className="h2-sub">The four verification labels</span></h2>
        <p>Every disagreement, limitation, open question and lead, and every extracted finding, carries one label. Labels are set by
          code from records that exist; a person does not choose them one by one. A label says how far an item has been checked,
          not how likely it is to be right.</p>
        <div className="table-scroll" role="region" aria-label="Verification labels: what each means and how many items have it" tabIndex={0}>
          <table className="data-table">
            <caption className="sr-only">The labels that at least one item carries, what each means, and how many items carry it, by kind</caption>
            <thead><tr><th scope="col">Label</th><th scope="col">What it means</th>
              {kinds.map((k) => <th scope="col" key={k}>{k}s</th>)}</tr></thead>
            <tbody>{lab.names.filter((n) => kinds.some((k) => (lab.counts[k]?.[n] ?? 0) > 0)).map((n) => (
              <tr key={n}><th scope="row">{n}</th><td>{lab.definitions[n]}</td>
                {kinds.map((k) => <td key={k}>{lab.counts[k]?.[n] ?? 0}</td>)}</tr>
            ))}</tbody>
          </table>
        </div>
        <p><strong>No item is Independently validated yet,</strong> so that label has no row above. It means: checked by someone outside
          the project, or by the retrospective time-split test (not yet run). Neither has happened (no outside review is recorded). Machine-checked means a check is recorded in the data: the
          open questions the matcher or an AI compared with later papers in the same library, and the disagreements an AI audited during
          the build. <strong>No item is Researcher-reviewed yet</strong>: that label needs an audit whose record names a human
          auditor, and none does.</p>
        {lab.pending > 0 && <p className="small muted">{lab.pending} machine-only item{lab.pending === 1 ? " is" : "s are"} queued for a
          person to audit and shown as &ldquo;Pending review&rdquo; with the date it was queued; the label stays as it is until
          a person reads it.</p>}
      </section>

      <section className="block fold-open" aria-labelledby="unmeasured">
        <h2 id="unmeasured">What has not been measured?<span className="h2-sub">Not yet measured</span></h2>
        <ul>{a.not_yet_measured.map((x) => <li key={x}>{x}</li>)}</ul>
      </section>
      <section className="block fold-open" aria-labelledby="limits">
        <h2 id="limits">Known limitations</h2>
        <ul>{a.known_limitations.map((x) => <li key={x}>{x}</li>)}</ul>
      </section>
    </article>
  );
}
