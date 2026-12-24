// Three self-hosted faces (no request leaves for a third party), latin subsets, licences in ./fonts:
//   Newsreader     headings and reading text of 16 px and more, on every system (it used to be the reader's own Charter,
//                  which Windows and Android do not have)
//   Inter          the interface (buttons, labels, navigation, tables) and every text under 16 px
//   JetBrains Mono IDs, DOIs, dates, counts, provenance
// None is preloaded: a preload competes with the page's own JavaScript on a slow connection (papers LCP +0.35 s). Until a
// face arrives the text is set in a local font scaled to the same width and line height (next/font for Windows and Apple;
// "Newsreader Android" and "Inter Android" in globals.css), so nothing moves when it swaps in.
import localFont from "next/font/local";

export const newsreader = localFont({
  src: [{ path: "./fonts/Newsreader-latin-variable.woff2", weight: "200 800", style: "normal" }],
  variable: "--rm-display",
  display: "swap",
  preload: false,
  fallback: ["Newsreader Android", "Georgia", "serif"],
  adjustFontFallback: "Times New Roman",
});

export const jetbrainsMono = localFont({
  src: "./fonts/JetBrainsMono-latin-variable.woff2",
  variable: "--rm-mono",
  weight: "100 800",
  display: "swap",
  preload: false,
  fallback: ["ui-monospace", "SF Mono", "Menlo", "Consolas", "monospace"],
});

export const inter = localFont({
  src: [{ path: "./fonts/Inter-latin-variable.woff2", weight: "100 900", style: "normal" }],
  variable: "--rm-ui",
  display: "swap",
  preload: false,
  fallback: ["Inter Android", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "system-ui", "sans-serif"],
  adjustFontFallback: "Arial",
});
