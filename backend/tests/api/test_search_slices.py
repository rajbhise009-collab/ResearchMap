"""Sliced search indexes: Python round trip, FNV parity with the browser, and the browser's slice loading
(frontend/lib/slices.ts) giving exactly the results of the whole index."""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from backend.app.api import search_index as S

REPO = Path(__file__).resolve().parents[3]
FRONTEND = REPO / "frontend"
LIB = REPO / "frontend" / "public" / "data" / "library" / "ml-fairness" / "search-index.json"
QUERIES = ["fairness in hiring", "calibration across groups", "recidivism", "fairnes metrc", "health care algorithms",
           "alc", "differential privacy fairness", "word embeddings bias", "unrelated cooking recipes"]
TERMS = ["fairness", "équité", "recidiv", "a", "word__embed", "健康"]


@pytest.fixture(scope="module")
def full():
    return S.load(LIB)


def test_small_index_stays_one_file(tmp_path):
    full = S.load(REPO / "frontend" / "public" / "data" / "search-index.json")      # the smallest library
    assert S.write_index(tmp_path, full) == 0
    assert not (tmp_path / "search-index").exists() and json.loads((tmp_path / "search-index.json").read_text()) == full


def test_sliced_round_trip_and_same_search(tmp_path, full):
    n = S.write_index(tmp_path, full, site_dir="/data/library/x", slice_above=0)
    assert n >= 2 and len(list((tmp_path / "search-index").glob("*.json"))) == n
    man = json.loads((tmp_path / "search-index.json").read_text())
    assert man["slices"] == {"n": n, "dir": "/data/library/x/search-index"} and all(d["terms"] == {} for d in man["docs"])
    back = S.load(tmp_path / "search-index.json")
    assert back == full
    for q in QUERIES:
        assert S.search(back, q, 10) == S.search(full, q, 10)
    S.write_index(tmp_path, full, slice_above=10**9)                  # shrinking back removes stale slices
    assert not list((tmp_path / "search-index").glob("*.json"))


HARNESS = r"""
const fs = require("fs"); const path = require("path");
const [manPath, fullPath, sliceDir, queries, terms] = process.argv.slice(2);
global.fetch = async (url) => { const f = path.join(sliceDir, path.basename(url));
  return { ok: fs.existsSync(f), status: 200, json: async () => JSON.parse(fs.readFileSync(f, "utf8")) }; };
const { forgivingSearch } = require("./spell.js"); const { ensureSlices, fnv1a } = require("./slices.js");
(async () => {
  const man = JSON.parse(fs.readFileSync(manPath, "utf8")); const full = JSON.parse(fs.readFileSync(fullPath, "utf8"));
  const out = { hashes: {}, same: {}, loaded: 0 };
  for (const t of JSON.parse(terms)) out.hashes[t] = fnv1a(t);
  for (const q of JSON.parse(queries)) {
    const run = () => forgivingSearch(man, q, 12, { prefixLast: true });
    await ensureSlices(man, run);
    out.same[q] = JSON.stringify(run()) === JSON.stringify(forgivingSearch(full, q, 12, { prefixLast: true }));
  }
  out.loaded = man.__loaded ? man.__loaded.size : 0;
  process.stdout.write(JSON.stringify(out));
})();
"""


@pytest.mark.skipif(not shutil.which("node") or not (FRONTEND / "node_modules" / "typescript").exists(),
                    reason="needs node and the frontend's TypeScript compiler")
def test_browser_slices_match_whole_index(tmp_path, full, monkeypatch):
    monkeypatch.setattr(S, "SLICE_TARGET_BYTES", 5_000)                 # many small slices
    n = S.write_index(tmp_path, full, slice_above=0)
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        subprocess.run([str(FRONTEND / "node_modules" / ".bin" / "tsc"), "lib/slices.ts", "lib/spell.ts", "lib/search.ts",
                        "lib/types.ts", "lib/basePath.ts", "--outDir", str(out), "--module", "commonjs", "--target",
                        "es2020", "--moduleResolution", "node", "--skipLibCheck"],
                       cwd=FRONTEND, check=True, capture_output=True, timeout=180)
        (out / "harness.js").write_text(HARNESS)
        fp = out / "full.json"
        fp.write_text(json.dumps(full))
        r = subprocess.run(["node", "harness.js", str(tmp_path / "search-index.json"), str(fp), str(tmp_path / "search-index"),
                            json.dumps(QUERIES), json.dumps(TERMS)], cwd=out, check=True, capture_output=True, text=True,
                           timeout=120)
    res = json.loads(r.stdout)
    assert res["hashes"] == {t: S.fnv1a(t) for t in TERMS}
    assert all(res["same"].values()), [q for q, ok in res["same"].items() if not ok]
    assert n > 20 and 0 < res["loaded"] < n                           # only the needed slices were fetched
