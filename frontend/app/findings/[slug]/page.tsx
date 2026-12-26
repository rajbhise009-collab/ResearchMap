import "../../components/pages.css";   // styles for every page except home (first paint)
import Link from "next/link";
import type { Metadata } from "next";
import { pageMeta, clip } from "../../../lib/meta";
import { site } from "../../../lib/site";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { getFindings, getFinding, getLanguage } from "../../../lib/data";
import { Caveat } from "../../components/plain";
import CopyLink from "../../components/CopyLink";
import DocLayout from "../../components/DocLayout";

// a wide table scrolls sideways on a phone: a labelled scroll region a keyboard can reach (Firefox does not make one
// focusable on its own; axe's scrollable-region-focusable)
// numbered, so each region has its own name (axe's landmark-unique)
function mdComponents() {
  let n = 0;
  return {
    table: ({ node: _n, ...props }: React.ComponentPropsWithoutRef<"table"> & { node?: unknown }) => (
      <div className="table-scroll" role="region" aria-label={`Table ${++n} (scrolls sideways on a narrow screen)`} tabIndex={0}>
        <table {...props} />
      </div>
    ),
    // a blank corner cell ("| | before | after |") is not a header: an empty th reads as a nameless column (empty-table-header)
    th: ({ node: _n, children, ...props }: React.ComponentPropsWithoutRef<"th"> & { node?: unknown }) =>
      children == null || (typeof children === "string" && !children.trim())
        ? <td {...(props as React.ComponentPropsWithoutRef<"td">)} />
        : <th {...props}>{children}</th>,
  };
}

export function generateStaticParams() {
  return getFindings().map((f) => ({ slug: f.slug }));
}

export async function generateMetadata(props: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const params = await props.params;
  const f = getFinding(params.slug);
  return pageMeta({
    title: clip(f.title, 90),
    description: clip(`A technical working note from the ${site.siteName} project: ${f.title}.`),
    path: `/findings/${params.slug}/`,
  });
}

export default async function FindingPage(props: { params: Promise<{ slug: string }> }) {
  const params = await props.params;
  const f = getFinding(params.slug);
  const lang = getLanguage();
  return (
    <DocLayout>
      <Link prefetch={false} href="/library/" className="crumb">← The library</Link>
      <p className="small"><CopyLink path={`/findings/${params.slug}/`} /></p>
      {/* These reports are raw working notes and read like it. Saying so is
          more honest than paraphrasing them into something they are not. */}
      <Caveat label="A technical note" style={{ marginBottom: "2rem" }}>{lang.ui.findings_are_technical}</Caveat>
      <article className="md">
        <ReactMarkdown remarkPlugins={[remarkGfm]} components={mdComponents()}>{f.markdown}</ReactMarkdown>
      </article>
    </DocLayout>
  );
}
