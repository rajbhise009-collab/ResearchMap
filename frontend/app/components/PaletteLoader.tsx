"use client";
// The command palette is loaded when it is first asked for (Cmd/Ctrl+K, "/", the Quick search
// button, or a #palette address): nobody needs its code before then, so it stays out of every
// page's first load. The first request sets a flag the palette reads when it mounts, so the
// same keystroke or click still opens it, and anything typed while the code is still arriving is kept (window
// .__rmPaletteBuf) and handed to the palette's input when it mounts, so no first letter is lost.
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
    const w = window as Window & { __rmOpenPalette?: boolean; __rmPaletteBuf?: string; __rmPaletteReady?: boolean };
    const buffer = (e: KeyboardEvent) => {
      if (w.__rmPaletteReady || e.metaKey || e.ctrlKey || e.altKey) return;
      if (e.key.length === 1) { w.__rmPaletteBuf = (w.__rmPaletteBuf ?? "") + e.key; e.preventDefault(); }
      else if (e.key === "Backspace") { w.__rmPaletteBuf = (w.__rmPaletteBuf ?? "").slice(0, -1); e.preventDefault(); }
    };
    const arm = () => {
      w.__rmOpenPalette = true; w.__rmPaletteBuf = ""; w.__rmPaletteReady = false;
      window.addEventListener("keydown", buffer, true);
      setArmed(true);
    };
    const onKey = (e: KeyboardEvent) => {
      if (typingInField()) return;
      if ((e.key === "k" || e.key === "K") && (e.metaKey || e.ctrlKey)) { e.preventDefault(); arm(); }
      else if (e.key === "/" && !document.getElementById("ask-input")) { e.preventDefault(); arm(); }
    };
    // Start fetching the palette's code when the pointer reaches the Quick search button (or a finger touches it), so
    // the click that follows opens it without a wait.
    const warm = (e: Event) => { if ((e.target as Element | null)?.closest?.(".kbd-hint")) void import("./CommandPalette"); };
    document.addEventListener("pointerover", warm, true);
    document.addEventListener("focusin", warm, true);
    document.addEventListener("touchstart", warm, { capture: true, passive: true });
    window.addEventListener("keydown", onKey);
    window.addEventListener("researchmap:open-palette", arm);
    if (window.location.hash === "#palette") arm();
    return () => {
      document.removeEventListener("pointerover", warm, true); document.removeEventListener("focusin", warm, true);
      document.removeEventListener("touchstart", warm, true);
      window.removeEventListener("keydown", onKey); window.removeEventListener("researchmap:open-palette", arm);
    };
  }, [armed]);
  return armed ? <CommandPalette {...props} /> : null;
}
