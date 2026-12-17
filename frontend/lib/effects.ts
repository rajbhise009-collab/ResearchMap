// Effect sizes extracted for a disagreement's two papers (backend/app/effectsize/publish.py writes
// library/<slug>/effects/<result slug>.json only where something was extracted). Server side, at build time.
import { readFromLibrary } from "./data";
import type { LibraryManifest } from "./types";

export interface EffectField { value: unknown; source_sentence: string; status: "reported" | "not reported" | "not yet verified"; note?: string | null }
export interface EffectCheck { name: string; ok: boolean; detail: string }
export interface EffectRecord {
  paper_id: string; claim_text: string; input_source: "abstract" | "fulltext"; model: string;
  fields: Record<string, EffectField>; checks: EffectCheck[]; verification: "verified" | "not yet verified" | "not reported";
}
export interface EffectPair { a: EffectRecord | null; b: EffectRecord | null }

export function readEffects(lib: LibraryManifest, slug: string): EffectPair | null {
  try { return readFromLibrary<EffectPair>(lib, `effects/${slug}.json`); } catch { return null; }
}
