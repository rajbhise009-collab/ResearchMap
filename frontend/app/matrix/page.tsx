import "../components/pages.css";
import type { Metadata } from "next";
import { pageMeta } from "../../lib/meta";
import MatrixClient from "./MatrixClient";

export const metadata: Metadata = pageMeta({
  title: "Evidence matrix",
  description: "Which papers each finding rests on, and where papers disagree, for the selected library.",
  path: "/matrix/",
});

export default function MatrixPage() {
  return <MatrixClient />;
}
