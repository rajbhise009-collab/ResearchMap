"""IndexNow (tools/indexnow/submit.py, .github/workflows/indexnow.yml): only pages whose content changed, only addresses in
the live sitemap, at most 10,000 a request, no secrets. No network: every request is replaced."""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[2]
WF = REPO / ".github" / "workflows" / "indexnow.yml"
spec = importlib.util.spec_from_file_location("indexnow_submit", REPO / "tools" / "indexnow" / "submit.py")
sub = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sub)
BASE = "https://www.example.org"


def test_the_key_file_is_there_and_holds_its_own_name():
    k = sub.key()
    assert re.fullmatch(r"[0-9a-f]{32}", k) and (REPO / "frontend" / "public" / f"{k}.txt").read_text() == k


def test_changed_files_become_their_own_pages_and_nothing_else():
    d = "frontend/public/data/"
    got = sub.pages_for([d + "paper/W12.json", d + "library/ego-depletion/paper/W34.json", d + "questions/QAB12CD3.json",
                         d + "library/ego-depletion/opportunity/opp-a.json", d + "library/ego-depletion/papers.json",
                         d + "questions/index.json", d + "search-index/x.json", "frontend/app/about/page.tsx", "frontend/app/page.tsx",
                         "frontend/app/q/[id]/page.tsx", "frontend/app/globals.css", "README.md"], "llm-calibration",
                        {"/gap/opp-a/": "QZZ99ZZ9"})
    assert got == {"/paper/W12/", "/paper/W34/", "/q/QAB12CD3/", "/gap/opp-a/", "/q/QZZ99ZZ9/", "/library/ego-depletion/",
                   "/papers/ego-depletion/", "/questions/", "/about/", "/"}


def test_a_default_library_file_belongs_to_the_default_library():
    assert sub.pages_for(["frontend/public/data/stats.json"], "llm-calibration", {}) == {"/library/llm-calibration/", "/papers/llm-calibration/"}


def _topics(**answers):
    rows = "".join(f'  {{\n    slug: "{s.replace("_", "-")}", library: "l",\n    answer: "{a}",\n  }},\n' for s, a in answers.items())
    return f"// note\nexport const TOPICS: Topic[] = [\n{rows}];\n\nexport const other = 1;\n"


def test_a_changed_topic_becomes_its_own_page_and_the_topics_list():
    old = _topics(a_one="x", b_two="y", c_three="z")
    assert sub.topic_pages(old, _topics(a_one="x", b_two="new", c_three="z")) == {"/topics/b-two/", "/topics/"}
    assert sub.topic_pages(old, _topics(a_one="x", b_two="y", c_three="new")) == {"/topics/c-three/", "/topics/"}
    assert sub.topic_pages(old, _topics(a_one="x", b_two="y")) == {"/topics/"}                       # one taken away
    assert sub.topic_pages("", old) == {"/topics/a-one/", "/topics/b-two/", "/topics/c-three/", "/topics/"}    # a new file
    assert sub.topic_pages(old, old.replace("// note", "// other").replace("other = 1", "other = 2")) == set()
    with pytest.raises(SystemExit, match="no topics"):
        sub.topic_pages(old, "export const TOPICS = [];")


def test_every_topic_in_the_real_file_is_found():
    text = (REPO / sub.TOPICS).read_text()
    slugs = re.findall(r'^    slug: "([^"]+)"', text, re.M)
    blocks = sub.topic_blocks(text)
    assert len(slugs) >= 10 and list(blocks) == slugs
    assert all("answer:" in b and "records:" in b for b in blocks.values())


