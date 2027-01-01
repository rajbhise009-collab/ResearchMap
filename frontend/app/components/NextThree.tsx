// The end of a paper or topic page: up to three related places to go, in place of the general "Where next" list.
import Link from "next/link";

export interface Step { href: string; title: string; note: string }

export default function NextThree({ steps }: { steps: Step[] }) {
  return (
    <section className="keep-exploring next-three" aria-labelledby="next-three-h">
      <h2 id="next-three-h">Where next</h2>
      <div className="keep-grid">
        {steps.slice(0, 3).map((s) => (
          <Link prefetch={false} key={s.href} className="keep-card" href={s.href}><strong>{s.title}</strong><span>{s.note}</span></Link>
        ))}
      </div>
    </section>
  );
}

export const IDEA_STEP: Step = { href: "/briefs/", title: "Check your own research idea",
  note: "Describe it, and see matching questions, disagreements, limits and papers. It runs in your browser." };
