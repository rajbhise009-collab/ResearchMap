import { splitSupport } from "../../lib/support";

/** A library's own note ("not medical advice …") and, on the health libraries that have one, its support line on a line
 *  of its own. Shown on the library's pages and on its records. Nothing when the library has no note. */
export default function LibraryNote({ note }: { note: string | null | undefined }) {
  if (!note) return null;
  const { rest, support } = splitSupport(note);
  return (
    <p className="not-advice" role="note"><strong>Note:</strong> {rest}
      {support && <> <strong className="support-line">{support}</strong></>}</p>
  );
}
