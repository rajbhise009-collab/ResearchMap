import { STATUS, type StatusKey } from "../../lib/records";
import { Glyph } from "./Glyph";

/** The one Status component: a glyph and a word on every page, never colour alone. */
export default function StatusLine({ status, explain = false, detail }: { status: StatusKey; explain?: boolean; detail?: string }) {
  const s = STATUS[status];
  return (
    <>
      <span className={`status status-${status}`}>
        <Glyph shape={s.shape} />
        <span>{s.word}</span>
        {detail && <span className="st-sub"> {detail}</span>}
      </span>
      {explain && <p className="status-explain">{s.explain}</p>}
    </>
  );
}
