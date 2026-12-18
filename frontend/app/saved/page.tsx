import "../components/pages.css";
import { pageMeta } from "../../lib/meta";
import DocLayout from "../components/DocLayout";
import SavedClient from "./SavedClient";

export const metadata = pageMeta({
  title: "Saved",
  description: "The questions you watch and what changed in each, plus everything this site keeps in your browser, with a way to clear it.",
  path: "/saved/",
});

export default function Saved() {
  return (
    <DocLayout><article className="trust">
      <h1>Saved</h1>
      <p className="lede">The questions you watch (and what changed in each since you started), the papers and searches you
        saved. The lists are kept in this browser only; nothing is sent anywhere, and there is no account. At the bottom:
        everything else this site keeps here, and a way to clear it.</p>
      <SavedClient />
    </article></DocLayout>
  );
}
