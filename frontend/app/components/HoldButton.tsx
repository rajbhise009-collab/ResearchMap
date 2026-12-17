"use client";
// Hold to confirm, used only for clearing what this browser keeps (saved questions, the remembered library, the
// theme). Press and hold for 1.2 s, with the mouse, a finger, or Space or Enter; letting go early cancels. A bar fills
// under the label (transform: scaleX, linear, because it measures time). Under reduced motion the bar still fills,
// since it is the only sign of progress, but nothing else moves. When done, the label says so for 2.4 s.
import { useEffect, useId, useRef, useState } from "react";

const HOLD_MS = 1200;

export default function HoldButton({ label, doneLabel, onConfirm, disabled = false }: {
  label: string; doneLabel: string; onConfirm: () => void; disabled?: boolean;
}) {
  const [phase, setPhase] = useState<"idle" | "holding" | "done">("idle");
  const hint = useId();
  const timer = useRef<number | null>(null);
  const bar = useRef<HTMLSpanElement>(null);
  const anim = useRef<Animation | null>(null);

  const cancel = () => {
    if (timer.current) { clearTimeout(timer.current); timer.current = null; }
    anim.current?.cancel(); anim.current = null;
    setPhase((p) => (p === "holding" ? "idle" : p));
  };
  const start = () => {
    if (disabled || phase !== "idle") return;
    setPhase("holding");
    anim.current = bar.current?.animate([{ transform: "scaleX(0)" }, { transform: "scaleX(1)" }],
                                        { duration: HOLD_MS, easing: "linear", fill: "forwards" }) ?? null;
    timer.current = window.setTimeout(() => {
      timer.current = null;
      onConfirm();
      setPhase("done");
      window.setTimeout(() => { anim.current?.cancel(); anim.current = null; setPhase("idle"); }, 2400);
    }, HOLD_MS);
  };
  useEffect(() => () => { if (timer.current) clearTimeout(timer.current); }, []);

  return (
    <button type="button" className="btn btn-quiet hold-btn" disabled={disabled} aria-describedby={hint}
            data-phase={phase}
            onPointerDown={(e) => { if (e.button === 0) { e.currentTarget.setPointerCapture(e.pointerId); start(); } }}
            onPointerUp={cancel} onPointerCancel={cancel} onPointerLeave={(e) => { if (!e.currentTarget.hasPointerCapture(e.pointerId)) cancel(); }}
            onKeyDown={(e) => { if ((e.key === " " || e.key === "Enter") && !e.repeat) { e.preventDefault(); start(); } }}
            onKeyUp={(e) => { if (e.key === " " || e.key === "Enter") cancel(); }}
            onBlur={cancel}
            onContextMenu={(e) => e.preventDefault()}>
      <span className="hold-fill" ref={bar} aria-hidden="true" />
      <span className="hold-label">{phase === "done" ? doneLabel : phase === "holding" ? "Keep holding…" : label}</span>
      <span id={hint} className="sr-only">Press and hold for about a second to confirm.</span>
    </button>
  );
}
