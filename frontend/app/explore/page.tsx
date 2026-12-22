import type { Metadata } from "next";
import Link from "next/link";
import { pageMeta } from "../../lib/meta";
import { getCoverage } from "../../lib/coverage";
import { PageHeader, StateBox } from "../components/ui-kit";
import ExploreClient from "./ExploreClient";

export const metadata: Metadata = pageMeta({
  title: "Explore the evidence: what each library covers",
  description: "A coverage map of every library: open questions, disagreements, recurring limits, full-text coverage and the limitations papers report. Empty means none in that library.",
  path: "/explore/",
});

export default function ExplorePage() {
  const cov = getCoverage();
  return (
    <div className="explore">
      <PageHeader kicker="Explore evidence · every library"
        title="What the evidence covers, and where it stops"
        lede={<>A count in every cell, from the published records. An empty cell means <strong>none in this corpus</strong>, not
          none in the world. Pick a cell to see what is behind it.</>}
        actions={<><Link prefetch={false} className="btn" href="/matrix/">Evidence matrix</Link><Link prefetch={false} className="btn btn-quiet" href="/questions/">All questions</Link></>} />
      <ExploreClient cov={cov} />
      <section className="pg-sec explore-gaps" aria-labelledby="ex-missing">
        <h2 id="ex-missing" className="pg-h">Not mapped yet</h2>
        <div className="card-grid">
          <StateBox kind="unavailable" title="Populations">Who was studied is recorded in each paper&rsquo;s own words where the
            study-design reading has run, and shown on its paper page. Almost every paper words it differently, so the descriptions are
            not grouped into a population column.</StateBox>
          <StateBox kind="unavailable" title="Methods as a grid">Methods are recorded per paper in the authors&rsquo; own words
            (almost every paper names a different one), so they are not grouped into columns. Each paper page lists its methods.</StateBox>
        </div>
      </section>
    </div>
  );
}
