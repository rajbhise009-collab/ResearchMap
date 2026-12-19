"use client";
import Link from "next/link";
import { useLibraryData } from "../components/useLibraryData";
import type { MatrixData } from "../components/EvidenceMatrix";
import MatrixExplorer from "../components/MatrixExplorer";
import { LoadingCards } from "../components/States";

// The heading and the explanation are in the page from the first paint; only the table waits for the library's data.
export default function MatrixClient() {
  const res = useLibraryData<MatrixData>("matrix.json");
  const lib = res.state === "ready" ? res.library : null;
  const q = lib ? `?lib=${encodeURIComponent(lib.slug)}` : "";
  return (
    <article className="doc">
      <div className="hero">
        <div className="eyebrow"><Link prefetch={false} href={`/library/${q}`}>The library</Link> · Evidence matrix</div>
        <h1>Evidence matrix{lib ? <span className="h1-lib"> · {lib.name}</span> : null}</h1>
        <p className="lede">
          Each row is a paper and each column a finding this library lists. A cell says how the paper relates
          to the finding: the finding rests on it, it is one side of a disagreement, or it partly addresses an
          open question. Built from the library&apos;s own records; nothing here is a new judgement.
        </p>
      </div>
      {lib?.not_advice_note && <p className="not-advice" role="note"><strong>Note:</strong> {lib.not_advice_note}</p>}
      {res.state === "loading" && <LoadingCards label="Loading the evidence matrix…" detail />}
      {res.state !== "loading" && res.state !== "ready" && <p>The evidence matrix could not be loaded.</p>}
      {res.state === "ready" && <MatrixExplorer m={res.data} libQuery={q} />}
    </article>
  );
}
