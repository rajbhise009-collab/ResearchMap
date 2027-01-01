"""/feed.xml and "New this week" (/updates/) hold only real, dated changes, newest first. Reads frontend/out."""
from __future__ import annotations

import datetime as dt
import html
import json
import re
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
OUT, DATA = REPO / "frontend" / "out", REPO / "frontend" / "public" / "data"
pytestmark = pytest.mark.skipif(not (OUT / "feed.xml").exists(), reason="frontend not built")
SITE = "https://www.research-map.com"


def _items() -> list[dict]:
    return [{c.tag: c.text for c in i} for i in ET.parse(OUT / "feed.xml").getroot().iter("item")]


def _record(qid: str) -> dict:
    return json.loads((DATA / "questions" / f"{qid}.json").read_text())


def test_every_item_is_a_page_with_a_real_date():
    items = _items()
    assert 10 <= len(items) <= 40 and len({i["guid"] for i in items}) == len(items)
    days = [parsedate_to_datetime(i["pubDate"]) for i in items]
    assert days == sorted(days, reverse=True)
    for i, day in zip(items, days):
        assert i["link"] == i["guid"] and i["link"].startswith(SITE) and (OUT / i["link"][len(SITE) + 1:] / "index.html").exists()
        assert "not yet validated" in i["description"] and "not by a person" in i["description"]
        if m := re.search(r"/q/(Q\w+)/", i["link"]):
            r = _record(m[1])
            assert r["verdict"] == "genuine" and r["status"] == "listed"
            assert day.date().isoformat() in {h["date"] for h in r["history"] if h["event"] == "audited"}
        else:
            page = (OUT / i["link"][len(SITE) + 1:] / "index.html").read_text()
            assert f'Published <time dateTime="{day.date().isoformat()}"' in page.replace("<!-- -->", "")


def test_new_this_week_lists_only_changes_of_that_week():
    page = (OUT / "updates" / "index.html").read_text().replace("<!-- -->", "")
    part = page[page.index("New this week</h2>"):page.index("What you get</h2>")]
    start, end = (dt.datetime.strptime(d, "%d %B %Y").date() for d in re.search(r"From (\d+ \w+ \d{4}) to (\d+ \w+ \d{4})", html.unescape(part)).groups())
    assert (end - start).days == 6
    assert re.findall(r"<li>", part)
    for qid in re.findall(r'href="/q/(Q\w+)/"', part):
        assert [h for h in _record(qid)["history"] if start.isoformat() <= (h["date"] or "") <= end.isoformat() and h["event"] in ("first listed", "status changed", "no longer listed")], qid


def test_every_page_points_to_the_feed():
    for page in ("index.html", "updates/index.html", "topics/index.html"):
        assert re.search(r'<link rel="alternate" type="application/rss\+xml"[^>]*href="[^"]*/feed.xml"', (OUT / page).read_text()), page
