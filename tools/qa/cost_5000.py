"""Cost to reach 5,000 papers: Haiku 5.5 batch vs Gemini 3.6 Flash (FREE, no calls).

  .venv/bin/python tools/qa/cost_5000.py

Reads the real Haiku token counts from data/qa/haiku/token_fit_summary.json
(tools/qa/token_fit.py) and the live library sizes from
frontend/public/data/libraries.json, then projects three stages per new paper:

  extraction        the v1.1.0 prompt on full text where held, else abstract
  population/outcome  the study-design prompt (population, outcome + 10 fields)
  effect sizes      the effect-size prompt; UPPER BOUND of one request per new
                    paper (today it runs only for disagreement papers, per claim)

Input tokens: Haiku = measured counts (mean per request, after 90K chunking).
Gemini = the repo's own projection rule (rate_limiter.estimate_tokens,
chars/3) on the same text, as every Gemini dry run does.
Output tokens: Haiku = stored answers re-counted with Haiku's tokenizer, x2 for
thinking (effort low; a pad, not a measurement). Gemini = pricing.py's
measured per-task figures including thinking.

Full-text share for new papers = the existing libraries' measured share.
Padding x1.5 (the repo's extraction padding). FX 84 INR/USD (ledger rate).
Writes docs/runs/haiku-cost-5000.md and data/qa/haiku/cost_5000.json.
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from backend.app.extraction import pricing as GP  # noqa: E402
from backend.app.extraction.spend_ledger import FX_USD_TO_INR  # noqa: E402
from backend.app.studydesign.extract import OUT_TOKENS as SD_OUT  # noqa: E402
from backend.app.effectsize.extract import OUT_TOKENS as ES_OUT  # noqa: E402

TARGET = 5000
PAD = 1.5
THINK = 2.0
HAIKU = {"batch": (0.05, 0.25), "standard": (0.10, 0.50)}           # <=100K-token prompts, $/MTok
GEMINI = {"batch": (GP.IN_PER_M * GP.BATCH_MULT, GP.OUT_PER_M * GP.BATCH_MULT), "standard": (GP.IN_PER_M, GP.OUT_PER_M)}


def main() -> int:
    s = json.loads((REPO / "data/qa/haiku/token_fit_summary.json").read_text())
    rows = [json.loads(line) for line in (REPO / "data/qa/haiku/token_counts.jsonl").read_text().splitlines() if line.strip()]
    libs = json.loads((REPO / "frontend/public/data/libraries.json").read_text())
    libs = libs if isinstance(libs, list) else libs.get("libraries", libs)
    live = {lib["slug"]: lib["n_papers"] for lib in libs}
    existing = sum(live.values())
    new = max(0, TARGET - existing)
    oh = s["overhead_tokens"]

    ex = [r for r in rows if r["kind"] == "existing" and r["library"] in live]
    ft = [r for r in ex if r["src"] == "fulltext"]
    ab = [r for r in ex if r["src"] == "abstract"]
    ft_share = len(ft) / len(ex)
    ex_stats = s["existing_fulltext"], s["existing_abstract"]
    # Haiku input per request after chunking, per source
    h_in_ft = ex_stats[0]["sum_input_tokens_after_chunking"] / max(1, ex_stats[0]["n"])
    h_in_ab = ex_stats[1]["sum_input_tokens_after_chunking"] / max(1, ex_stats[1]["n"])
    req_ft = ex_stats[0]["requests_after_chunking"] / max(1, ex_stats[0]["n"])
    text_ft = statistics.mean(max(0, r["tokens"] - oh["extraction"]) for r in ft) if ft else 0
    text_ab = statistics.mean(max(0, r["tokens"] - oh["extraction"]) for r in ab)
    chars_ft = statistics.mean(r["chars"] for r in ft) if ft else 0
    chars_ab = statistics.mean(r["chars"] for r in ab)
    g_over = {"extraction": 2400, "studydesign": 1200, "effectsize": 1200}   # prompt-template chars/3, rounded up
    out_ext = s.get("stored_output_tokens_extraction", {}).get("mean", 3000)
    out_sd = s.get("stored_output_tokens_studydesign", {}).get("mean", 700)

    def per_paper(provider: str, rate: str) -> dict:
        pin, pout = (HAIKU if provider == "haiku" else GEMINI)[rate]
        if provider == "haiku":
            ext_in = ft_share * h_in_ft + (1 - ft_share) * h_in_ab
            sd_in = oh["studydesign"] + ft_share * text_ft * req_ft + (1 - ft_share) * text_ab
            es_in = oh["effectsize"] + ft_share * text_ft * req_ft + (1 - ft_share) * text_ab
            ext_out = out_ext * THINK * (ft_share * req_ft + (1 - ft_share))
            sd_out = out_sd * THINK
            es_out = out_sd * THINK
        else:
            ext_in = g_over["extraction"] + ft_share * chars_ft / 3 + (1 - ft_share) * chars_ab / 3
            sd_in = g_over["studydesign"] + ft_share * chars_ft / 3 + (1 - ft_share) * chars_ab / 3
            es_in = sd_in
            ext_out = ft_share * GP.OUT_TOKENS_FULLTEXT + (1 - ft_share) * GP.OUT_TOKENS_ABSTRACT
            sd_out, es_out = SD_OUT, ES_OUT
        f = lambda i, o: (i * pin + o * pout) / 1e6  # noqa: E731
        return {"extraction": f(ext_in, ext_out), "population_outcome": f(sd_in, sd_out), "effect_sizes": f(es_in, es_out),
                "tokens": {"extraction": [round(ext_in), round(ext_out)], "population_outcome": [round(sd_in), round(sd_out)],
                           "effect_sizes": [round(es_in), round(es_out)]}}

    table = {}
    for prov, rates in (("haiku", ("batch", "standard")), ("gemini", ("batch", "standard"))):
        for rate in rates:
            pp = per_paper(prov, rate)
            stages = {k: pp[k] * new for k in ("extraction", "population_outcome", "effect_sizes")}
            tot = sum(stages.values())
            table[f"{prov}_{rate}"] = {"per_paper_usd": {k: round(pp[k], 5) for k in stages}, "tokens_per_paper": pp["tokens"],
                                       "stages_usd": {k: round(v, 2) for k, v in stages.items()},
                                       "total_usd": round(tot, 2), "padded_usd": round(tot * PAD, 2),
                                       "padded_inr": round(tot * PAD * FX_USD_TO_INR)}
    out = {"target": TARGET, "existing_live": existing, "live_by_library": live, "new_papers": new,
           "fulltext_share": round(ft_share, 3), "fulltext_requests_per_paper_after_chunking": round(req_ft, 3),
           "assumptions": {"haiku_output_thinking_mult": THINK, "pad": PAD, "fx": FX_USD_TO_INR,
                           "effect_sizes": "upper bound: one request per new paper",
                           "gemini_input": "chars/3 (repo projection rule)", "haiku_prices": HAIKU,
                           "gemini_prices": GEMINI},
           "table": table}
    (REPO / "data/qa/haiku/cost_5000.json").write_text(json.dumps(out, indent=1) + "\n")
    L = ["# Cost to reach 5,000 papers — Haiku 5.5 vs Gemini 3.6 Flash", "",
         f"Free projection by `tools/qa/cost_5000.py` from real Haiku token counts (`data/qa/haiku/token_fit_summary.json`).",
         f"Live papers today: **{existing}** in {len(live)} libraries → **{new:,} new papers** to reach {TARGET:,}. "
         f"Full-text share {ft_share:.0%} (measured on the live libraries); full-text requests per paper after 90K chunking {req_ft:.2f}.",
         "", "| arm | extraction | population/outcome | effect sizes (upper bound) | total | padded x1.5 | padded ₹ |",
         "|:--|--:|--:|--:|--:|--:|--:|"]
    for k, v in table.items():
        st = v["stages_usd"]
        L.append(f"| {k.replace('_', ' ')} | ${st['extraction']:.2f} | ${st['population_outcome']:.2f} | "
                 f"${st['effect_sizes']:.2f} | ${v['total_usd']:.2f} | ${v['padded_usd']:.2f} | ₹{v['padded_inr']:,} |")
    L += ["", "Assumptions: Haiku output = stored answers re-counted with Haiku's tokenizer x2 for thinking (a pad, not measured);",
          "Gemini output = pricing.py measured figures incl. thinking; Gemini input = chars/3 (the repo's rule).",
          "Effect sizes are an upper bound (one request per paper). OpenAlex candidates are abstracts; papers that later get",
          "full text cost more, which the measured full-text share covers only on average."]
    (REPO / "docs/runs/haiku-cost-5000.md").write_text("\n".join(L) + "\n")
    print(json.dumps({k: (v["padded_usd"], v["padded_inr"]) for k, v in table.items()}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
