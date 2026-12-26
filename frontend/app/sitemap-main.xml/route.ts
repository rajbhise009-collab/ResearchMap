// sitemap-main.xml: the pages to read first (lib/mainPages.ts). /sitemap.xml stays complete.
import { mainPages } from "../../lib/mainPages";
import { absUrl } from "../../lib/site";

export const dynamic = "force-static";

export function GET(): Response {
  const urls = mainPages().map((p) => `<url><loc>${absUrl(p.path)}</loc>${p.changed ? `<lastmod>${p.changed}</lastmod>` : ""}</url>`);
  return new Response(`<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.join("\n")}\n</urlset>\n`,
    { headers: { "Content-Type": "application/xml" } });
}
