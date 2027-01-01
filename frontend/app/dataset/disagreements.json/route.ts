// disagreements.json: the records that stand, in our own words (lib/disagreementData.ts). /dataset/ makes the CSV from it in the
// browser: no .csv file is ever deployed (backend/tests/api/test_public_surface.py).
import { disagreementRows } from "../../../lib/disagreementData";

export const dynamic = "force-static";

export function GET(): Response {
  return new Response(JSON.stringify(disagreementRows(), null, 1), { headers: { "Content-Type": "application/json; charset=utf-8" } });
}
