"use client";
import { useEffect, useState } from "react";

/** The section being read: the last of `ids` whose top has passed the reading line (a third of the way down the
 *  window), or the first one above that. Worked out from positions, so it is right scrolling up as well as down. */
export function useScrollSpy(ids: string[]): string | null {
  const [active, setActive] = useState<string | null>(null);
  const key = ids.join("|");
  useEffect(() => {
    const list = key ? key.split("|") : [];
    if (!list.length) return;
    let frame = 0;
    const read = () => {
      frame = 0;
      const line = innerHeight / 3;
      let now = list[0];
      for (const id of list) {
        const el = document.getElementById(id);
        if (el && el.getBoundingClientRect().top <= line) now = id;
      }
      // the last section may be too short to reach the line: at the end of the page it is the one being read
      if (scrollY > 0 && innerHeight + scrollY >= document.documentElement.scrollHeight - 2) now = list[list.length - 1];
      setActive(now);
    };
    const onScroll = () => { if (!frame) frame = requestAnimationFrame(read); };
    read();
    addEventListener("scroll", onScroll, { passive: true });
    addEventListener("resize", onScroll);
    return () => { removeEventListener("scroll", onScroll); removeEventListener("resize", onScroll); cancelAnimationFrame(frame); };
  }, [key]);
  return active;
}
