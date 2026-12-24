import "../components/pages.css";   // styles for every page except home (first paint)
import "../components/launch-pages.css";
import Link from "next/link";
import { pageMeta } from "../../lib/meta";
import { getLabelsSummary } from "../../lib/records";
import { site } from "../../lib/site";
import { RecordNote, ReportButton } from "./CheckRecord";

export const metadata = pageMeta({
  title: "Check a record in ten minutes",
  description: `How to test a ${site.siteName} record against the papers behind it: find the sentences, compare the studies, and report what you see.`,
  path: "/check/",
});

const STEPS: Array<[string, string]> = [
  ["Open both papers", "The record gives a doi link to each paper, where we have one; the paper’s own page here has its details. If a paper is behind a paywall, read its abstract, and say so in your report."],
  ["Find each quoted sentence", "The record shows the claim as an AI wrote it down, with the closest sentence from the paper’s abstract. Find that sentence in the paper. Does the paper really say what the claim says?"],
  ["Compare who was studied", "Look at the age, the country, the health and the number of people, or the kind of data if no people were studied."],
  ["Compare what was measured", "Two papers can use one word for different things. Look at how each one measured it, and what it was compared with."],
  ["Compare over how long", "An effect after an hour and an effect after ten years are different results."],
  ["Decide whether both can be true", "If a difference in people, measure or time explains the two results, they may not disagree. If nothing explains it, the disagreement stands. “Could not tell” is a useful answer too."],
];

export default function Check() {
  const byPerson = Object.values(getLabelsSummary().counts).some((c) => c["Researcher-reviewed"] > 0);
  return (
    <article className="trust ck">
      <h1>Check a record in ten minutes</h1>
      <p className="lede">You do not need to trust this site. Each disagreement rests on two papers, and you can test it
        against them yourself.</p>
      <RecordNote />
      {!byPerson && <p>So far, every check of a result here was made by AI. No person has reviewed one yet, so your
        check would add something the site does not have.</p>}
      <ol className="ck-steps">
        {STEPS.map(([h, t]) => <li key={h}><h2>{h}</h2><p>{t}</p></li>)}
        <li><h2>Report what you found</h2>
          <p>The button opens an email with a short form. Tell us if the record is right, too.</p>
          <p><ReportButton /></p>
          <p className="small muted">Goes to {site.contactEmail} from your own email app. This page sends nothing.</p></li>
      </ol>
      <h2>If the record is not a disagreement</h2>
      <p>For an open question, open the paper that raised it and check that it really asks for that study. Then look for a
        later paper that did it. For a recurring limit, open two or three of the papers and check that each one reports it.
        Send what you find with the same email.</p>
      <p>See also <Link prefetch={false} href="/accuracy/">what has been measured so far</Link> and{" "}
        <Link prefetch={false} href="/method/">how the site works</Link>.</p>
    </article>
  );
}
