// Email updates. A plain HTML form that posts straight to the mailing service, so it needs no script and this site
// never sees or stores the address. Until the service is set up (site.config.json) it is an email link instead.
import { site, UPDATES_FORM } from "../../lib/site";

export default function UpdatesForm() {
  if (!UPDATES_FORM) {
    const href = `mailto:${site.contactEmail}?subject=${encodeURIComponent("Send me ResearchMap updates")}`
      + `&body=${encodeURIComponent("Please send me new disagreements by email.\n\nSubjects I care about (optional):\n")}`;
    return (
      <p className="request-link-wrap">
        <a className="btn request-link" href={href}>Ask for updates by email</a>
        <span className="small muted"> Opens your email app, addressed to {site.contactEmail}.</span>
      </p>
    );
  }
  return (
    <form className="updates-form" action={UPDATES_FORM} method="post">
      <label>
        Your email address
        <input className="ctl-input" type="email" name={site.updatesFormField || "email"} required
          autoComplete="email" inputMode="email" spellCheck={false} />
      </label>
      <button className="btn" type="submit">Send me updates</button>
    </form>
  );
}
