"use client";
// Verification labels (data/provenance labels, written by backend/app/provenance/labels.py): one small file, read
// once per page load and shared. A result that is not in it is Machine-generated (the default).
import { useEffect, useState } from "react";
import { asset } from "./basePath";

export interface LabelsIndex {
  names: string[];                 // the four labels, weakest to strongest
  definitions: string[];           // one line each, same order
  pending_note: string;
  items: Record<string, [number, string | null, string | null]>;   // result slug -> [label, set on, queued for review on]
}
export interface LabelOf { index: number; name: string; since: string | null; pending: string | null }

/** The default label and its meaning, the same as in the file (test_export_size.py). Enough for text that is always
 *  Machine-generated, without fetching the file. */
export const FALLBACK: LabelsIndex = {
  names: ["Machine-generated", "Machine-checked", "Researcher-reviewed", "Independently validated"],
  definitions: ["Made by a language model reading the papers, or by code from what it read. No check of it is recorded.", "", "", ""],
  pending_note: "Queued for a person to audit; not yet read by a person.", items: {},
};

let cache: Promise<LabelsIndex> | null = null;
function load(): Promise<LabelsIndex> {
  if (!cache) {
    cache = fetch(asset("data/labels-index.json")).then((r) => (r.ok ? r.json() : FALLBACK)).catch(() => FALLBACK);
  }
  return cache;
}

export function labelOf(ix: LabelsIndex, slug: string): LabelOf {
  const v = ix.items[slug];
  const index = v ? v[0] : 0;
  return { index, name: ix.names[index], since: v ? v[1] : null, pending: v ? v[2] : null };
}

export function useLabels(): LabelsIndex {
  const [ix, setIx] = useState<LabelsIndex>(FALLBACK);
  useEffect(() => {
    let live = true;
    load().then((x) => { if (live) setIx(x); });
    return () => { live = false; };
  }, []);
  return ix;
}

/** Label names in the URL: `label=machine-checked`. */
export const labelKey = (name: string) => name.toLowerCase().replace(/\s+/g, "-");
