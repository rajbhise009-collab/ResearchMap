import "../components/pages.css";   // styles for every page except home (first paint)
import { pageMeta } from "../../lib/meta";
import { site, UPDATES_FORM } from "../../lib/site";
import DocLayout from "../components/DocLayout";

export const metadata = pageMeta({
  title: "Privacy",
  description: `Exactly what ${site.siteName} collects: anonymous page-view counts, and your email address only if you ask for updates. No cookies; searches run in your browser; downloads are made on your device.`,
  path: "/privacy/",
});

export default function Privacy() {
  return (
    <DocLayout><article className="trust">
      <h1>Privacy</h1>
      <p className="lede">The short version: we count page views, anonymously. We hold
        your email address only if you give it to us.</p>
      <h2>What is collected</h2>
      <ul>
        <li><strong>Page views, through Vercel Web Analytics.</strong> When this site is served
          from its public host, Vercel records which pages were viewed, roughly which country
          the visit came from, the site that linked here, and the browser and device type. It does not use cookies and does
          not identify or follow you across sites. Anything after the page&rsquo;s own address, such as the words of an old
          search link, is cut off first; only the library&rsquo;s name is kept.</li>
        {site.actionEvents && <li><strong>A few actions, through the same service.</strong> We count how often people use search or the idea check,
          open a library, a question, a source paper or a suggested next page, export, share, or send the updates form. We record the name of
          the action, the kind of page and, for a library, its name. Never what you type, your email address, or which paper or question it was.</li>}
        <li><strong>Your email address, only if you ask for updates.</strong> It is used to send
          them and for nothing else. {UPDATES_FORM
            ? <>The form on <a href="/updates/">Email updates</a>, which also stands near the end of topic pages, question pages
                and idea-check results, sends it to {site.updatesProvider}, the mailing service that keeps the list. That service may record whether an email is opened.
                Every email has an unsubscribe link.</>
            : <>You ask by writing to us from <a href="/updates/">Email updates</a>, and stop by replying
                to any email.</>}{" "}To have your address deleted, write
          to <a href={`mailto:${site.contactEmail}`}>{site.contactEmail}</a>.</li>
        <li>Nothing else. There are no accounts, no advertising and no other trackers.</li>
      </ul>
      <h2>What stays on your device</h2>
      <ul>
        <li><strong>Searches.</strong> What you type in the search box is matched against an
          index that is downloaded to your browser. The search text is not sent to any
          server. If you press &ldquo;Copy link to this search&rdquo;, the link you copy holds your
          search text after the # sign, a part of a link that browsers never send to a server; the
          site itself never puts your search text in the address bar.</li>
        <li><strong>Research ideas.</strong> What you type in the <a href="/briefs/">idea check</a> is matched in your browser, in
          the same way. It is not sent anywhere, not stored on your device, and never put in an address or a file name. Your browser
          does fetch the files of the libraries that match, whole, and if you copy or export the results, those of the papers listed. So a
          request can show which subjects or papers matched, but never your words.</li>
        <li><strong>Saved questions, papers and searches; recent searches if you turn them on.</strong> Kept in your
          browser&apos;s local storage so you can come back to them. A search is kept only when you save it or switch on
          recent searches on the Saved page (off by default). They never leave your device; the <a href="/saved/">Saved</a> page lists them and
          clears them.</li>
        <li><strong>Downloads.</strong> BibTeX, RIS, CSV and JSON files are generated in your browser.</li>
        <li><strong>Your library choice.</strong> The library you picked is remembered in your
          browser&apos;s local storage so the next visit opens it. It never leaves your
          device, and the site works the same if storage is blocked.</li>
      </ul>
      <h2>Links to other sites</h2>
      <p>Paper links go to publishers, doi.org and OpenAlex. Those sites have their own
        privacy policies.</p>
    </article></DocLayout>
  );
}
