"use client";
// The site's wording (public/data/language.json) for client components on every page. It comes from one shared script
// (components/LangProvider.tsx) that the browser keeps, instead of being written into each of 10,000 pages.
import { createContext, useContext } from "react";
import type { LanguagePack } from "./types";

export const LangContext = createContext<LanguagePack | null>(null);

export function useLang(): LanguagePack {
  const lang = useContext(LangContext);
  if (!lang) throw new Error("useLang needs LangProvider (app/layout.tsx)");
  return lang;
}
