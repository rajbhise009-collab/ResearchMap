// Two self-hosted faces (no request leaves for a third party), latin subsets, licences in ./fonts:
//   Newsreader     headings (the page's voice)           not preloaded: a preload competes with the page's own JavaScript on a slow connection (papers LCP +0.35 s); it loads as soon as the CSS asks for it
//   JetBrains Mono IDs, DOIs, dates, counts, provenance  not preloaded: it is small text, swapped in
// The body face stays the system serif stack (--font-serif in globals.css). Choices: docs/decisions.md.
import localFont from "next/font/local";

export const newsreader = localFont({
  src: [{ path: "./fonts/Newsreader-latin-variable.woff2", weight: "200 800", style: "normal" }],
  variable: "--rm-display",
  display: "swap",
  preload: false,
  fallback: ["Charter", "Iowan Old Style", "Georgia", "serif"],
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
