// The page's breadcrumb as structured data. Same names and links as the crumbs on the page (lib/crumbs.ts).
import JsonLd from "./JsonLd";
import { absUrl } from "../../lib/site";
import { SECTIONS, crumbLeaf } from "../../lib/crumbs";

export default function CrumbsLd({ items }: { items: Array<[name: string, path: string]> }) {
  return <JsonLd data={{ "@context": "https://schema.org", "@type": "BreadcrumbList",
    itemListElement: items.map(([name, path], i) => ({ "@type": "ListItem", position: i + 1, name, item: absUrl(path) })) }} />;
}

/** Home > section > this page's heading, for a page whose crumbs components/Crumbs.tsx draws. */
export function SectionCrumbsLd({ section, heading, path }: { section: string; heading: string; path: string }) {
  return <CrumbsLd items={[["Home", "/"], SECTIONS[section], [crumbLeaf(heading), path]]} />;
}
