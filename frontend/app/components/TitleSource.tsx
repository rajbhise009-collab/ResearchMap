/** Under a title written by AI (data/titles/): the paper's next step as our extraction recorded it, where there is one, and
 *  who wrote the title. No quote marks: an extraction is a close restatement, not always word for word.
 *  Nothing for a title that has no such mark. */
export default function TitleSource({ by, words }: { by?: "ai"; words?: string }) {
  if (by !== "ai") return null;
  return (
    <p className="small muted title-source">
      {words && <>In the paper&rsquo;s words: <span className="lit" data-from-paper="">{words}</span>{" · "}</>}
      Title written by AI
    </p>
  );
}
