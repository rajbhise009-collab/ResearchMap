"use client";
// Result page -> question record id (public/data/questions/by-result.json),
// fetched once per page load and shared by every result card.
import { useEffect, useState } from "react";
import { asset } from "./basePath";

let cache: Promise<Record<string, string>> | null = null;
function load(): Promise<Record<string, string>> {
  if (!cache) {
    cache = fetch(asset("data/questions/by-result.json"))
      .then((r) => (r.ok ? r.json() : {}))
      .catch(() => ({}));
  }
  return cache;
}

export function useRecordFor(resultPath: string): string | null {
  const [qid, setQid] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    load().then((m) => { if (live) setQid(m[resultPath] ?? null); });
    return () => { live = false; };
  }, [resultPath]);
  return qid;
}

/** The whole result-path -> question-record-id map (loaded once, shared). */
export function useRecordMap(): Record<string, string> {
  const [m, setM] = useState<Record<string, string>>({});
  useEffect(() => {
    let live = true;
    load().then((x) => { if (live) setM(x); });
    return () => { live = false; };
  }, []);
  return m;
}
