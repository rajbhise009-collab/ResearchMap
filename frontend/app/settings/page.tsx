import "../components/pages.css";
import { pageMeta } from "../../lib/meta";
import DocLayout from "../components/DocLayout";
import SettingsClient from "./SettingsClient";

export const metadata = pageMeta({
  title: "Settings",
  description: "Theme, the library you start in, and everything this site keeps in your browser, with a way to clear it.",
  path: "/settings/",
});

export default function Settings() {
  return (
    <DocLayout><article className="trust">
      <h1>Settings</h1>
      <p className="lede">There is no account. These choices are kept in this browser only, and you can clear them
        all at the bottom of this page.</p>
      <SettingsClient />
    </article></DocLayout>
  );
}
