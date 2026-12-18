"use client";
// Progressive disclosure for long reference pages (Accuracy, Method). Each h2 inside `scope` becomes a button that
// opens and closes the part below it (up to the next h2), so the page reads as a short list of questions first.
// The text is all in the static HTML: without JavaScript every part is simply open, and the browser's find, a link to
// a section (#id) or a screen reader's heading list still reach it (a linked or searched part opens itself).
// The first `open` parts start open, and so does any part inside a .fold-open (caveats: never tucked away). Opening fades the part in (opacity and a small rise, 280 ms); closing is instant.
import { useEffect } from "react";

export default function Fold({ scope, open = 1 }: { scope: string; open?: number }) {
  useEffect(() => {
    const root = document.querySelector<HTMLElement>(scope);
    if (!root || root.hasAttribute("data-fold")) return;
    const heads = [...root.querySelectorAll<HTMLHeadingElement>("h2")].filter((h) => !h.closest(".fold-skip"));
    const parts = heads.map((h, i) => {
      // the part: the siblings after the heading, up to the next heading (or the rest of its section)
      const body: HTMLElement[] = [];
      for (let n = h.nextElementSibling; n && n.tagName !== "H2" && !n.querySelector(":scope > h2"); n = n.nextElementSibling) {
        body.push(n as HTMLElement);
      }
      const btn = document.createElement("button");
      btn.type = "button"; btn.className = "fold-btn";
      while (h.firstChild) btn.appendChild(h.firstChild);
      const chev = document.createElement("span"); chev.className = "fold-chev"; chev.setAttribute("aria-hidden", "true");
      btn.appendChild(chev);
      h.appendChild(btn); h.classList.add("fold-h");
      const set = (on: boolean, animate: boolean) => {
        btn.setAttribute("aria-expanded", String(on));
        h.toggleAttribute("data-open", on);
        for (const b of body) {
          if (on) b.removeAttribute("hidden"); else b.setAttribute("hidden", "until-found");
          if (on && animate && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
            b.animate([{ opacity: 0, transform: "translateY(-4px)" }, { opacity: 1, transform: "none" }],
                      { duration: 280, easing: "cubic-bezier(0.22, 1, 0.36, 1)" });
          }
        }
      };
      set(i < open || !!h.closest(".fold-open"), false);
      btn.addEventListener("click", () => set(btn.getAttribute("aria-expanded") !== "true", true));
      return { h, body, set };
    });
    root.setAttribute("data-fold", "");
    // a link to a section (or to something inside one) opens it
    const reveal = () => {
      const id = decodeURIComponent(location.hash.slice(1));
      const t = id && document.getElementById(id);
      if (!t) return;
      const p = parts.find((x) => x.h.contains(t) || x.body.some((b) => b.contains(t)));
      if (p) { p.set(true, false); t.scrollIntoView({ block: "start" }); }
    };
    reveal();
    addEventListener("hashchange", reveal);
    // the browser's find-in-page: a part that holds a match opens (Chrome fires beforematch on hidden="until-found")
    for (const p of parts) for (const b of p.body) b.addEventListener("beforematch", () => p.set(true, false));
    return () => removeEventListener("hashchange", reveal);
  }, [scope, open]);
  return null;
}
