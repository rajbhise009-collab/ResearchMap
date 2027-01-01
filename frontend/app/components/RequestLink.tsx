// "Request a library or brief": a plain mailto: link (works without
// JavaScript) to the contact address, with a prefilled subject and body.
import { site } from "../../lib/site";

/** An email to the site's one public address, opened in the reader's own app with these lines to fill in. */
export const mailto = (subject: string, lines: string[]): string =>
  `mailto:${site.contactEmail}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(lines.join("\n\n") + "\n")}`;

/** Report an error on any page. */
export const reportMailto = (): string =>
  mailto("Problem on ResearchMap", ["Page address:", "What looks wrong:", "What the paper says, if you know:"]);

/** For authors and publishers: put an abstract right, or have it taken off. */
export const abstractMailto = (): string =>
  mailto("Abstract on ResearchMap: correct or remove", ["Paper, or its page address:", "You are (author, publisher):", "What to correct, or that it should be removed:"]);

export function requestMailto(context?: string, topic?: string): string {
  const subject = topic ? `Request: a field on "${topic}"` : "Request: a field, a library or a brief";
  const body = [
    "Topic (the research area or library you would like):",
    ...(topic ? [topic] : [""]),
    "",
    "Your role (for example student, researcher, journalist):",
    "",
    "Your question:",
    "",
    ...(context ? ["", `(Sent from the ${context} on research-map.com)`] : []),
  ].join("\n");
  return `mailto:${site.contactEmail}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
}

export default function RequestLink({ context, label = "Request a library or brief" }: {
  context?: string; label?: string;
}) {
  return (
    <p className="request-link-wrap">
      <a className="btn request-link" href={requestMailto(context)}>{label}</a>
      <span className="small muted"> Opens your email app, addressed to {site.contactEmail}.</span>
    </p>
  );
}
