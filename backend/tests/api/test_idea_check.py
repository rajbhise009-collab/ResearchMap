"""The idea check on /briefs/ (frontend/lib/idea.ts): a described idea reaches the library it is about, an idea from another
subject is refused, and what is typed leaves the browser in no form.

These ideas are clear cases, so that the weekly run, which adds papers, does not trip over them: they guard against breaking the
matching and do not measure it. Measured once, on 2027-01-01, on ideas it had not been set on: 8 of 10 reached the right library, 2
were wrongly called not covered, none reached a wrong one, and 3 of 3 ideas from other subjects were refused."""
from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

from backend.tests.api.test_query_privacy import OUT, _free_port, _load

REPO = Path(__file__).resolve().parents[3]
FRONTEND = REPO / "frontend"
PUBLIC = FRONTEND / "public"

COVERED = {
    "Does using ChatGPT with a warning label make people trust its wrong answers less?": "llm-calibration",
    "Will switching from butter to olive oil lower the risk of dying from heart disease in middle-aged men?": "diet-and-mortality",
    "I would like to measure if working from home three days a week changes team collaboration and output in software companies": "remote-work-productivity",
    "Is late night smartphone scrolling linked to poor sleep and depression among adolescents in India?": "social-media-teen-mental-health",
    "Can changing the default option to green electricity increase uptake by households?": "nudge-effectiveness",
    "Older adults told that memory declines with age: do they then do worse on memory tests?": "stereotype-threat",
    "auditing credit scoring algorithms for racial bias when protected attributes are missing": "ml-fairness",
    "Does red wine protect the brain from dementia or do healthier people simply drink a little?": "moderate-drinking-health",
    "Teachers who believe ability is fixed: do their pupils lose motivation?": "growth-mindset",
    "Sugary breakfast cereals, food processing and the risk of obesity and type 2 diabetes in children": "ultra-processed-foods-health",
    "Do people make worse choices after resisting temptation, and does sugar restore willpower?": "ego-depletion",
}
OTHER_SUBJECTS = ["Designing a cheaper battery for electric buses using sodium instead of lithium",
                  "How do migrating birds navigate at night over the ocean?",
                  "The causes of the French Revolution in provincial newspapers",
                  "Breeding drought tolerant wheat varieties with CRISPR gene editing",
                  "How black holes lose mass and whether gravitational waves reveal it"]
TOO_SHORT = ["memory", "I want to study the effect of"]

HARNESS = r"""
const fs = require("fs"); const path = require("path");
const [pub, ideas] = process.argv.slice(2);
let fetched = [];
global.fetch = async (url) => { const f = path.join(pub, String(url).split("?")[0]); fetched.push(String(url));
  return { ok: fs.existsSync(f), status: 200, json: async () => JSON.parse(fs.readFileSync(f, "utf8")) }; };
const { checkIdea, pickLibraries, FIT } = require("./idea.js");
(async () => {
  const libs = JSON.parse(fs.readFileSync(path.join(pub, "data/libraries.json"), "utf8")).libraries;
  const out = {};
  for (const q of JSON.parse(ideas)) {
    const r = await checkIdea(libs, q, () => true);
    const rows = (k) => (r[k] || []).map((x) => ({ kind: x.gap.consumer.kind_id, verdict: x.gap.consumer.verdict ?? null, words: x.words }));
    out[q] = { kind: r.kind, edge: !!r.edge, libs: (r.libs || []).map((l) => l.slug), open: rows("open"), disagree: rows("disagree"), limits: rows("limits"),
      papers: (r.papers || []).map((x) => ({ wid: x.paper.wid, words: x.words })) };
  }
  const rule = (fit) => { const r = pickLibraries(["a", "b"].map((lib, i) => ({ lib, about: fit - i * 0.01, together: 1, matches: [] }))); return { edge: r.edge, picked: r.picked.map((p) => p.lib) }; };
  out["edge rule"] = rule((FIT.edge + FIT.covers) / 2); out["covers rule"] = rule(FIT.covers * 1.5);
  process.stdout.write(JSON.stringify(out));
})();
"""


