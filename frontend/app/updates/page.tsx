import "../components/pages.css";   // styles for every page except home (first paint)
import { pageMeta } from "../../lib/meta";
import { site, UPDATES_FORM } from "../../lib/site";
import UpdatesForm from "../components/UpdatesForm";

export const metadata = pageMeta({
  title: "Email updates",
  description: `New disagreements between studies, by email, at most once a week. Free, and the whole of ${site.siteName} stays open without it.`,
  path: "/updates/",
});

export default function Updates() {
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
      <h2>What you get</h2>
      <p>A few new disagreements, each with one line on what the two papers say and a link to the record. They are
        checked by AI, not by an expert, so read both papers before you rely on one.</p>
      <h2>You don&apos;t need to sign up</h2>
      <p>Everything here is open to visit without an account. <a href="/questions/">Browse every question</a>.</p>
    </article>
  );
}
