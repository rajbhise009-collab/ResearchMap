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

export function generateStaticParams() {
  return getFindings().map((f) => ({ slug: f.slug }));
}

export function generateMetadata({ params }: { params: { slug: string } }): Metadata {
  const f = getFinding(params.slug);
  return pageMeta({
    title: clip(f.title, 90),
    description: clip(`A technical working note from the ${site.siteName} project: ${f.title}.`),
    path: `/findings/${params.slug}/`,
  });
}

export default function FindingPage({ params }: { params: { slug: string } }) {
  const f = getFinding(params.slug);
  const lang = getLanguage();
  return (
    <DocLayout>
      <Link href="/library/" className="crumb">← The library</Link>
      <p className="small"><CopyLink path={`/findings/${params.slug}/`} /></p>
      {/* These reports are raw working notes and read like it. Saying so is
          more honest than paraphrasing them into something they are not. */}
      <Caveat label="A technical note" style={{ marginBottom: "2rem" }}>{lang.ui.findings_are_technical}</Caveat>
      <article className="md">
        <ReactMarkdown remarkPlugins={[remarkGfm]}>{f.markdown}</ReactMarkdown>
      </article>
    </DocLayout>
  );
}
