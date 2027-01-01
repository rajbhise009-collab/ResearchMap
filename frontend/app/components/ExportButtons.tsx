"use client";
// Export what is on screen (the rows as filtered and sorted) as CSV or JSON. The file is made in the browser.
import { download, toCSV } from "../../lib/saved";
import { toast } from "../../lib/toast";

export default function ExportButtons({ name, rows }: { name: string; rows: () => Array<Record<string, unknown>> | Promise<Array<Record<string, unknown>>> }) {
  const go = async (kind: "csv" | "json") => {
    let r: Array<Record<string, unknown>>;
    try { r = await rows(); } catch { toast("The list did not load, so nothing was exported. Try again.", "info"); return; }
    if (!r.length) { toast("Nothing on screen to export", "info"); return; }
    if (kind === "csv") download(`${name}.csv`, toCSV(r), "text/csv");
    else download(`${name}.json`, JSON.stringify(r, null, 2), "application/json");
    toast(`Exported ${r.length} ${r.length === 1 ? "row" : "rows"} as ${kind.toUpperCase()}`, "ok");
  };
  return (
    <span className="export-btns" role="group" aria-label="Export what is shown">
      <button type="button" className="btn btn-quiet" data-act="exported" onClick={() => go("csv")}>Export CSV</button>
      <button type="button" className="btn btn-quiet" data-act="exported" onClick={() => go("json")}>JSON</button>
    </span>
  );
}
