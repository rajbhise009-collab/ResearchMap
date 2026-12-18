// A few paper titles arrive from OpenAlex with markup in them ("<i>Did Aristotle Use a Laptop?</i>…",
// "<tt>L2CEval</tt>…", "Q&amp;A"). As text they read as tags and escaped entities, so the tags are dropped and the
// entities decoded once. No DOM: usable at build time and in client components.
const NAMED: Record<string, string> = { amp: "&", lt: "<", gt: ">", quot: "\"", apos: "'", nbsp: " " };

export function cleanTitle(s: string | null | undefined): string {
  if (!s) return "";
  return s
    .replace(/<\/?[a-z][a-z0-9]*(\s[^<>]*)?>/gi, " ")
    .replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, (m, e: string) => {
      if (e[0] === "#") {
        const n = e[1] === "x" || e[1] === "X" ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10);
        // only a real code point (not a surrogate, not past U+10FFFF) is decoded; anything else stays as written
        return Number.isInteger(n) && n > 0 && n <= 0x10ffff && (n < 0xd800 || n > 0xdfff) ? String.fromCodePoint(n) : m;
      }
      return NAMED[e.toLowerCase()] ?? m;
    })
    .replace(/\s+/g, " ")
    .trim();
}
