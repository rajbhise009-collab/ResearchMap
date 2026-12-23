

def test_open_questions_say_when_newer_papers_were_not_compared():
    from backend.app.api import language
    cav = [{"code": "newer_papers_not_compared"}, {"code": "corpus_relative"}]
    a, b = language.caveats_for({"scorer": "orphaned_future_work", "caveats": cav, "library_papers": 551,
                                 "uncompared_papers": 3})
    assert "3 newer matches" in a["label"] and "yet: 3." in a["text"]
    assert b["text"].startswith("None of the papers we compared") and "551 papers" in b["text"]
    (c,) = language.caveats_for({"scorer": "orphaned_future_work", "caveats": cav[1:], "library_papers": 551})
    assert c["text"].startswith("Nothing in this library")
