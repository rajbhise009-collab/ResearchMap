// The email form of /updates/ with its promise, for the end of a page. Plain HTML: no script, no pop-up.
import { site, UPDATES_FORM } from "../../lib/site";
import UpdatesForm from "./UpdatesForm";

export default function UpdatesLine() {
  return (
    <section className="updates-line" aria-labelledby="updates-line-h">
      <h2 id="updates-line-h">New disagreements, by email</h2>
      <p className="small muted">At most one email a week, and none when there is nothing new.
        {UPDATES_FORM ? ` ${site.updatesProvider} runs the list.` : ""} <a href="/privacy/">Privacy</a></p>
      <UpdatesForm />
    </section>
  );
}
