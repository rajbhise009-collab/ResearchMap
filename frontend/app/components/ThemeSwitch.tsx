"use client";
import { useEffect, useState } from "react";
import { currentTheme, toggleTheme } from "../../lib/theme";
import { toast } from "../../lib/toast";

/** The manual light/dark switch in the nav. Pressed = dark. */
export default function ThemeSwitch() {
  const [dark, setDark] = useState(false);
  useEffect(() => {
    const sync = () => setDark(currentTheme() === "dark");
    sync();
    window.addEventListener("researchmap:theme", sync);
    const mq = matchMedia("(prefers-color-scheme: dark)");
    mq.addEventListener("change", sync);
    return () => { window.removeEventListener("researchmap:theme", sync); mq.removeEventListener("change", sync); };
  }, []);
  return (
    <button type="button" className="theme-switch" aria-pressed={dark} onClick={() => { toggleTheme(); toast(currentTheme() === "dark" ? "Dark theme (map room)" : "Light theme (survey paper)", "info"); }}
            aria-label={dark ? "Dark theme on. Switch to light" : "Light theme on. Switch to dark"}
            title={dark ? "Switch to the light theme" : "Switch to the dark theme"}>
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9"
           strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        {dark ? <><circle cx="12" cy="12" r="4" /><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6l1.4 1.4M17 17l1.4 1.4M5.6 18.4 7 17M17 7l1.4-1.4" /></>
              : <path d="M20 14.5A8.5 8.5 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5Z" />}
      </svg>
    </button>
  );
}
