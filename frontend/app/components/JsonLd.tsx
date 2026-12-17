// Structured data for search engines, built at build time from the page's own data. Only fields that exist are written;
// "<" is escaped so no value can close the script tag.
export default function JsonLd({ data }: { data: Record<string, unknown> }) {
  return <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(data).replace(/</g, "\\u003c") }} />;
}
