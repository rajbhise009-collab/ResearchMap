import "../components/pages.css";   // styles for every page except home (first paint)
import { getLanguage, getSiteFacts } from "../../lib/data";
import GapsPageClient from "./GapsPageClient";
import { pageMeta } from "../../lib/meta";

export const metadata = pageMeta({
  title: "What we found: questions, limits, disagreements",
  description: "Every open question, recurring limit and apparent disagreement found in the selected library, each with the papers behind it and how much evidence there is.",
  path: "/gaps/",
});

export default function GapsPage() {
  return <GapsPageClient lang={getLanguage()} facts={getSiteFacts().libraries} />;
}
