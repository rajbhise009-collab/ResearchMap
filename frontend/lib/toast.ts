// A short confirmation for actions that would otherwise go silent (copy, cite, share, watch, theme).
// toast() paints at once (a custom event the Toaster listens for), so feedback lands well inside 100 ms.
export const TOAST_EVENT = "researchmap:toast";
export function toast(message: string, kind: "ok" | "info" | "warn" = "ok"): void {
  if (typeof window === "undefined") return;
  window.dispatchEvent(new CustomEvent(TOAST_EVENT, { detail: { message, kind } }));
}
