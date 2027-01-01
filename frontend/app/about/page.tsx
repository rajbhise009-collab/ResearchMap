import "../components/pages.css";   // styles for every page except home (first paint)
import Link from "next/link";
import { getSiteFacts } from "../../lib/data";
import { pageMeta } from "../../lib/meta";
import { site, SITE_URL, NON_AFFILIATION } from "../../lib/site";
import DocLayout from "../components/DocLayout";
import { reportMailto } from "../components/RequestLink";
import { shortDate } from "../components/StatusChange";

// The meta description (search snippet) carries the non-affiliation notice;
// the Open Graph and Twitter descriptions are left as they were.
const aboutMeta = pageMeta({
  title: "About",
  description: `Who made ${site.siteName} and why, what it is and is not, how it works, and how to report an error.`,
  path: "/about/",
});
export const metadata = { ...aboutMeta, description: `${aboutMeta.description} ${NON_AFFILIATION}` };

export default function About() {
  const facts = getSiteFacts();
  return (
    <DocLayout><article className="trust">
      <h1>About {site.siteName}</h1>
      <p className="lede">
        {site.siteName} reads the research papers on one subject and lists questions those
        papers leave open: things a paper said should be studied next that no later paper in
        the collection took up, limits that keep coming back, and pairs of findings that
        appear to disagree. Each result links to the papers and sentences behind it.
      </p>
      <p>You can find {site.siteName} at <a href={`${SITE_URL}/`}>research-map.com</a>.</p>
      <p>Listed on OpenAlex&apos;s <a href="https://help.openalex.org/how-to/tools-built-on-openalex/#research-data-and-evidence">Tools built on
        OpenAlex page</a>. That is a listing, not an endorsement or a partnership.</p>
      <p className="trust-status">{NON_AFFILIATION}</p>

      <h2>Who made it, and why</h2>
      <p>{site.copyrightOwner} made {site.siteName}. The reason was a paper about light and gravity.</p>
      <p>AI tools built it and audited it. Google Gemini and Claude, made by Anthropic, did the reading and the
        checking: a model takes notes on each paper, and Claude audited flagged disagreements during the build. An AI
        audit can be wrong, and it is not the same as a review by a researcher.</p>

      <h2>What it is not</h2>
      <ul>
        <li>It is not complete. It only knows the papers in the library you have selected, so
          “nobody has answered this” means “no paper in this library answered it”.</li>
        <li>It is not peer review and not advice — medical, dietary or otherwise.</li>
        <li>It is not validated. We have not yet tested whether the questions it lists turn out
          to be ones researchers later worked on.</li>
        <li>It does not read every paper in full. Where no open copy exists, it reads the
          abstract only, and says so on the paper&apos;s page.</li>
      </ul>

      <h2>How it works, in five steps</h2>
      <ol>
        <li>We pick one subject and collect papers on it from OpenAlex, an open catalogue of
          research.</li>
        <li>A language model reads each paper (the full text where an open copy exists,
          otherwise the abstract) and writes down, in a fixed format, what the paper claims,
          the limits it admits and what it says should be studied next. It does not rank or
          judge anything.</li>
        <li>Plain code compares those notes across papers to find open questions and
          recurring limits. For possible disagreements, code picks pairs of similar claims and
          a language model is asked, one pair at a time, whether the two conflict.</li>
        <li>Code orders the results by fixed rules written as ordinary code,
          and every result keeps a trail back to the papers.</li>
        <li>We check results where we can and write down what we found — including
          the verdicts we now doubt. So far the checks were made by code and by an AI during the build; no person has
          reviewed them yet. See <Link prefetch={false} href="/method/">Method</Link>.</li>
      </ol>

      <h2>How to report an error</h2>
      <p>If a result looks wrong, <Link prefetch={false} href="/check/">check the record in ten minutes</Link> and send what
        you found, or just <a href={reportMailto()}>email us about it</a> at {site.contactEmail}. The email
        has a short form in it; the page address is the most useful thing to include.</p>

      <h2>The libraries</h2>
      <table>
        <thead><tr><th>Library</th><th>What it covers</th><th>Papers</th><th>Built</th></tr></thead>
        <tbody>
          {facts.libraries.map((l) => (
            <tr key={l.slug}>
              <td><Link prefetch={false} href={`/?lib=${encodeURIComponent(l.slug)}`}>{l.name}</Link></td>
              <td>{l.blurb}</td>
              <td>{l.papers}</td>
              <td>{l.built ? shortDate(l.built) : "Date not recorded"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="small muted">
        Libraries are built one subject at a time.{" "}
        {facts.libraries.filter((l) => l.growth.grows).map((l) => l.name).join(" and ")} can
        take new papers in a weekly run. Some weeks add none, and additions are published only when every
        automated check passes (see <Link prefetch={false} href="/method/">Method</Link>).{" "}
        {facts.libraries.filter((l) => !l.growth.grows).map((l) => l.name).join(" and ")} is kept
        fixed.
      </p>
    </article></DocLayout>
  );
}
