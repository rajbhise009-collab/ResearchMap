import "../components/pages.css";   // styles for every page except home (first paint)
import { pageMeta } from "../../lib/meta";
import { site, UPDATES_FORM } from "../../lib/site";
import { longDate } from "../../lib/records";
import { newThisWeek } from "../../lib/news";
import UpdatesForm from "../components/UpdatesForm";

export const metadata = pageMeta({
  title: "Email updates",
  description: `New disagreements between studies, by email, at most once a week. Free, and the whole of ${site.siteName} stays open without it.`,
  path: "/updates/",
});

export default function Updates() {
  const week = newThisWeek(), extra = week.topics.length - 4;
  return (
    <article className="trust">
      <h1>New disagreements, by email</h1>
      <p className="lede">When two studies in our libraries answer the same question differently, we can send
        you both sides, with links to the papers.</p>
      <UpdatesForm />
      <p className="small muted">
        At most one email a week, and none when there is nothing new.{" "}
        {UPDATES_FORM ? `${site.updatesProvider} runs the list; you may be asked to confirm your address. ` : ""}
        How your address is used: <a href="/privacy/">Privacy</a>.
      </p>
      <h2>New this week</h2>
      <p className="small muted">From {longDate(week.from)} to {longDate(week.to)}, the last seven days with changes on record.</p>
      <ul>
        {week.topics.slice(0, 4).map((t) => <li key={t.slug}>New topic page: <a href={`/topics/${t.slug}/`}>{t.question}</a></li>)}
        {extra > 0 && <li>And {extra} more: <a href="/topics/">all topic pages</a></li>}
        {week.records.map((e) => <li key={e.qid}>{e.label}: <a href={`/q/${e.qid}/`}>{e.titleFull ?? e.title}</a>{e.more ? `, and ${e.more} more` : ""}</li>)}
      </ul>
      <p>Prefer a feed reader? <a href="/feed.xml">The RSS feed</a> has every new disagreement and topic page.</p>
      <h2>What you get</h2>
      <p>A few new disagreements, each with one line on what the two papers say and a link to the record. They are
        checked by AI, not by an expert, so read both papers before you rely on one.</p>
      <h2>You don&apos;t need to sign up</h2>
      <p>Everything here is open to visit without an account. <a href="/questions/">Browse every question</a>.</p>
    </article>
  );
}
