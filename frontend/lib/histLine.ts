import { plain } from "./plainIds";
// A history line for a small card or list: no internal file names, the first sentence only. The record page keeps the
// whole line.
export function histLine(d: string, max = 140): string {
  const s = plain(d).replace(/\s*\([^)]*\.(?:jsonl?|py)\)/g, "")
    .replace(/\b1 more paper\(s\) now bear\b/g, "1 more paper now bears").replace(/\b1 paper\(s\)/g, "1 paper").replace(/\bpaper\(s\)/g, "papers");
  const first = s.split(/(?<=[.!?])\s+/)[0];
  return first.length > max ? first.slice(0, max - 3).replace(/\s+\S*$/, "") + "…" : first;
}
