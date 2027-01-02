# ResearchMap

ResearchMap shows where research papers disagree and which questions they leave
open, with links to every paper. It is live at
**[www.research-map.com](https://www.research-map.com)**, free, with no account.

![The page "Is willpower a limited resource?" on ResearchMap: a short answer, then the numbers behind it with their sources](docs/images/willpower-page.png)

A few places to start:

- [Is willpower a limited resource?](https://www.research-map.com/topics/is-willpower-a-limited-resource/), one of the questions written up in plain words
- [Is ego depletion a real effect in laboratory tests?](https://www.research-map.com/q/QZ6XTO7L/), two papers side by side
- [Twelve questions with both sides](https://www.research-map.com/debate/), for a debate, essay or class
- [Check a record yourself in ten minutes](https://www.research-map.com/check/)

## Why I made it

It started with a paper about light and gravity.
[RAJ: what happened with that paper, in two or three sentences?]

## How it works

The rule I hold the project to is **LLMs extract, code reasons**.

1. Papers on one subject come from [OpenAlex](https://openalex.org). Fixed
   keyword rules sort them into on-topic, borderline and off-topic.
2. A language model (Google Gemini or Claude) reads each paper and writes down,
   in a fixed format, its claims, its methods, the limits it admits and what it
   says should be studied next. It does not rank anything.
3. Ordinary Python compares those notes across papers. It looks for next steps
   that no later paper in the library was found to take up, limits that keep
   coming back, and pairs of similar claims that might conflict. Where two
   sentences have to be compared by meaning, the model is asked about one pair
   at a time.
4. Fixed rules order the results. The model's own confidence never feeds a
   score.
5. Claude reads flagged disagreements again, against the papers. The ones that
   do not hold up are set aside with the reason, and stay readable.

Every result links back to the papers and sentences it came from. The reasoning
is explained in [`docs/reasoning-engine.md`](docs/reasoning-engine.md), and the
standing rules are in [`CLAUDE.md`](CLAUDE.md).

There are eleven libraries so far:
[language-model reliability](https://www.research-map.com/library/llm-calibration/),
[algorithmic fairness](https://www.research-map.com/library/ml-fairness/),
[diet and mortality](https://www.research-map.com/library/diet-and-mortality/),
[ultra-processed foods](https://www.research-map.com/library/ultra-processed-foods-health/),
[moderate drinking](https://www.research-map.com/library/moderate-drinking-health/),
[nudges](https://www.research-map.com/library/nudge-effectiveness/),
[social media and teenagers' mental health](https://www.research-map.com/library/social-media-teen-mental-health/),
[ego depletion](https://www.research-map.com/library/ego-depletion/),
[growth mindset](https://www.research-map.com/library/growth-mindset/),
[stereotype threat](https://www.research-map.com/library/stereotype-threat/) and
[remote work](https://www.research-map.com/library/remote-work-productivity/).
None of it is medical, dietary or any other kind of advice.

## What does not work yet

- **It is not validated.** I have not yet tested whether the questions it lists
  are ones researchers later work on. That is the next big piece of work.
- **It only knows its own libraries.** "Nobody has answered this" means "no
  paper in this library answered it".
- **It does not read every paper in full.** Where there is no open-access copy
  it reads the abstract, and the paper's page says so.
- **No outside expert has reviewed it.** The disagreements were checked by AI
  (Claude), not by a person. What has been measured is on the
  [accuracy page](https://www.research-map.com/accuracy/).

## Who did what

I designed this and decided how it should work. Most of the code was written
with Claude Code.

## Running it

You need Python 3.11+ and Node.js 20+. The data is in the repository, so the
site and the tests run without API keys.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest backend/tests

cd frontend
npm install
npm run dev      # http://localhost:3000
npm run build    # static site in frontend/out/
```

Collecting and reading new papers needs the keys listed in `.env.example` and
costs money. Deployment notes are in [`docs/LAUNCH.md`](docs/LAUNCH.md), and the
working log is [`PROGRESS.md`](PROGRESS.md).

## Licence, citation and contact

Proprietary, all rights reserved: see [LICENSE](LICENSE). Versions up to commit
9f73ce4 (2026-10-19) were published under the MIT licence, and copies obtained
then keep those terms. Paper metadata is from OpenAlex (CC0). Titles, abstracts
and quoted text belong to their authors and publishers; the site shows short
extracted claims, abstracts and links, never full text.

[Semantic Scholar](https://www.semanticscholar.org),
[Unpaywall](https://unpaywall.org), [Europe PMC](https://europepmc.org) and
[arXiv](https://arxiv.org) are used to find open copies and fill in details.
OpenAlex lists the site under
[Tools built on OpenAlex](https://help.openalex.org/how-to/tools-built-on-openalex/#research-data-and-evidence);
that is a listing, not an endorsement or a partnership.

To cite it, use [`CITATION.cff`](CITATION.cff). Please do not cite its results
as primary research findings.

If something looks wrong, open an issue or use the
[contact page](https://www.research-map.com/contact/).

ResearchMap (research-map.com) is an independent project. It is not affiliated with, endorsed by, or connected to researchmap, the researcher database at researchmap.jp.
