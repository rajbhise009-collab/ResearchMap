"use client";
// Run a remembered search again: the words go to the library page through this tab's hand-off (lib/handoff.ts), never
// the address, and the page runs them on arrival.
import Link from "next/link";
import type { ReactNode } from "react";
import { handOffQuery } from "../../lib/handoff";

export default function RunSearch({ q, lib, children }: { q: string; lib?: string; children: ReactNode }) {
  return <Link prefetch={false} href={`/library/${lib ? `${lib}/` : ""}`} onClick={() => handOffQuery(q)}>{children}</Link>;
}
