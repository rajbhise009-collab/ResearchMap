// disagreements.csv: the records that stand, in our own words (lib/disagreementData.ts).
import { disagreementCsv } from "../../../lib/disagreementData";

export const dynamic = "force-static";

export function GET(): Response {
  return new Response(disagreementCsv(), { headers: { "Content-Type": "text/csv; charset=utf-8" } });
}
