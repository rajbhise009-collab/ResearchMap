import { coins } from "../../lib/coins";
import type { PaperLike } from "../../lib/exports";

/** One source paper, for Zotero and similar tools (lib/coins.ts). Nothing is shown. */
export default function Coins({ paper }: { paper: PaperLike }) {
  const v = coins(paper);
  return v ? <span className="Z3988" title={v} aria-hidden="true" /> : null;
}
