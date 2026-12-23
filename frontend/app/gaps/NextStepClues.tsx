"use client";
// Next steps papers suggested that are not open questions, but may still be worth following: partly taken up by a later
// paper, or with too few later papers in the library to judge (backend/app/api/clues.py). Listed, never counted as results.
import Link from "next/link";
import Capped from "../components/Capped";
import { useLibraryData } from "../components/useLibraryData";

interface Paper { wid: string; title: string; year: number | null }
interface CluesFile {
  partly: Array<{ id: string; text: string; paper: Paper; by: Array<Paper & { found: string }> }>;
  too_few: Array<{ id: string; text: string; paper: Paper; near: number }>;
}

export default function NextStepClues({ counts, suffix }: { counts: { partly: number; too_few: number }; suffix: string }) {
  const res = useLibraryData<CluesFile>("clues.json");
  if (res.state !== "ready" || counts.partly + counts.too_few === 0) return null;
  const { partly, too_few } = res.data;
  const link = (p: Paper) => <><Link prefetch={false} href={`/paper/${p.wid}/${suffix}`}>{p.title}</Link>{p.year ? ` (${p.year})` : ""}</>;
  return (
    <section className="block set-aside" id="more-leads">
      <h2>More leads from the papers ({partly.length + too_few.length})</h2>
      <p className="block-lede">
        Next steps these papers suggested that we cannot call open. They are not counted as results.
      </p>
      {partly.length > 0 && <>
        <h3>Partly taken up ({partly.length})</h3>
        <p>A later paper here found something on a related part of it, or on the same question in another setting. An AI matched them; we do not say what is left to answer.</p>
        <Capped total={partly.length} resetKey={suffix} noun={["lead", "leads"]}>
          <div className="cap-list">
            {partly.map((r) => (
              <div className="evidence-item" key={r.id}>
                <p style={{ margin: "0 0 var(--s-2)" }}><strong>{r.text}</strong></p>
                <div className="src"><span>Suggested in {link(r.paper)}</span></div>
                {r.by.slice(0, 2).map((b) => (
                  <p key={b.wid} style={{ margin: "var(--s-2) 0 0" }}>A later paper, {link(b)}: {b.found}</p>
                ))}
                {r.by.length > 2 && <p className="small muted" style={{ margin: "var(--s-2) 0 0" }}>
                  And {r.by.length - 2} more later {r.by.length === 3 ? "paper" : "papers"}.</p>}
              </div>
            ))}
          </div>
        </Capped>
      </>}
      {too_few.length > 0 && <>
        <h3>Too few later papers here to tell ({too_few.length})</h3>
        <p>We only call a question open when at least five later papers here work on closely related topics. These have fewer,
          so they may already be answered in papers we do not have.</p>
        <Capped total={too_few.length} resetKey={suffix} noun={["lead", "leads"]}>
          <div className="cap-list">
            {too_few.map((r) => (
              <div className="evidence-item" key={r.id}>
                <p style={{ margin: "0 0 var(--s-2)" }}><strong>{r.text}</strong></p>
                <div className="src"><span>Suggested in {link(r.paper)} · {r.near === 0 ? "no later paper" : r.near === 1 ? "1 later paper" : `${r.near} later papers`} here on a closely related topic</span></div>
              </div>
            ))}
          </div>
        </Capped>
      </>}
    </section>
  );
}