@pytest.fixture(scope="module")
def checked():
    if not shutil.which("node") or not (FRONTEND / "node_modules" / "typescript").exists():
        pytest.skip("needs node and the frontend's TypeScript compiler")
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([str(FRONTEND / "node_modules" / ".bin" / "tsc"), "lib/idea.ts", "--outDir", tmp, "--module", "commonjs", "--target", "es2022",
                        "--moduleResolution", "node", "--skipLibCheck", "--jsx", "react-jsx", "--esModuleInterop"],
                       cwd=FRONTEND, check=False, capture_output=True, timeout=180)
        js = next(Path(tmp).rglob("idea.js"))
        (js.parent / "harness.js").write_text(HARNESS)
        r = subprocess.run(["node", "harness.js", str(PUBLIC), json.dumps([*COVERED, *OTHER_SUBJECTS, *TOO_SHORT, *EDGES])], cwd=js.parent, check=True,
                           capture_output=True, text=True, timeout=120)
    return json.loads(r.stdout)


def test_an_idea_reaches_the_library_it_is_about(checked):
    missed = {q: checked[q]["libs"] for q, lib in COVERED.items() if lib not in checked[q]["libs"]}
    assert not missed, missed
    for q in COVERED:
        assert len(checked[q]["papers"]) >= 3, q


EDGES = ["Will paying teachers more improve pupils' test scores in poor districts?", "Do employee stock options make people work harder at start-ups?",
         "Does moving house as a child affect school grades?"]


def test_an_idea_at_the_edge_gets_one_subject_and_at_most_three_papers(checked):
    """Which ideas land there moves with the data, so an idea is held to this only when it does. The rule itself is checked on made-up rows."""
    assert checked["edge rule"] == {"edge": True, "picked": ["a"]} and checked["covers rule"] == {"edge": False, "picked": ["a", "b"]}
    rows = [r for q, r in checked.items() if q in EDGES and r["edge"]]
    for r in rows:
        assert len(r["libs"]) == 1 and 1 <= len(r["papers"]) <= 3 and not (r["open"] or r["disagree"] or r["limits"])


def test_an_idea_from_another_subject_is_refused(checked):
    assert {q: checked[q]["kind"] for q in OTHER_SUBJECTS} == {q: "none" for q in OTHER_SUBJECTS}


def test_a_few_words_are_asked_for_more(checked):
    assert {checked[q]["kind"] for q in TOO_SHORT} == {"short"}


def test_each_list_holds_only_its_own_kind_and_says_why(checked):
    for q in COVERED:
        r = checked[q]
        assert all(x["kind"] == "unfollowed_future_work" for x in r["open"]), q
        # a pair that was set aside or never checked is not a disagreement
        assert all(x["kind"] == "disagreement" and x["verdict"] == "genuine" for x in r["disagree"]), q
        assert all(x["kind"] == "unaddressed_limitation" for x in r["limits"]), q
        for x in [*r["open"], *r["disagree"], *r["limits"], *r["papers"]]:
            assert len(x["words"]) >= 2 and all(w in q.lower() for w in x["words"]), (q, x)       # one shared word is never enough
        assert len({p["wid"] for p in r["papers"]}) == len(r["papers"])


def test_the_idea_never_leaves_the_browser():
    if not OUT.exists():
        pytest.skip("no production build (frontend/out); run `npm run build` first")
    try:
        import playwright.sync_api  # noqa: F401
    except ImportError:
        pytest.skip("Playwright is not installed")
    port = _free_port()
    srv = subprocess.Popen([sys.executable, str(REPO / "tools" / "qa" / "serve.py"), str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(40):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.25).close()
                break
            except OSError:
                time.sleep(0.25)
        try:
            r = _load().idea_check(f"http://127.0.0.1:{port}", os.environ.get("AXE_PATH"))
        except Exception as e:  # noqa: BLE001
            if "Executable doesn't exist" in str(e):
                pytest.skip("Playwright's Chromium is not installed")
            raise
    finally:
        srv.terminate()
    assert r["leaks"] == []
    assert r["requests_while_typing"] == []
    assert r["read_by_both"] and r["part_read"] == []      # a library is read whole or not at all: never by the words typed
    # no form and no name: nothing can post the text or put it in the address; no spelling service reads it
    assert r["box"] == {"name": None, "inForm": False, "spellcheck": False, "autocomplete": "off"}
    assert r["verdict"] == "found" and set(r["groups"]) == {"idea-open", "idea-disagree", "idea-limits", "idea-papers"}
    assert r["dead_links"] == [] and r["printed"] and r["copied"]
    assert set(r["files"]) == {"researchmap-idea-check.bib", "researchmap-idea-check.ris"}
    n = r["groups"]["idea-papers"]
    assert len(re.findall(r"^@", r["files"]["researchmap-idea-check.bib"], re.M)) == n == r["files"]["researchmap-idea-check.ris"].count("TY  - ")
    assert r["width"][0] <= r["width"][1]                         # nothing wider than a phone
    assert r.get("axe", []) == []
