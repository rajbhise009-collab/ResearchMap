"use client";
// The browser-only Watch list loads when it scrolls near the screen, not with the page.
import dynamic from "next/dynamic";
import { useEffect, useRef, useState } from "react";

const WatchBar = dynamic(() => import("./WatchBar"), { ssr: false });

export default function WatchLazy() {
  const box = useRef<HTMLDivElement>(null);
  const [near, setNear] = useState(false);
  useEffect(() => {
    const el = box.current;
    if (!el || typeof IntersectionObserver === "undefined") { setNear(true); return; }
    const io = new IntersectionObserver((es) => { if (es.some((e) => e.isIntersecting)) { setNear(true); io.disconnect(); } }, { rootMargin: "300px" });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  return <div ref={box} className="watch-slot">{near ? <WatchBar /> : null}</div>;
}
