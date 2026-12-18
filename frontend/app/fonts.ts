// Three self-hosted faces (no request leaves for a third party), latin subsets, licences in ./fonts:
//   Newsreader     headings (the page's voice)           not preloaded: a preload competes with the page's own JavaScript on a slow connection (papers LCP +0.35 s); it loads as soon as the CSS asks for it
//   JetBrains Mono IDs, DOIs, dates, counts, provenance  not preloaded: it is small text, swapped in
//   Inter          the interface (buttons, labels, navigation, tables), as the plan asks; not preloaded either
// The reading face for long text stays the serif stack (--font-serif in globals.css): the owner approved that look.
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

export const inter = localFont({
  src: [{ path: "./fonts/Inter-latin-variable.woff2", weight: "100 900", style: "normal" }],
  variable: "--rm-ui",
  display: "swap",
  preload: false,
  fallback: ["-apple-system", "BlinkMacSystemFont", "Segoe UI", "system-ui", "sans-serif"],
  adjustFontFallback: "Arial",
});
