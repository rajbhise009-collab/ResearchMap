"use client";
// The command palette is loaded when it is first asked for (Cmd/Ctrl+K, "/", the Quick search
// button, or a #palette address): nobody needs its code before then, so it stays out of every
// page's first load. The first request sets a flag the palette reads when it mounts, so the
// same keystroke or click still opens it.
import dynamic from "next/dynamic";
import { useEffect, useState } from "react";
import type { ComponentProps } from "react";
import type CommandPaletteType from "./CommandPalette";

const CommandPalette = dynamic(() => import("./CommandPalette"), { ssr: false });

function typingInField(): boolean {
  const el = document.activeElement as HTMLElement | null;
  return !!el && (el.tagName === "INPUT" || el.tagName === "TEXTAREA" || el.tagName === "SELECT" || el.isContentEditable);
}

export default function PaletteLoader(props: ComponentProps<typeof CommandPaletteType>) {
  const [armed, setArmed] = useState(false);
  useEffect(() => {
    if (armed) return;
    const w = window as Window & { __rmOpenPalette?: boolean };
    const arm = () => { w.__rmOpenPalette = true; setArmed(true); };
    const onKey = (e: KeyboardEvent) => {
      if (typingInField()) return;
      if ((e.key === "k" || e.key === "K") && (e.metaKey || e.ctrlKey)) { e.preventDefault(); arm(); }
      else if (e.key === "/" && !document.getElementById("ask-input")) { e.preventDefault(); arm(); }
    };
    window.addEventListener("keydown", onKey);
    window.addEventListener("researchmap:open-palette", arm);
    if (window.location.hash === "#palette") arm();
    return () => { window.removeEventListener("keydown", onKey); window.removeEventListener("researchmap:open-palette", arm); };
  }, [armed]);
  return armed ? <CommandPalette {...props} /> : null;
}
