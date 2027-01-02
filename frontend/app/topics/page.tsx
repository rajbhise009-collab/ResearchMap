import "../components/pages.css";
import "./topics.css";
import Link from "next/link";
import type { Metadata } from "next";
import { pageMeta } from "../../lib/meta";
import { TOPICS } from "../../lib/topics";
import CrumbsLd from "../components/CrumbsLd";

export const metadata: Metadata = pageMeta({
  title: "Short answers where studies disagree", path: "/topics/",
  description: "Questions people often ask about food, alcohol, screens and psychology, and what the papers in our library found, in their own words, with links.",
});

export default function TopicsPage() {
  return (
    <article className="rec topic">
      <CrumbsLd items={[["Home", "/"], ["Topics", "/topics/"]]} />
      <h1 className="rec-title">Questions where studies disagree</h1>
      <p>Each page gives a short answer, what the papers found in their own words, and what is still unknown.</p>
      <p><Link prefetch={false} href="/debate/">Find both sides for a debate, essay or class</Link></p>
      <ul className="topic-list">{TOPICS.map((t) => (
        <li key={t.slug}><Link prefetch={false} href={`/topics/${t.slug}/`}>{t.question}</Link><p className="small muted">{t.answer}</p></li>))}</ul>
    </article>
  );
}
