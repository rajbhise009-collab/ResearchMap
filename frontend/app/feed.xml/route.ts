// feed.xml: RSS 2.0, the newest disagreements and topic pages (lib/news.ts).
import { feedItems } from "../../lib/news";
import { absUrl, site } from "../../lib/site";

export const dynamic = "force-static";

const esc = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const day = (d: string) => new Date(`${d}T00:00:00Z`).toUTCString();
const NOTE = "Checked by AI, not by a person. Research preview, not yet validated.";

export function GET(): Response {
  const items = feedItems();
  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
<title>${esc(site.siteName)}: new disagreements and topic pages</title>
<link>${absUrl("/updates/")}</link>
<atom:link href="${absUrl("/feed.xml")}" rel="self" type="application/rss+xml"/>
<description>New pairs of papers that answer the same question differently, and new topic pages. ${NOTE}</description>
<language>en</language>
${items[0] ? `<lastBuildDate>${day(items[0].date)}</lastBuildDate>\n` : ""}${items.map((i) => `<item><title>${esc(i.title)}</title><link>${i.url}</link><guid isPermaLink="true">${i.url}</guid><pubDate>${day(i.date)}</pubDate><category>${i.kind}</category><description>${esc(`${i.text} ${NOTE}`)}</description></item>`).join("\n")}
</channel>
</rss>
`;
  return new Response(xml, { headers: { "Content-Type": "application/rss+xml; charset=utf-8" } });
}
