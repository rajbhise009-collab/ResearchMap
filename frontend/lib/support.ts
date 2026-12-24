// A library note's support sentence ("If you or a young person you know is struggling, talk to …") is shown on its own
// line with real weight, on that library's pages and its records. The text is split at sentence boundaries only: every
// word stays as written.
const SUPPORT_SENTENCE = /struggling|support service|helpline/i;
export function splitSupport(note: string): { rest: string; support: string } {
  const sentences = note.split(/(?<=[.!?])\s+/);
  return {
    rest: sentences.filter((x) => !SUPPORT_SENTENCE.test(x)).join(" "),
    support: sentences.filter((x) => SUPPORT_SENTENCE.test(x)).join(" "),
  };
}
