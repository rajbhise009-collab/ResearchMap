import "../components/pages.css";   // styles for every page except home (first paint)
import { pageMeta } from "../../lib/meta";
import { site } from "../../lib/site";
import { contactContent } from "../../lib/contact";
import { requestMailto } from "../components/RequestLink";
import { icon, P } from "../components/navItems";

export const metadata = pageMeta({
  title: "Contact",
  description: `How to reach the ${site.siteName} project, report a problem with a result, or suggest a subject for a new library.`,
  path: "/contact/",
});

// Each way in opens the reader's own email app with the subject and the useful questions filled in. Nothing is sent from the page.
const mail = (subject: string, lines: string[]) =>
  `mailto:${site.contactEmail}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(lines.join("\n\n") + "\n")}`;
const WAYS: Array<{ icon: string; title: string; text: string; action: string; href: string }> = [
  { icon: P.accuracy, title: "Report a problem", text: "A result that looks wrong, a claim a paper does not make, or a broken link.",
    action: "Report a problem", href: mail("Problem on ResearchMap", ["Page address:", "What looks wrong:", "What the paper says, if you know:"]) },
  { icon: P.libraries, title: "Ask for a library or a brief", text: "Name a subject you would like mapped, or a question you would like checked.",
    action: "Request a library or brief", href: requestMailto("contact page") },
  { icon: P.overview, title: "Schools and groups", text: "You would like to use ResearchMap with a class, a school or a research group.",
    action: "Write to us", href: mail("ResearchMap for a school or group", ["School or group:", "Your role:", "Who would use it, and for what:", "Subjects you would need:"]) },
];

export default function Contact() {
  const { lines, none } = contactContent(site);
  return (
    <article className="trust contact">
      <h1>Contact</h1>
      <p className="lede">
        Found a result that looks wrong, a broken link, or a subject you would like a library
        for? Please tell us.
      </p>
      {none ? (
        <p>{none}</p>
      ) : (
        <ul>
          {lines.map((l) => (
            <li key={l.href}>{l.lead} <a href={l.href}>{l.label}</a></li>
          ))}
        </ul>
      )}
      {!none && (
        <ul className="ways">
          {WAYS.map((w) => (
            <li key={w.title}>
              <span className="cap-ic">{icon(w.icon)}</span>
              <h2>{w.title}</h2>
              <p>{w.text}</p>
              <a className="btn" href={w.href}>{w.action}</a>
            </li>
          ))}
        </ul>
      )}
      {(site.authorName || site.affiliation) && (
        <p className="small muted">
          {[site.authorName, site.affiliation].filter(Boolean).join(" · ")}
        </p>
      )}
      {!none && (
        <p className="small muted">When reporting a result, the page address is the most useful
          thing to include.</p>
      )}
    </article>
  );
}
