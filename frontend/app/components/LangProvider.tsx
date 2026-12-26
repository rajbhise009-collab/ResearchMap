"use client";
import type { ReactNode } from "react";
import pack from "../../public/data/language.json";
import { LangContext } from "../../lib/lang";
import type { LanguagePack } from "../../lib/types";

export default function LangProvider({ children }: { children: ReactNode }) {
  return <LangContext.Provider value={pack as unknown as LanguagePack}>{children}</LangContext.Provider>;
}
