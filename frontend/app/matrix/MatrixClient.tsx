"use client";
import Link from "next/link";
import { useLibraryData } from "../components/useLibraryData";
import EvidenceMatrix, { type MatrixData } from "../components/EvidenceMatrix";
import { LoadingCards } from "../components/States";

export default function MatrixClient() {
  const res = useLibraryData<MatrixData>("matrix.json");
  if (res.state === "loading") return <LoadingCards label="Loading the evidence matrix…" detail />;
  if (res.state !== "ready") return <p>The evidence matrix could not be loaded.</p>;
  const lib = res.library;
  const q = lib ? `?lib=${encodeURIComponent(lib.slug)}` : "";
  return (
    <article className="doc">
      <div className="hero">
        <div className="eyebrow"><Link href={`/library/${q}`}>The library</Link> · Evidence matrix</div>
        <h1>{lib?.name ?? "Evidence matrix"}</h1>
        <p className="lede">
          Each row is a paper and each column a finding this library lists. A cell says how the paper relates
          to the finding: the finding rests on it, it is one side of a disagreement, or it partly addresses an
          open question. Built from the library&apos;s own records; nothing here is a new judgement.
        </p>
      </div>
      {lib?.not_advice_note && <p className="not-advice" role="note"><strong>Note:</strong> {lib.not_advice_note}</p>}
      <EvidenceMatrix m={res.data} caption={`Papers against findings, ${lib?.short_name ?? "this library"}`} libQuery={q} headingLevel={2} />
    </article>
  );
}
