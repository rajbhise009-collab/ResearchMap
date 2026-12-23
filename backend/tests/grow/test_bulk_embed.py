"""embed_claims: a failure keeps what was paid for, and a re-run asks only for the rest."""
import json
from types import SimpleNamespace as NS

import pytest

from backend.app.corpus import multi_domain_reason as R
from backend.app.extraction import spend_gate
from backend.app.reasoning import library_corpus as L


class Client:
    BATCH = 2

    def __init__(self, fail_after=None):
        self.asked, self.fail_after = [], fail_after

    def embed(self, texts):
        if self.fail_after is not None and len(self.asked) >= self.fail_after:
            raise RuntimeError("network")
        self.asked += texts
        return [[1.0, 0.0]] * len(texts)


def test_resume_pays_once(monkeypatch, tmp_path):
    claims = [NS(id=f"c{i}", text=f"claim {i}") for i in range(5)]
    monkeypatch.setattr(L, "load_loaded_corpus", lambda s: NS(extractions={"p": NS(claims=claims)}))
    monkeypatch.setattr(R, "_embedding_cache_path", lambda s: tmp_path / "r" / "claim_embeddings.json")
    monkeypatch.setattr(spend_gate, "preflight", lambda **k: {})
    a = Client(fail_after=2)
    with pytest.raises(RuntimeError, match="network"):
        L.embed_claims("x", dry_run=False, client=a)
    assert len(json.loads((tmp_path / "r" / "claim_embeddings.json").read_text())) == 2
    b = Client()
    L.embed_claims("x", dry_run=False, client=b)
    assert b.asked == ["claim 2", "claim 3", "claim 4"]
    assert L.embed_claims("x", dry_run=True)["to_embed"] == 0
