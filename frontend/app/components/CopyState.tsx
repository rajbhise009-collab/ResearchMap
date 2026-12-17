// Copy and copied, as one icon that cross-fades with a short blur (motion.css .swap), so a copy button shows it
// worked without changing its width much. Decorative: the button's text and the toast say what happened.
export default function CopyState({ done }: { done: boolean }) {
  return (
    <span className="swap copy-state" aria-hidden="true">
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"
           strokeLinejoin="round" data-off={done ? "" : undefined}><rect x="9" y="9" width="12" height="12" rx="2" /><path d="M5 15V5a2 2 0 0 1 2-2h10" /></svg>
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round"
           strokeLinejoin="round" data-off={done ? undefined : ""}><path d="M5 12.5l4.5 4.5L19 7.5" /></svg>
    </span>
  );
}
