"use client";
import { useState } from "react";
import { downloadText, toCsv } from "../../lib/exports";

/** Reads the JSON file and saves it as a CSV file. Without JavaScript the JSON link beside it still works. */
export default function CsvButton({ file, columns }: { file: string; columns: string[] }) {
  const [failed, setFailed] = useState(false);
  const save = async () => {
    try {
      const r = await fetch(file);
      if (!r.ok) throw new Error(String(r.status));
      const rows = (await r.json()) as Array<Record<string, string>>;
      downloadText("researchmap-disagreements.csv", "text/csv", toCsv(columns, rows.map((row) => columns.map((c) => row[c] ?? ""))));
      setFailed(false);
    } catch { setFailed(true); }
  };
  return (
    <>
      <button type="button" className="cite-btn" data-act="exported" onClick={save}>Download the CSV</button>
      {failed && <span role="alert"> The file did not load. Check your connection and try again.</span>}
    </>
  );
}
