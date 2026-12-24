import { getLibraries } from "../lib/data";
import NotFoundBody from "./components/NotFoundBody";
import type { Metadata } from "next";
import { site } from "../lib/site";

export const metadata: Metadata = {
  title: { absolute: `Page not found — ${site.siteName}` },
  description: "This page does not exist. Search the libraries, read the questions, or report the broken link.",
  robots: { index: false, follow: true },
};

export default function NotFound() {
  const libs = getLibraries().libraries.map((l) => ({ slug: l.slug, name: l.name, n_papers: l.n_papers }));
  return <NotFoundBody libraries={libs} />;
}