class _Answer:
    def __init__(self, body=b"", status=200):
        self.body, self.status = body, status

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _run(monkeypatch, argv, sitemap, *, changed=(), key_live=True):
    sent = []

    def fake(req, timeout=0):
        url = req.full_url
        if url == sub.ENDPOINT:
            sent.append(json.loads(req.data))
            return _Answer(status=202)
        if url.endswith("/sitemap.xml"):
            return _Answer("".join(f"<loc>{u}</loc>" for u in sitemap).encode())
        if url.endswith(".txt"):
            return _Answer((sub.key() if key_live else "nothing").encode())
        raise AssertionError(url)
    monkeypatch.setattr(sub.urllib.request, "urlopen", fake)
    monkeypatch.setattr(sub, "site_url", lambda: BASE)
    monkeypatch.setattr(sub, "last_two_deploys", lambda *a: ("a" * 40, "b" * 40))
    monkeypatch.setattr(sub, "changed_files", lambda *a: list(changed))
    monkeypatch.setattr(sub.time, "sleep", lambda s: None)
    monkeypatch.setattr(sub.sys, "argv", ["submit.py", *argv])
    return sent


def test_only_changed_addresses_in_the_live_sitemap_are_sent(monkeypatch):
    sent = _run(monkeypatch, ["--changed"], [f"{BASE}/paper/W1/", f"{BASE}/paper/W2/", "https://example.org/paper/W3/"],
                changed=[f"frontend/public/data/paper/{w}.json" for w in ("W1", "W3", "W9")])
    assert sub.main() == 0
    assert [s["urlList"] for s in sent] == [[f"{BASE}/paper/W1/"]]
    assert sent[0]["host"] == "www.example.org" and sent[0]["keyLocation"] == f"{BASE}/{sub.key()}.txt"


def test_a_topic_change_is_sent_with_the_topics_list(monkeypatch):
    urls = [f"{BASE}/topics/", f"{BASE}/topics/a-one/", f"{BASE}/topics/b-two/", f"{BASE}/paper/W1/"]
    versions = {"a" * 40: _topics(a_one="x", b_two="y"), "b" * 40: _topics(a_one="x", b_two="new")}
    sent = _run(monkeypatch, ["--changed"], urls, changed=[sub.TOPICS])
    monkeypatch.setattr(sub, "file_at", lambda sha, path: versions[sha] if path == sub.TOPICS else "")
    assert sub.main() == 0
    assert [s["urlList"] for s in sent] == [[f"{BASE}/topics/", f"{BASE}/topics/b-two/"]]


def test_the_full_sitemap_goes_in_parts_of_ten_thousand(monkeypatch):
    sent = _run(monkeypatch, ["--full"], [f"{BASE}/paper/W{i}/" for i in range(10_173)])
    assert sub.main() == 0 and [len(s["urlList"]) for s in sent] == [10_000, 173]


def test_nothing_is_sent_when_nothing_changed_or_on_a_dry_run(monkeypatch):
    sent = _run(monkeypatch, ["--changed"], [f"{BASE}/"], changed=["frontend/app/globals.css"])
    assert sub.main() == 0 and sent == []
    sent = _run(monkeypatch, ["--full", "--dry-run"], [f"{BASE}/"])
    assert sub.main() == 0 and sent == []


def test_nothing_is_sent_before_the_key_file_is_live(monkeypatch):
    sent = _run(monkeypatch, ["--full"], [f"{BASE}/"], key_live=False)
    with pytest.raises(SystemExit, match="not live"):
        sub.main()
    assert sent == []


def test_a_refusal_fails_the_run(monkeypatch):
    monkeypatch.setattr(sub.urllib.request, "urlopen", lambda req, timeout=0: _Answer(status=429))
    with pytest.raises(SystemExit, match="429"):
        sub.submit(BASE, "k", [f"{BASE}/"])


def test_the_workflow_is_separate_read_only_and_has_no_secrets():
    text = WF.read_text()
    d = yaml.safe_load(text)
    assert set(d.get("on", d.get(True))) == {"deployment_status", "workflow_dispatch"}
    assert d["permissions"] == {"contents": "read", "deployments": "read"}
    assert "secrets." not in text
    assert "deployment_status.state == 'success'" in text and "deployment.environment == 'Production'" in text
    for uses in re.findall(r"uses:\s*(\S+)", text):
        assert re.fullmatch(r"[\w.-]+/[\w.-]+@[0-9a-f]{40}", uses), uses
    assert "${{" not in text.split("run:")[-1]      # nothing from the event is pasted into the shell
