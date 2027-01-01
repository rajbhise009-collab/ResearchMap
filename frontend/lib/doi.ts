// DOIs arrive in several forms ("10.x/y", "https://doi.org/10.x/y",
// "doi:10.x/y"). Links and exports always use the bare DOI.

/** DOIs our sources record that doi.org does not know (tools/qa/link_check.py dois, 2027-01-01; data/link_fixes.json, kept equal by
 *  backend/tests/test_link_check.py). Shown as text on the paper's page; never a link, never exported. */
export const UNREGISTERED_DOIS = new Set([
  "10.7352/ijsp2015.46.137", "10.5555/3295222.3295388", "10.2568/yum.v4i2.1050", "10.29120/ijpsw.v17i2.910",
  "10.35335/mantik.v10i3.7491", "10.48204/rea.v5n2.11806", "10.33579/retii.v21iabdimas.6799", "10.46773/1h47ec22",
  "10.23969/jp.v11i4.78528", "10.66592/jistm.1.1.107", "10.35631/aijbes.830031",
]);

/** The DOI as recorded, without its prefix, whether or not doi.org knows it. */
export function recordedDoi(doi: string | null | undefined): string | null {
  if (!doi) return null;
  return doi.trim().replace(/^https?:\/\/(dx\.)?doi\.org\//i, "").replace(/^doi:\s*/i, "") || null;
}

export function bareDoi(doi: string | null | undefined): string | null {
  const d = recordedDoi(doi);
  return d && !UNREGISTERED_DOIS.has(d.toLowerCase()) ? d : null;
}

export function doiUrl(doi: string | null | undefined): string | null {
  const d = bareDoi(doi);
  return d ? `https://doi.org/${d}` : null;
}
