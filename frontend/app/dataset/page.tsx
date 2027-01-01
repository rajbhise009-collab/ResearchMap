import "../components/pages.css";   // styles for every page except home (first paint)
import { pageMeta } from "../../lib/meta";
import { absUrl, site, SITE_URL } from "../../lib/site";
import { COLUMNS, disagreementRows } from "../../lib/disagreementData";
import { longDate } from "../../lib/records";
import { plural } from "../../lib/survey";
import DocLayout from "../components/DocLayout";
import JsonLd from "../components/JsonLd";
import CsvButton from "./CsvButton";

const FILE = "/dataset/disagreements.json";
const about = "Pairs of research papers that answer the same question differently, with the question and a summary in our words, and each paper’s title, year, DOI and OpenAlex id.";

export const metadata = pageMeta({ title: "Research disagreements as a CSV file", description: about, path: "/dataset/" });

export default function Dataset() {
  const rows = disagreementRows(), changed = rows.map((r) => r.last_checked).filter(Boolean).sort().pop();
  return (
    <DocLayout><article className="trust">
      <JsonLd data={{ "@context": "https://schema.org", "@type": "Dataset", name: "ResearchMap disagreement records", description: `${about} Research preview, not yet validated. Checked by AI, not by a person.`, url: absUrl("/dataset/"),
        ...(changed ? { dateModified: changed } : {}), isAccessibleForFree: true, license: absUrl("/terms/"), creator: { "@type": "Organization", "@id": `${SITE_URL}/#organization`, name: site.siteName, url: `${SITE_URL}/` },
        keywords: ["conflicting findings", "replication", "meta-research", "psychology", "nutrition"], variableMeasured: COLUMNS.map(([c]) => c),
        distribution: [{ "@type": "DataDownload", encodingFormat: "application/json", contentUrl: absUrl(FILE) }] }} />
      <h1>Our disagreement records, as a file</h1>
      <p className="lede">{plural(rows.length, "pair")} of papers that answer the same question differently, in one CSV file that any spreadsheet opens.</p>
      <p><CsvButton file={FILE} columns={COLUMNS.map(([c]) => c)} /> or <a data-act="exported" href={FILE} download="researchmap-disagreements.json">get the same rows as JSON</a>.</p>
      {changed && <p className="small muted">Records last checked {longDate(changed)}. The file is made again each time the site is.</p>}

      <h2>What to know before you use it</h2>
      <ul>
        <li><strong>It is a research preview, not yet validated.</strong> The pairs were found by a program and checked by AI, not by a person. Read both papers before you rely on one.</li>
        <li><strong>It holds only the pairs that stand.</strong> Pairs that were flagged and then set aside, or that repeat another pair, are on <a href="/questions/">the questions page</a> and not in this file.</li>
        <li><strong>The pairs are not all separate.</strong> A paper can be in several, and the same two papers can be in two libraries.</li>
        <li><strong>It is not a sample of all research.</strong> It comes from our {site.siteName} libraries, which do not hold every study.</li>
        <li><strong>There are no abstracts and no quotes in it.</strong> Those belong to the authors and publishers.</li>
      </ul>

      <h2>What may be done with it</h2>
      <p>Anyone may download the file. The facts about the papers (title, year, DOI, OpenAlex id) come from OpenAlex and are free to reuse. Our questions and summaries are covered by our <a href="/terms/">terms</a>.
        To republish them, <a href="/contact/">ask us</a>.</p>

      <h2>The columns</h2>
      <dl>{COLUMNS.map(([c, what]) => <div key={c}><dt><code>{c}</code></dt><dd>{what}</dd></div>)}</dl>
    </article></DocLayout>
  );
}
