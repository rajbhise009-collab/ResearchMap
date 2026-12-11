// The two voices, self-hosted (no request leaves for a third party): Archivo
// (variable weight and width) speaks for ResearchMap, STIX Two Text speaks for
// what the papers say. Latin subsets only; both licences are in ./fonts.
import localFont from "next/font/local";

export const archivo = localFont({
  src: "./fonts/Archivo-latin-variable.woff2",
  variable: "--rm-archivo",
  display: "swap",
  weight: "100 900",
  declarations: [{ prop: "font-stretch", value: "62% 125%" }],
  fallback: ["system-ui", "sans-serif"],
});

export const stix = localFont({
  src: [
    { path: "./fonts/StixTwoText-latin-400.woff2", weight: "400", style: "normal" },
    { path: "./fonts/StixTwoText-latin-400-italic.woff2", weight: "400", style: "italic" },
  ],
  variable: "--rm-stix",
  display: "swap",
  fallback: ["Georgia", "serif"],
});
