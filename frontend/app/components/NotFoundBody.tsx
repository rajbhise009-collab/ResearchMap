// On-brand "not found" body shared by the 404 page and by detail pages
// whose id cannot be found in any library. No hooks: usable from server
// and client components alike.
import Link from "next/link";
import { reportMailto } from "./RequestLink";

export default function NotFoundBody({ libraries, what = "page" }: {
  libraries: Array<{ slug: string; name: string; n_papers?: number }>;
  what?: string;
}) {
  return (
    <div className="notfound">
      <div className="eyebrow">404 · Not found</div>
      <h1>That {what} isn&apos;t here.</h1>
      <p>
        Nothing on the site has this address. It may be mistyped, or a link may be wrong. The papers and
        questions are all still here.
      </p>
      <p>
        <Link prefetch={false} href="/" className="go-back"><span aria-hidden>←</span> Search a library</Link>
      </p>
      <ul>
        <li><Link prefetch={false} href="/questions/">Browse every question</Link></li>
        <li><Link prefetch={false} href="/papers/">Find a paper</Link></li>
        <li><a href={reportMailto()}>Tell us about a broken link</a> <span className="small muted">(opens an email with a short form)</span></li>
      </ul>
      {libraries.length > 0 && (
        <>
          <p className="small muted" style={{ marginTop: "var(--s-5)" }}>Or open a library:</p>
          <ul className="small">
            {libraries.map((l) => (
              <li key={l.slug}>
                <Link prefetch={false} href={`/?lib=${encodeURIComponent(l.slug)}`}>{l.name}</Link>
                {typeof l.n_papers === "number" && <span className="muted"> ({l.n_papers} papers)</span>}
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}
