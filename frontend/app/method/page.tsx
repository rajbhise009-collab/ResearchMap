import "../components/pages.css";   // styles for every page except home (first paint)
import { waitingPairs } from "../../lib/pairTitle";
import Link from "next/link";
import { getSiteFacts, getValidation } from "../../lib/data";
import { pageMeta } from "../../lib/meta";
import { site } from "../../lib/site";
import DocLayout from "../components/DocLayout";
import Fold from "../components/Fold";
import { shortDate } from "../components/StatusChange";
import { STATUS } from "../../lib/status";

export const metadata = pageMeta({
  title: "Method: how papers are read and compared",
  description: `How ${site.siteName} reads papers, how questions, disagreements and maps are made, what was checked and by whom, and the known limits of each library.`,
  path: "/method/",
});

const nm = (v: number | null | undefined) => (v === null || v === undefined ? "no count recorded" : String(v));

export default function Method() {
  const facts = getSiteFacts();
  const v = getValidation();
  return (
    <DocLayout><article className="trust method-page"><Fold scope=".method-page" open={0} />
      <h1>Method</h1>
      <p className="lede">
        The rule behind the whole project: a language model only turns paper text into
        structured notes, and answers narrow questions about one thing at a time: whether one
        pair of claims disagrees, whether a later paper took up an earlier paper&apos;s open
        question, whether a possible method-transfer lead is substantive. Everything that counts,
        ranks or decides what to show is ordinary code: fixed rules, written down and described on this page.
        This is a research preview and it has not been validated: see{" "}
        <Link prefetch={false} href="/accuracy/">what has and has not been measured</Link>.
      </p>

      <section className="glance fold-skip" aria-labelledby="glance-h">
        <h2 id="glance-h" className="glance-h">In one minute</h2>
        <ol className="glance-steps">
          <li><strong>Collect</strong><span>Papers on one subject come from open sources and are sorted by fixed keyword rules.</span></li>
          <li><strong>Read</strong><span>A language model turns each paper into notes (claims, methods, limits, open questions) and answers narrow yes-or-no questions about one pair at a time. It never counts, ranks or picks what to show.</span></li>
          <li><strong>Connect and count</strong><span>Ordinary code links the notes across papers, counts, ranks and picks what to show. Every rule is written below.</span></li>
          <li><strong>Look again weekly</strong><span>A weekly run looks for new papers. The maps are redrawn when it adds some; every change to a question is dated and kept.</span></li>
        </ol>
        <p className="small muted">Open any part below for the detail: <a href="#pipeline">the pipeline</a>,{" "}
          <a href="#checked">what was checked</a>, <a href="#tested">whether it has been tested</a>,{" "}
          <a href="#limits">known limits</a>.</p>
      </section>

      <h2 id="pipeline">The pipeline</h2>
      <ol>
        <li><strong>Collect.</strong> Papers on one subject are gathered from OpenAlex and
          sorted into on-topic, borderline and off-topic by fixed keyword rules (venue, field,
          and whether the subject&apos;s key terms appear together). Off-topic papers are
          dropped.</li>
        <li><strong>Read.</strong> A Google Gemini model reads each paper — the full text where
          an open-access copy could be found, otherwise the abstract — and records its claims,
          stated limits, methods and suggested next steps. For the libraries where a second
          reading has been run, it also records the study&apos;s design (population, design,
          sample size, follow-up, exposure, outcome, measurement, datasets and result
          direction), each with one sentence quoted from the paper. Code checks every quote
          against the paper&apos;s text and rejects what does not match; a field the paper does
          not state is recorded as &ldquo;not reported&rdquo;.</li>
        <li><strong>Compare.</strong> Code looks for questions a paper raised that no later
          paper in the library took up, and for limits that recur. A later paper counts as
          having taken a question up only when similar wording shortlists it and a model,
          reading that one pair, says so. On 23 December 2026 an AI also read the suggested next steps in ten libraries that were about to be listed for the first time, and left out those that name nothing to study. Papers name the same limit in different words, so names whose sentences say the same thing are counted as one limit; an AI grouped them, and the list of names is fixed in the code. Next steps that a later paper took up only in part, or that have too few later papers near them to judge, are listed apart on the results page and never counted. For disagreements, code picks out pairs of claims
          whose wording is very similar; only those pairs are ever checked, and the model is
          asked about each pair on its own. Code also looks for pairs of topic groups that
          share no method; the strongest become method-transfer leads, held back until they
          hold in a later run, and kept afterwards until a named condition stops holding.</li>
        <li><strong>Order.</strong> Code ranks results by fixed rules. The model&apos;s own
          confidence is never used in a score.</li>
        <li><strong>Check.</strong> Flagged disagreements are checked against the abstracts (below), so far by an AI, Claude, during the build, not by a person. Doubts
          about our own checks are published, not hidden. Beside each checked disagreement the
          page sets the two studies side by side, field by field, with the sentence behind
          every value, and code adds one label (for example &ldquo;differs in
          population&rdquo; or &ldquo;not enough information&rdquo;). The label never changes
          the AI check result. A weekly run also checks the papers against Crossref and OpenAlex
          for corrections and retractions. A retracted paper is flagged on its page, and a
          correction or retraction appears in the history of each question that rests on it.</li>
        <li><strong>Record.</strong> Every open question, disagreement and recurring limit
          gets a question record: a page with a stable identifier that is never reassigned,
          the papers behind it, how we know it, and a dated history that is only ever added
          to (first listed, evidence changed, checked, label changed, status changed). Code may
          suggest that two records are &ldquo;possibly related&rdquo;, from shared papers or
          similar wording; records are never merged automatically. Question records are listed
          at <Link prefetch={false} href="/questions/">/questions/</Link>.</li>
      </ol>

      <h2>What happens when something leaves a library</h2>
      <p>
        Nothing is deleted. A question that a later paper has addressed, a lead whose evidence no
        longer holds, a disagreement set aside after checking, or a paper that was merged or
        removed keeps its page at the same address. The page opens with a dated status line
        (&ldquo;Status changed on &hellip;&rdquo;), the reason, and links to the papers that
        caused the change. It leaves the result lists, the counts and search, and appears in the
        library&apos;s &ldquo;Changed since&rdquo; list.
      </p>

      <h2>How the pages are drawn</h2>
      <ul>
        <li><strong>Maps.</strong> Each library is drawn as a terrain map of its papers, placed
          by how close the papers&apos; own wording is. A paper&apos;s place is written once and
          never recomputed: a paper added later is placed beside its most similar neighbours, and
          a paper that leaves keeps its place, so the map does not reshuffle from week to week.
          The map is a drawing to help you look around. Nothing on the site is counted or ranked
          from it, and distance on it is not evidence.</li>
        <li><strong>One set of status words.</strong> Every page uses the same labels: Open,
          Partly addressed, Addressed, {STATUS.real.word}, {STATUS["less-sure"].word}, Set aside, Not yet
          checked, Recurring limit, Study-specific note, and No longer listed. &ldquo;Likely disagreement&rdquo; means
          an AI compared the two claims with the abstracts during the build and found that they conflict. &ldquo;Less
          sure&rdquo; means the findings differ, but so does something else about the studies. &ldquo;Set aside&rdquo; means
          both findings can hold at the same time, or the pair repeats another one. A &ldquo;study-specific note&rdquo; is
          the authors&apos; own to-do for their one study, not a question for the field.</li>
        <li><strong>Titles.</strong> An open question&apos;s title is a plain question written by AI (Claude, in a build
          session) from the next step as our extraction recorded it, read with the paper&apos;s title. That text is shown beneath as
          &ldquo;In the paper&apos;s words&rdquo;; it keeps close to the paper, but is not always word for word.
          A likely disagreement&apos;s title is the question the two papers answer differently; it names no winner. Each
          title is used only while the text it was written from is unchanged. A result without one keeps the
          paper&apos;s words, or a line made by code.</li>
        <li><strong>Watching a question.</strong> The Watch button keeps your list in this
          browser only. Nothing is sent to us, there is no account, and clearing the
          browser&apos;s site data clears the list.</li>
        <li><strong>Search and the command palette.</strong> The palette (Cmd or Ctrl K, or
          &ldquo;/&rdquo;) searches questions, papers and libraries. A query outside every
          library says so, instead of showing the nearest thing.</li>
        <li><strong>Shared data.</strong> Each library page counts how many papers name a dataset
          or cohort and how many of those are named by more than one paper. Names are grouped by
          spelling only, and literature databases used to find papers are left out, so two names
          for one dataset count as two.</li>
        <li><strong>Light and dark.</strong> The site follows your device&apos;s theme and has a
          switch; the content is the same in both.</li>
      </ul>

      <h2>What each library contains</h2>
      <div className="table-scroll" role="region" aria-label="Table 1 of 5 (scrolls sideways on a narrow screen)" tabIndex={0}>
      <table>
        <thead><tr><th>Library</th><th>Papers</th><th>Claims read from</th><th>Full text</th><th>Abstract only</th><th>Built</th></tr></thead>
        <tbody>
          {facts.libraries.map((l) => (
            <tr key={l.slug}>
              <td>{l.name}</td><td>{l.papers}</td>
              <td>{l.claims_read === null ? "no count recorded" : `${l.claims_read} of ${l.papers}`}</td>
              <td>{l.full_text}</td><td>{l.abstract_only}</td>
              <td>{l.built ? shortDate(l.built) : "Date not recorded"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      </div>

      <h2 id="grow">How the libraries grow</h2>
      <p>
        {facts.libraries.filter((l) => l.growth.grows).map((l) => l.name).join(" and ")} are set up
        to grow once a week. An automated run looks in OpenAlex for three kinds of new paper: papers that cite
        both sides of a checked disagreement, papers that cite a paper whose open question is
        unanswered, and recent papers that cite the library. It keeps the papers the library&apos;s
        labelling rules accept, removes duplicates, and has a language model take notes on them as
        above. Code then runs the same checks again. A run changes the site only if every automated
        test passes; otherwise nothing is published.
      </p>
      <ul>
        <li>A newly found disagreement is shown as &ldquo;Flagged by the system, not yet
          checked&rdquo; and is not counted anywhere on this site until it has been checked
          against the papers (so far always by AI, during the build).</li>
        <li>A method-transfer lead is shown only after the language-model check has looked at
          it.</li>
        <li>Spending on the language model is capped per week and in total, in code, before any
          call is made.</li>
      </ul>
      <div className="table-scroll" role="region" aria-label="Table 2 of 5 (scrolls sideways on a narrow screen)" tabIndex={0}>
      <table>
        <thead><tr><th>Library</th><th>Papers added by weekly runs</th><th>Last added</th></tr></thead>
        <tbody>
          {facts.libraries.filter((l) => l.growth.grows).map((l) => (
            <tr key={l.slug}>
              <td>{l.name}</td><td>{l.growth.added}</td>
              <td>{l.growth.last_added ?? "none yet"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      </div>
      <p className="small">
        {facts.libraries.filter((l) => !l.growth.grows).map((l) => l.name).join(" and ")} does
        not grow: it is kept fixed so that a planned test (whether its results pointed to research
        that was later done) has a fixed starting point.
      </p>

      <h2>What was found in each library</h2>
      <div className="table-scroll" role="region" aria-label="Table 3 of 5 (scrolls sideways on a narrow screen)" tabIndex={0}>
      <table>
        <thead><tr><th>Library</th><th>Results</th><th>By type</th></tr></thead>
        <tbody>
          {facts.libraries.map((l) => (
            <tr key={l.slug}>
              <td>{l.name}</td>
              <td>{l.results_total}</td>
              <td>
                {l.results.map((r) => (
                  <div key={r.type}>
                    {r.count === null
                      ? <>{r.label.charAt(0).toUpperCase() + r.label.slice(1)}: {r.note}.</>
                      : <>{r.count} {r.label}{r.count === 0 ? ` (${r.note})` : ""}</>}
                  </div>
                ))}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      </div>
      <p className="small">
        Every library goes through the same four checks with the same thresholds. For the
        method-transfer check, the number of topic groups grows with the size of the library,
        and the strongest leads (at most 15 per library) are checked one by one by a language
        model, which labels each as substantive, trivial or not addressing the problem. {" "}
        {facts.libraries[0]?.not_run}
      </p>

      <h2 id="checked">What was checked, and by whom</h2>
      <div className="table-scroll" role="region" aria-label="Table 4 of 5 (scrolls sideways on a narrow screen)" tabIndex={0}>
      <table>
        <thead><tr><th>Library</th><th>Similar claim pairs checked</th><th>Flagged as disagreeing</th><th>Kept after checking</th><th>Set aside</th><th>How</th></tr></thead>
        <tbody>
          {facts.libraries.map((l) => {
            const d = l.disagreement_check;
            return (
              <tr key={l.slug}>
                <td>{l.name}</td>
                <td>{d ? `${d.classified} of ${d.shortlisted}` : "no check recorded"}</td>
                <td>{nm(d?.flagged)}</td>
                <td>{nm(d?.confirmed)}</td>
                <td>{nm(d?.set_aside)}</td>
                <td>{d?.checked_how ?? (d && d.flagged === 0 ? "nothing was flagged" : waitingPairs(l) ? "not checked yet" : "no note recorded")}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
      </div>
      <p className="small">
        Every check of a disagreement so far was done by AI (Claude) in a build session, not by a person and not
        by independent experts: the check files and the commits that added them say so, and no
        check record names a person. A blind review packet for the diet disagreements
        has been prepared for outside experts but has not been sent. A larger check with two
        independent raters per item is registered with its pass marks written down, and has not
        been run: see <Link prefetch={false} href="/accuracy/">/accuracy/</Link>.
      </p>
      {facts.libraries.some((l) => l.audit_doubts.length) && (
        <>
          <h2>AI check results we now doubt</h2>
          <ul>
            {facts.libraries.flatMap((l) => l.audit_doubts.map((d, i) => (
              <li key={`${l.slug}-${i}`}><strong>{l.name}:</strong> {d}</li>
            )))}
          </ul>
        </>
      )}

      <h2 id="tested">Has this been tested?</h2>
      {(() => {
        if (!v) return <p>Not yet. No test of whether the results anticipate later research has been run.</p>;
        return (
          <>
            <p><strong>{v.plain}</strong></p>
            <p>
              The test was written down before it was run: freeze each library at an earlier year,
              let the tool rank the questions it finds open, then check whether papers citing each
              question&apos;s source paper took it up in the next two years. {v.n} questions were
              tested and {v.addressed} were taken up; a test able to tell a useful ranking from
              chance would need at least {v.n_required}.
            </p>
            <div className="table-scroll" role="region" aria-label="Table 5 of 5 (scrolls sideways on a narrow screen)" tabIndex={0}>
            <table>
              <thead><tr><th>Ranking</th><th>How well it picked the questions later taken up (0.5 = chance)</th></tr></thead>
              <tbody>
                <tr><td>This tool</td><td>{v.engine_auc} (95% range {v.engine_auc_ci[0]}–{v.engine_auc_ci[1]})</td></tr>
                <tr><td>Most-cited source paper first</td><td>{v.citation_auc} (95% range {v.citation_auc_ci[0]}–{v.citation_auc_ci[1]})</td></tr>
                <tr><td>Newest source paper first</td><td>{v.recency_auc}</td></tr>
                <tr><td>Random order</td><td>{v.random_auc}</td></tr>
              </tbody>
            </table>
            </div>
            <p className="small">
              &ldquo;Taken up&rdquo; is a proxy: a citing paper whose summary is close in meaning to
              the question. Citing is not the same as answering. Full report:{" "}
              <Link prefetch={false} href="/findings/validation-v1/">Validation v1</Link> (protocol committed before the
              run, {v.protocol_commit}).
            </p>
          </>
        );
      })()}

      <h2 id="limits" className="fold-open">Known limits</h2>
      <ul>
        <li><strong>Partial reading.</strong>{" "}
          {facts.libraries.map((l, i) => (
            <span key={l.slug}>{i ? "; " : ""}{l.name}: {l.abstract_only} of {l.papers} papers read
              from the abstract only</span>
          ))}. A limit or next step mentioned only in the body of a paper can be missed.</li>
        <li><strong>Only what is in the library.</strong> A question can look unanswered here
          because the paper that answered it is not in the collection.</li>
        <li><strong>Only similar pairs are compared.</strong> Two findings that disagree but
          are worded differently are never picked out, so they are never checked. Zero
          disagreements means none were found among the pairs checked, not that none exist.</li>
        <li><strong>The model can misread.</strong> Notes are extracted by a language model and
          can drop a condition or overstate a finding. Each result links to the paper so you
          can check.</li>
        <li><strong>Not validated.</strong> {v
          ? "The one pre-registered test of whether the listed questions anticipate later research was inconclusive (above), so this is a research preview that has not been validated."
          : "Whether the listed questions predict later research has not been tested."}</li>
        <li><strong>Not independently checked.</strong> No independent reader has compared a
          sample of extracted claims, or of the study-design fields, with the papers they came
          from. Code checks that each quote appears in the paper, which does not show that the
          field is right.</li>
        <li><strong>Question records are as stable as their source.</strong> A record&apos;s
          identifier is fixed by what it is about, but an item the weekly run no longer lists
          is shown as no longer listed, with the reason, not hidden.</li>
      </ul>
      <p className="small muted">
        The detailed working notes are on the <Link prefetch={false} href="/library/">library page</Link>, and
        what has been measured, and what has not, is on the <Link prefetch={false} href="/accuracy/">accuracy page</Link>.
        Numbers on this page are generated from the project&apos;s data files by a script.
      </p>
    </article></DocLayout>
  );
}
