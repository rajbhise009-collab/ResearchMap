import Link from "next/link";
import StatusLine from "./StatusLine";
import { plain } from "../../lib/records";
import type { LinkedRecord } from "../../lib/related";

/** Question records as plain links, each with its status in words. */
export default function RecordLinks({ items }: { items: LinkedRecord[] }) {
  return (
    <ul className="more-from">{items.map((x) => (
      <li key={x.qid}><StatusLine status={x.status} /><br /><Link prefetch={false} className="lit" href={`/q/${x.qid}/`} title={x.titleFull}>{plain(x.title)}</Link></li>))}</ul>
  );
}
