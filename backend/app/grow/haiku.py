"""Weekly growth on Claude Haiku 5.5 (owner decisions 2026-12-20 and 2026-12-22): the extraction batch only.

Same settings as the bulk run (config/bulk_grow.json, locked): medium effort, the fixed extraction schema,
abstract only, and the validation gate on every claim before anything is stored. Spend is guarded and
recorded on the Anthropic ledger. Follow-on checks, embeddings and queued builds stay on Gemini.
"""
from __future__ import annotations

import datetime as dt
import json

from backend.app.config import REPO_ROOT

EFFORT = "medium"
OUT_TOKENS = 1971            # measured, test 3: output per abstract paper at medium effort (as tools/grow/bulk_grow.py)
PAD = 1.5


def make_batch():
    from backend.app.extraction import anthropic_client as A
    from backend.app.models import PaperExtraction
    return A.AnthropicBatchClient(schema=A.strict_schema(PaperExtraction), effort=EFFORT)


def cost_inr(prompt: str) -> float:
    from backend.app.extraction import anthropic_money as M
    from backend.app.extraction.rate_limiter import estimate_tokens
    return M.request_cost_usd(estimate_tokens(prompt), OUT_TOKENS, M.config()) * M.FX_USD_TO_INR


def reserve_inr(target_papers: int) -> float:
    """Padded cost of reading one run's target: held back from the follow-on checks, inside the same per-run cap."""
    from backend.app.extraction import anthropic_money as M
    return target_papers * M.request_cost_usd(6000, OUT_TOKENS, M.config()) * M.FX_USD_TO_INR * PAD


def pending_inr() -> float:
    """Haiku batches submitted by weekly growth and not billed yet."""
    total = 0.0
    for p in sorted((REPO_ROOT / "data" / "domains").glob("*/grow/pending.json")):
        st = json.loads(p.read_text())
        if st.get("provider") == "anthropic" and not st.get("ledger_recorded"):
            total += float(st.get("projected_inr") or 0.0)
    return total


def guard(projected_inr: float, *, cap_inr: float) -> None:
    """The Anthropic money rule, with other unbilled batches counted as spent. Refuses like the Gemini gate."""
    from backend.app.extraction import anthropic_money as M
    from backend.app.extraction.spend_gate import SpendGateRefused
    padded = projected_inr * PAD
    try:
        M.guard((padded + pending_inr() * PAD) / M.FX_USD_TO_INR, pay=True, cap_inr=None)
        M.guard(padded / M.FX_USD_TO_INR, pay=True, cap_inr=cap_inr)
    except M.AnthropicSpendRefused as e:
        raise SpendGateRefused(f"Anthropic: {e}") from None


def results(batch, job, keys: list[str]) -> dict[str, tuple[str, dict]]:
    from backend.app.extraction import anthropic_client as A
    back = {A._custom_id(k): k for k in keys}
    return batch.results_with_usage(job, key_of=lambda c: back.get(c, c))


def record(with_usage: dict, slug: str) -> float:
    from backend.app.extraction import anthropic_client as A
    from backend.app.extraction import anthropic_money as M
    return M.record_batch(with_usage, stage=f"grow_extract_{slug}", model=A.cache_model_id()) * M.FX_USD_TO_INR


def gate_text(slug: str, text: str, paper, src: str, provider: str = "haiku") -> str | None:
    """Withhold claims whose numbers are not in the paper text; log them; return the gated extraction JSON."""
    from backend.app.quality import gate as G
    try:
        ext = json.loads(text)
    except json.JSONDecodeError:
        return None
    if not isinstance(ext, dict):
        return None
    body = " ".join(x for x in (paper.title, paper.abstract, paper.fulltext if src == "fulltext" else "") if x)
    ext, withheld = G.gate_claims(ext, body)
    G.log_withheld(REPO_ROOT / "data" / "domains" / slug / "withheld.jsonl", withheld,
                   run=dt.date.today().isoformat(), provider=provider)
    return json.dumps(ext)
