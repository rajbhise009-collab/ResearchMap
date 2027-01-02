import "../components/pages.css";
import "../components/launch.css";
import "../topics/topics.css";
import Link from "next/link";
import type { Metadata } from "next";
import { getLibraries } from "../../lib/data";
import { DEBATES } from "../../lib/debate";
import { pageMeta } from "../../lib/meta";
import CrumbsLd from "../components/CrumbsLd";
import NextThree, { IDEA_STEP } from "../components/NextThree";

const says = "Find both sides for a debate, essay or class";
export const metadata: Metadata = pageMeta({ title: says, path: "/debate/",
  description: "Questions where studies disagree, with each side in the papers’ own words, links to the papers and a class sheet to print. Ready in five minutes." });

export default function Debate() {
  const health = new Set(getLibraries().libraries.filter((l) => /medical/.test(l.not_advice_note ?? "")).map((l) => l.slug));
  return (
    <article className="rec topic">
      <CrumbsLd items={[["Home", "/"], ["For debates", "/debate/"]]} />
      <h1 className="rec-title">{says}</h1>
      <p>Studies often disagree. Each question below has papers on both sides, quoted in their own words, with links so that anyone can check them.</p>
      <p className="small muted">Research preview, not yet validated. The topic pages were written with AI from the papers and checked by AI, not by a person.</p>

      <section className="block" aria-labelledby="five">
        <h2 id="five">Ready in five minutes</h2>
        <ol>
          <li><strong>Minute 1.</strong> Pick a question and read the short answer.</li>
          <li><strong>Minute 2.</strong> Read the quotes on your side. Choose the two you would say out loud.</li>
          <li><strong>Minute 3.</strong> Read the other side. Find its strongest paper, because someone will use it.</li>
          <li><strong>Minute 4.</strong> Read “Why they may differ”. Your reply to that paper is usually there.</li>
          <li><strong>Minute 5.</strong> Open both papers, check the quotes and note the title and year of each.</li>
        </ol>
        <p>Cite the papers, not this site. Say what is still unknown: each topic page ends its evidence with that.</p>
      </section>

      <section className="block" aria-labelledby="questions">
        <h2 id="questions">Questions that suit a debate</h2>
        <p className="small muted">Chosen by hand, because each has at least two papers quoted on both sides.</p>
        {DEBATES.map(({ topic: t, sides }) => (
          <section key={t.slug} className="debate-q" aria-labelledby={t.slug}>
            <h3 id={t.slug}><Link prefetch={false} href={`/topics/${t.slug}/`}>{t.question}</Link></h3>
            <ul>{sides.map((s) => <li key={s.says}>{s.says} <span className="small muted">({s.papers.length} papers quoted)</span></li>)}</ul>
            <div className="cite-actions">
              <Link prefetch={false} className="cite-btn" href={`/topics/${t.slug}/#sides`}>Read both sides</Link>
              <Link prefetch={false} className="cite-btn" href={`/topics/${t.slug}/class-sheet/`}>Open the class sheet</Link>
            </div>
            {health.has(t.library) && <p className="small muted">Not medical advice.</p>}
          </section>
        ))}
      </section>

      <section className="block" aria-labelledby="ways">
        <h2 id="ways">For an essay or a class</h2>
        <ul>
          <li><strong>Essay.</strong> Give each side its best paper, then use “Why they may differ” to say which you trust more, and why.</li>
          <li><strong>Class.</strong> Print the class sheet, one page for each student. Half the room argues each side, then they swap. Four questions to discuss are on the sheet.</li>
        </ul>
      </section>
      <NextThree steps={[
        { href: "/topics/", title: "All the topic pages", note: "Every question, with its short answer." },
        { href: "/questions/", title: "The disagreements behind them", note: "Pairs of papers that answer the same question differently." },
        IDEA_STEP,
      ]} />
    </article>
  );
}
