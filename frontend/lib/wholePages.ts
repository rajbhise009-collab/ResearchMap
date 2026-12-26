// Paper, question-record and result pages (10,000 of them) open as whole pages, by a plain browser visit. The other pages
// change in place through Next, which needs a second copy of each page's content (its .txt page data); for these three
// kinds that copy alone was a third of the site, so the build leaves it out (scripts/trim-export.mjs).
const WHOLE = /(?:^|\/)(?:paper|q|gap)\/[^/]+\/?$/;

export const isWholePage = (pathname: string): boolean => WHOLE.test(pathname);

/** The address of such a page with its closing slash (without it the host answers with a redirect first). */
export function wholePageUrl(u: URL): string {
  return (u.pathname.endsWith("/") ? u.pathname : u.pathname + "/") + u.search + u.hash;
}
