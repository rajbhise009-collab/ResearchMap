// Last step of `npm run build`: takes out page data nothing asks for.
//
// Next writes every page twice: index.html, and .txt files with the same content for changing pages in place. Paper,
// question and result pages are opened by a plain visit (lib/wholePages.ts), so their .txt files are never read. They were
// a third of the site. backend/tests/api/test_export_size.py fails if they come back or the export grows past its limit.
import { existsSync, readdirSync, rmSync, unlinkSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const OUT = join(dirname(fileURLToPath(import.meta.url)), "..", "out");
const KINDS = ["paper", "q", "gap"];
let files = 0, bytes = 0;

function trim(dir) {
  for (const e of readdirSync(dir, { withFileTypes: true })) {
    const p = join(dir, e.name);
    if (e.isDirectory()) trim(p);
    else if (e.name.endsWith(".txt")) { bytes += statSync(p).size; files += 1; unlinkSync(p); }
  }
}
for (const k of KINDS) if (existsSync(join(OUT, k))) trim(join(OUT, k));
// Next 16 also writes the 404 page as an ordinary page at /_not-found/, which would answer 200. The real one is 404.html.
rmSync(join(OUT, "_not-found"), { recursive: true, force: true });
console.log(`trim-export: ${files} page-data files (${Math.round(bytes / 1e6)} MB) left out of ${KINDS.join(", ")}`);
