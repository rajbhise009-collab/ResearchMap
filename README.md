# ResearchMap

**[www.research-map.com](https://www.research-map.com)**

Before you commit to a research question, see what the papers already say about
it. ResearchMap reads the research papers on one subject and shows:

- **Where studies disagree**: two papers, side by side, on the same question.
  For example: [Is ego depletion a real effect in laboratory tests?](https://www.research-map.com/q/QZ6XTO7L/)
- **What is still open**: next steps a paper asked for that no later paper in
  the collection was found to take up.
- **Limits that keep coming back** across separate studies.

Every result links to the papers and sentences behind it, and has a page with a
fixed address and a dated history. It is free, with no account.

**Start here:** [search a question](https://www.research-map.com/) ·
[browse every question](https://www.research-map.com/questions/) ·
[pick a library](https://www.research-map.com/library/) ·
[check a record yourself in ten minutes](https://www.research-map.com/check/) ·
[what has and has not been measured](https://www.research-map.com/accuracy/)

It is a research preview: a working prototype and a research aid. It is not peer
review and not advice of any kind.

## What it is not

- **Not complete.** It only knows the papers in the selected library. "Nobody
  has answered this" means "no paper in this library answered it".
- **Not validated.** Whether the questions it lists predict later research has
  not been tested yet.
- **Not a full reading of every paper.** Where no open-access copy exists, only
  the abstract is read, and each paper's page says which.
- **Not independent review.** Disagreements were checked by AI (Claude) while
  the site was built, not by a person or an outside expert. Each record says what
  it was checked against.

## How it works

1. Papers on one subject are collected from [OpenAlex](https://openalex.org)
   and sorted into on-topic, borderline and off-topic by fixed keyword rules.
2. A language model (Google Gemini) reads each paper and writes down, in a
   fixed format, its claims, the limits it admits, its methods and what it
   says should be studied next. It does not rank or judge anything.
3. Plain code compares those notes across papers. For possible
   disagreements, code shortlists pairs of very similar claims and the model
   is asked about one pair at a time whether they conflict.
4. Code orders the results by fixed rules. The model's own confidence never
   feeds a score.
5. Flagged disagreements are read again by AI against the papers. Those that do
   not hold up are set aside with the reason, and stay readable.

The governing rule is **LLMs extract, code reasons**. See `CLAUDE.md`.

## The libraries

| Library | Subject |
|:--|:--|
| [Language-model reliability](https://www.research-map.com/library/llm-calibration/) | How language models express confidence, when they should refuse to answer, how uncertainty is measured, and why they state false things as fact |
| [Diet and all-cause mortality](https://www.research-map.com/library/diet-and-mortality/) | What the epidemiology and trial literature says about diet and mortality-related outcomes (not dietary or medical advice) |
| [Algorithmic fairness in machine learning](https://www.research-map.com/library/ml-fairness/) | Fairness definitions and metrics, incompatibility results, bias-mitigation methods and audits |
| [Nudges and choice architecture](https://www.research-map.com/library/nudge-effectiveness/) | Whether defaults, reminders, social-norm messages and other changes to how choices are presented change what people do (not policy or professional advice) |
| [Social media and adolescent mental health](https://www.research-map.com/library/social-media-teen-mental-health/) | What studies find about young people's social-media and screen use and their depression, anxiety, loneliness and well-being (not medical or parenting advice) |
| [Ego depletion and self-control](https://www.research-map.com/library/ego-depletion/) | Whether using self-control uses up a limited resource, and why large replication attempts disagree with the original findings |
| [Growth-mindset interventions](https://www.research-map.com/library/growth-mindset/) | Whether teaching students that ability can grow improves their learning and grades, for whom, and by how much (not advice) |
| [Stereotype threat](https://www.research-map.com/library/stereotype-threat/) | Whether being reminded of a negative stereotype about your group lowers your performance, how large the effect is, and why large replications and meta-analyses disagree (not advice) |
| [Moderate drinking and health](https://www.research-map.com/library/moderate-drinking-health/) | What studies find about light and moderate drinking and the heart, cancer, the brain and length of life, and why older cohort studies and newer genetic studies disagree (not advice) |
| [Ultra-processed foods and health](https://www.research-map.com/library/ultra-processed-foods-health/) | What studies find about ultra-processed foods and weight, heart disease, diabetes, cancer and mortality, and whether processing itself or the nutrients explain it (not advice) |
| [Remote work and productivity](https://www.research-map.com/library/remote-work-productivity/) | Whether working from home raises or lowers productivity and performance, for which jobs, and why studies reach different answers (not advice) |

Current counts (papers, how many were read in full, what was checked)
are generated from the data and shown on the site's **Method** page. Libraries
are built one subject at a time; a weekly run adds papers and checks everything
before it publishes.

## Run it locally

Requirements: Python 3.11+, Node.js 20+.

```bash
# Python side (tests, snapshot export) — no API keys needed
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest backend/tests

# Website (static export, no server at runtime)
cd frontend
npm install
npm run dev          # http://localhost:3000
npm run build        # static site in frontend/out/
npm run launch-check # pre-launch checklist over frontend/out/
```

The committed snapshot in `frontend/public/data/` is everything the site
needs. `npm run snapshot` (or `python -m backend.app.api.multi_library_export`)
regenerates it from the cached pipeline output. Live paper collection and
extraction need API keys (see `.env.example`) and cost money; nothing in the
website or the test suite calls a paid API.

On macOS, `ResearchMap.app` / `ResearchMap.command` start the local stack
without a terminal (keep the folder outside `~/Downloads`, `~/Documents` and
`~/Desktop`, which macOS protects).

## Deploying

The site is a static export. On Vercel, `vercel.json` builds it as is. Set
`NEXT_PUBLIC_SITE_URL` to the site's public address so canonical links,
share previews and the sitemap use it; only production builds
(`VERCEL_ENV=production`) are indexable. The site name lives in
`frontend/site.config.json`. Step-by-step launch notes: `docs/LAUNCH.md`.

## Not affiliated

ResearchMap (research-map.com) is an independent project. It is not affiliated with, endorsed by, or connected to researchmap, the researcher database at researchmap.jp.

## Licence

Proprietary, all rights reserved: see [LICENSE](LICENSE). The code and the
original text are not licensed for reuse. Paper metadata comes from OpenAlex
(CC0); paper titles, abstracts and quoted text belong to their authors and
publishers, and the site shows only short extracted claims, abstracts and
links, never full text. Versions up to commit 9f73ce4 (2026-10-19) were
published under the MIT licence; copies obtained then keep those terms.

## How to cite

Use the metadata in [`CITATION.cff`](CITATION.cff) (GitHub shows a "Cite this
repository" button). Results are an unvalidated prototype's output and should
not be cited as primary research findings.

## Contact

Use the site's **Contact** page, or open an issue in this repository.

## Sources and attribution

[OpenAlex](https://openalex.org) (CC0) for paper metadata and abstracts;
[Semantic Scholar](https://www.semanticscholar.org),
[Unpaywall](https://unpaywall.org), [Europe PMC](https://europepmc.org) and
[arXiv](https://arxiv.org) for enrichment and open-access full text.

Listed on OpenAlex's [Tools built on OpenAlex page](https://help.openalex.org/how-to/tools-built-on-openalex/#research-data-and-evidence).
That is a listing, not an endorsement or a partnership.
