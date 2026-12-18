"use client";
import { useEffect, useRef, useState } from "react";
import { TOAST_EVENT } from "../../lib/toast";

interface T { id: number; message: string; kind: string; out?: boolean }

/** One live region for short confirmations. Never covers the page's sticky actions (it sits above them on phones). */
export default function Toaster() {
  const [items, setItems] = useState<T[]>([]);
  const n = useRef(0);
  useEffect(() => {
    const on = (e: Event) => {
      const d = (e as CustomEvent<{ message: string; kind: string }>).detail;
      const id = ++n.current;
      setItems((xs) => [...xs.slice(-2), { id, message: d.message, kind: d.kind }]);
      // a short exit (150 ms, motion.css), then it goes
      setTimeout(() => setItems((xs) => xs.map((x) => (x.id === id ? { ...x, out: true } : x))), 3050);
      setTimeout(() => setItems((xs) => xs.filter((x) => x.id !== id)), 3200);
    };
    window.addEventListener(TOAST_EVENT, on);
    return () => window.removeEventListener(TOAST_EVENT, on);
  }, []);
  return (
    <div className="toaster" role="status" aria-live="polite" aria-atomic="false">
      {items.map((t) => <p key={t.id} className={`toast toast-${t.kind}`} data-toast="" data-out={t.out || undefined}>{t.message}</p>)}
    </div>
  );
}
