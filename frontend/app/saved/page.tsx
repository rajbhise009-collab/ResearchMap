import "../components/pages.css";
import { pageMeta } from "../../lib/meta";
import DocLayout from "../components/DocLayout";
import SavedClient from "./SavedClient";

export const metadata = pageMeta({
  title: "Saved",
  description: "The questions you watch, kept in this browser only, with what changed in each since you started watching.",
  path: "/saved/",
});

export default function Saved() {
  return (
    <DocLayout><article className="trust">
      <h1>Saved</h1>
      <p className="lede">The questions you watch, and what changed in each since you started. The list is kept in this
        browser only; nothing is sent anywhere, and there is no account.</p>
      <SavedClient />
    </article></DocLayout>
  );
}
