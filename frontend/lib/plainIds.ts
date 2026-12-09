/** Text from the data as a reader should see it: an internal paper id
 *  ("openalex:W123", "openalex:W123:f1") becomes the plain paper id ("W123").
 *  No Node imports: usable in client components too. */
export function plain(text: string | null | undefined): string {
  return (text || "").replace(/\bopenalex:(W\d+)(?::[a-z]\d+)?/gi, "$1");
}
