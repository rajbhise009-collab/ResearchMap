import Link from "next/link";

/** "Check this record yourself": the ten-minute guide, carrying the record's id. One link, the same words on every record. */
export function CheckLink({ id }: { id: string }) {
  return <Link prefetch={false} className="lp-link" href={`/check/?record=${encodeURIComponent(id)}`}>Check this record yourself</Link>;
}
