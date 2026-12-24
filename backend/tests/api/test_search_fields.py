"""Search over every library at once (frontend/lib/searchFields.ts): each library keeps its own honesty gate, so the
browser must show exactly the libraries that the Python twin says cover the words, and nothing for an off-topic query."""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from backend.app.api import search_index as S

FRONTEND = Path(__file__).resolve().parents[3] / "frontend"
PUBLIC = FRONTEND / "public"
COVERED = ["red meat and mortality", "demographic parity", "telecommuting", "does screen time cause depression in teens",
           "default options organ donation", "hallucination detection", "social media and teenage loneliness", "word embeddings",
           "why do language models sound confident when they're wrong", "math anxiety", "nudges", "publication bias"]
OFF_TOPIC = ["quantum error correction", "melanoma treatment", "best pizza in naples", "how do volcanoes erupt", "bitcoin price",
             # each of these passes some single library's gate, because its words are there, only never together
             "black holes", "capital of france", "dog training", "string theory"]
EDGE_AT_MOST = ["protein folding", "sleep apnea"]           # two mentions in one library: shown as "at the edge", not covered

TYPING_OFF = ["black holes~", "capital of france~", "string theory~"]                   # no Enter pressed, typing stopped
TYPING_ON = ["social media and teen~", "red meat and mort~", "ego deple~", "halluc~", "fair~"]

HARNESS = r"""
const fs = require("fs"); const path = require("path");
const [pub, queries] = process.argv.slice(2);
let fetched = [];
global.fetch = async (url) => { const f = path.join(pub, url); fetched.push(url);
  return { ok: fs.existsSync(f), status: 200, json: async () => JSON.parse(fs.readFileSync(f, "utf8")) }; };
const { searchFields } = require("./searchFields.js");
(async () => {
  const libs = JSON.parse(fs.readFileSync(path.join(pub, "data/libraries.json"), "utf8")).libraries;
  const out = {};
  for (const q of JSON.parse(queries)) {
    fetched = [];
    const half = q.endsWith("~");                         // "~": still typing, as the search box asks before Enter
    const r = await searchFields(libs, half ? q.slice(0, -1) : q, half ? { prefixLast: true } : { expandTrailing: true }, () => true);
    out[q] = { verdict: r.verdict, searched: r.searched, slices: fetched.filter((u) => u.includes("/search-index/")).length,
      groups: r.groups.map((g) => ({ slug: g.lib.slug, corrected: !!g.corrected, gaps: g.result.hits.filter((h) => h.type === "opportunity").length })) };
  }
  process.stdout.write(JSON.stringify(out));
})();
"""


@pytest.fixture(scope="module")
def browser():
    if not shutil.which("node") or not (FRONTEND / "node_modules" / "typescript").exists():
        pytest.skip("needs node and the frontend's TypeScript compiler")
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        subprocess.run([str(FRONTEND / "node_modules" / ".bin" / "tsc"), "lib/searchFields.ts", "--outDir", str(out), "--module",
                        "commonjs", "--target", "es2020", "--moduleResolution", "node", "--skipLibCheck", "--jsx", "preserve"],
                       cwd=FRONTEND, check=False, capture_output=True, timeout=180)
        js = next(out.rglob("searchFields.js"))
        (js.parent / "harness.js").write_text(HARNESS)
        r = subprocess.run(["node", "harness.js", str(PUBLIC), json.dumps(COVERED + OFF_TOPIC + EDGE_AT_MOST + TYPING_OFF + TYPING_ON)], cwd=js.parent, check=True,
                           capture_output=True, text=True, timeout=120)
    return json.loads(r.stdout)


@pytest.fixture(scope="module")
def indexes():
    libs = json.loads((PUBLIC / "data/libraries.json").read_text())["libraries"]
    return {l["slug"]: S.load(PUBLIC / l["snapshot_path"].lstrip("/") / "search-index.json") for l in libs}


def _together(ix, r) -> str:
    """The all-fields check, written again from its description: two of the ideas in one document, three times over."""
    known = r["known"]
    if r["verdict"] not in ("in_domain", "borderline") or len(set(known)) < 2 or any(f"{a}__{b}" in ix["idf"] for a, b in zip(known, known[1:])):
        return r["verdict"]
    syn = {S.tokenize(w)[0]: [S.tokenize(x)[0] for x in xs if S.tokenize(x)] for w, xs in ix["synonyms"].items() if S.tokenize(w)}
    ideas = [{t, *syn.get(t, [])} for t in set(known)]
    n = sum(sum(bool(i & d["terms"].keys()) for i in ideas) >= 2 for d in ix["docs"])
    return r["verdict"] if n >= 3 else "borderline" if n == 2 else "out_of_domain"


@pytest.mark.parametrize("q", COVERED)
def test_shows_exactly_the_libraries_that_pass_their_own_gate(browser, indexes, q):
    twin = {s: S.search(ix, q, 24, expand_trailing=True) for s, ix in indexes.items()}
    for s, r in twin.items():
        r["verdict"] = _together(indexes[s], r)
    passing = {s for s, r in twin.items() if r["verdict"] == "in_domain"} or {s for s, r in twin.items() if r["verdict"] == "borderline"}
    got = [g for g in browser[q]["groups"] if not g["corrected"]]
    assert {g["slug"] for g in got} == passing and len(got) == len(browser[q]["groups"])
    assert browser[q]["searched"] == len(indexes)
    counts = [g["gaps"] for g in got]
    assert counts == sorted(counts, reverse=True)          # most matching results first
    assert counts == [sum(h["type"] == "opportunity" for h in twin[g["slug"]]["hits"]) for g in got]


@pytest.mark.parametrize("q", OFF_TOPIC)
def test_an_off_topic_question_is_refused_by_every_library(browser, q):
    assert browser[q]["verdict"] == "out_of_domain" and browser[q]["groups"] == []


@pytest.mark.parametrize("q", EDGE_AT_MOST)
def test_a_passing_mention_is_never_called_covered(browser, q):
    assert browser[q]["verdict"] in ("borderline", "out_of_domain")


@pytest.mark.parametrize("q", TYPING_OFF)
def test_words_never_found_together_are_refused_before_enter_too(browser, q):
    assert browser[q]["verdict"] not in ("in_domain", "typing"), browser[q]


@pytest.mark.parametrize("q", TYPING_ON)
def test_a_half_typed_question_still_finds_its_library(browser, q):
    assert browser[q]["groups"] and browser[q]["verdict"] in ("in_domain", "typing"), browser[q]


def test_an_answer_to_enter_is_not_replaced_by_the_search_that_was_waiting_for_a_pause():
    ask = (FRONTEND / "app" / "components" / "Ask.tsx").read_text()
    wait = ask[ask.index("const t = setTimeout(() => {"):]
    assert wait.index("if (submitted.current === q) return;") < wait.index("runFields(q, { prefixLast: true }")
