/** Under a title written by AI (data/titles/): the paper's own sentence, where there is one, and who wrote the title.
 *  Nothing for a title that has no such mark. */
export default function TitleSource({ by, words }: { by?: "ai"; words?: string }) {
  if (by !== "ai") return null;
  return (
    <p className="small muted title-source">
      {words && <>In the paper&rsquo;s words: <span className="lit" data-from-paper="">&ldquo;{words}&rdquo;</span>{" · "}</>}
      Title written by AI
    </p>
  );
}
