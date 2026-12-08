"""Corrections monitor: Crossref update notices per paper DOI, appended once
as dated events; polite batching; a failed request never stops the rest."""
from __future__ import annotations

import json

from backend.app.corpus import corrections as C


def _pub(tmp_path, dois):
    pub = tmp_path / "pub"
    pub.mkdir()
    (pub / "libraries.json").write_text(json.dumps({"libraries": [{"slug": "lib", "snapshot_path": "/data"}]}))
    (pub / "papers.json").write_text(json.dumps({"items": [
        {"wid": f"W{i}", "doi": f"https://doi.org/{d}"} for i, d in enumerate(dois)]}))
    return pub


class Fake:
    def __init__(self, notices, fail_on=None):
        self.n, self.calls, self.fail_on = notices, [], fail_on

    def notices(self, dois):
        self.calls.append(list(dois))
        if self.fail_on and self.fail_on in dois:
            raise RuntimeError("503")
        return [n for n in self.n if any(u["DOI"].lower() in dois for u in n["update-to"])]


NOTICE = {"DOI": "10.9/notice", "title": ["Retraction: x"], "update-to": [
    {"DOI": "10.1/A", "type": "retraction", "updated": {"date-parts": [[2018, 6, 13]]}}]}


def test_events_are_dated_appended_once_and_counted(tmp_path):
    pub, d = _pub(tmp_path, ["10.1/a", "10.1/b", "10.1/c"]), tmp_path / "corr"
    st = C.check(Fake([NOTICE]), pub=pub, d=d, today="2026-12-08", batch=2)
    assert st["papers_with_doi"] == 3 and st["requests"] == 2 and st["new_events"] == 1
    ev = C.load(d)
    assert ev == [{"doi": "10.1/a", "wid": "W0", "libraries": ["lib"], "update_type": "retraction",
                   "notice_doi": "10.9/notice", "notice_title": "Retraction: x", "notice_date": "2018-06-13",
                   "first_seen": "2026-12-08", "source": "Crossref"}]
    before = (d / "events.jsonl").read_text()
    st2 = C.check(Fake([NOTICE]), pub=pub, d=d, today="2026-12-15", batch=2)
    assert st2["new_events"] == 0 and (d / "events.jsonl").read_text() == before     # seen once, never rewritten
    assert st2["by_type"] == {"retraction": 1} and C.for_paper("openalex:W0", d)[0]["notice_date"] == "2018-06-13"


def test_a_failed_request_is_reported_and_the_rest_still_run(tmp_path):
    pub, d = _pub(tmp_path, ["10.1/a", "10.1/b", "10.1/c"]), tmp_path / "corr"
    f = Fake([NOTICE], fail_on="10.1/c")
    st = C.check(f, pub=pub, d=d, today="2026-12-08", batch=2)
    assert len(f.calls) == 2 and st["errors"] and st["new_events"] == 1


def test_the_committed_record_is_well_formed():
    ev = C.load()
    assert ev and all(e["source"] == "Crossref" and e["first_seen"] and e["doi"] for e in ev)
    assert len({(e["doi"], e["notice_doi"], e["update_type"]) for e in ev}) == len(ev)
    st = json.loads((C.DIR / "state.json").read_text())
    assert st["events_total"] == len(ev)
