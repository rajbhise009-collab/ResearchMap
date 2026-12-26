# Test 4 pre-registration: three Token Pass models vs our extractors, hardened prompt v2

Written and committed 2026-12-26, before any call to any of these models. Owner: Raj. Harness and scorer: `tools/qa/test4.py`
(tests: `backend/tests/qa/test_test4.py`, fully mocked). Verdict file, written by code: `docs/runs/test4-verdict.md`.

**Status: not run.** The real run is refused until the owner says "go test 4" and that go is recorded in `config/tokenpass.json`.

## Question

Can a model that Vercel's Token Pass covers do our extraction at least as well as what we use now? Test 3's method, prompts, checks
and bars are reused through Test 3's own code. No bar is lowered. All Test 1 to 3 results were seen before this was written.

## Candidates

`deepseek/deepseek-v4.1-flash`, `zai/glm-5.3`, `zai/glm-5.4`: all covered by the Token Pass in Vercel's docs on 2026-12-26
([list](https://vercel.com/docs/ai-gateway/token-pass/models-and-routing)). Each runs at its default reasoning, JSON mode, 16,000 output
tokens at most (Test 3's limit), only through the `token-pass` provider. An answer from any other provider is thrown away and stops
the run. The DeepSeek name is an alias that Vercel can point at a newer snapshot; if it moves, a later run is not the model tested here.

## What they are compared with

- **Gemini 3.6 Flash, default thinking**: Test 3's baseline and winner.
- **The current extractor, Claude Haiku 5.5 at medium effort**: used for growth by owner decision, though it failed Test 3 on bars 1, 2 and 7.
  So matching it alone is not enough; a candidate must also meet the bars against Gemini.

Both sides' answers are the stored ones from Test 3. Nothing is re-run on a paid API.

## What each candidate is asked (267 requests)

| set | what | requests | seen before? |
|:--|:--|--:|:--|
| Test 3's papers | claims (production prompt) and study design (hardened prompt v2, `3547fe1dcdba`) on Test 3's 55 papers, 8 full text | 111 | by us, in Test 3; never by these models in our tests |
| pairs | Test 3's 23 audited pairs, same prompt (the two claims only) | 23 | reused, as in Test 3 |
| **new papers** | the same two stages on **55 new held-out papers, 16 full text** | 110 | no |
| pairs with text (set D) | the 23 pairs again with each paper's abstract and, where its full text is here, three passages picked by code (prompt `5c559711a3bf`) | 23 | reused |

**New papers, how chosen (code, no judgement):** seed 20261226, round-robin over the growing libraries, Test 3's rules (text, plus a stored
Gemini 3.6 Flash extraction of the same input), and never used in tests 1 to 3, their pairs or their error notes. Diet and mortality 14,
ML fairness 14, nudges 14, social media 13; 16 full text (4 each, twice Test 3's 8), 39 abstract. Ego depletion has none left.
The list and one hash over every prompt (`9cc8bdc889dd`) are committed in `data/qa/test4/sample.json`; the run refuses if anything differs.

## Pass rules

A candidate **passes only if every line of all three scores is met.** The seven bars are Test 3's, word for word
(`docs/test3-preregistration.md`): errors per field within 3 points; invented numbers no higher; correct pair verdicts within 1; false
"genuine" no higher; genuine ones missed at most 1 more; 95% usable answers; "not reported" misuse no higher.

1. **Test 3 repeated**: all seven bars against Gemini.
2. **Against the current extractor**: all seven bars against Haiku medium's stored answers.
3. **New papers**:
   a. claims: invented numbers no higher than Gemini's stored extraction of the same papers, and 95% usable answers on both sides;
   b. study design: errors per field within 3 points of Gemini's rate in Test 3; c. invented numbers within 3 points of it;
   d. "not reported" misuse within 3 points of it; e. 95% usable answers.

b to d are **guards, not a paired comparison**: neither Gemini nor Haiku has study-design answers for the new papers, so the comparison is
with Gemini's rate on other papers, and the 3 points allow for that. They come on top of the seven bars and replace none of them.

**Winner** = the passing candidate that uses the smallest share of the allowance per paper (DeepSeek V4.1 Flash, then GLM 5.3, then GLM 5.4). If none
passes, nothing changes.

**What a pass would allow** (each still needs the owner's own go, and approval before anything reaches the site):
- *Full-text re-reads*: a pass, plus line 3a met on the 16 new full-text papers alone.
- *Second read of disagreements*: a pass, plus set D: at least 14 of 23 pairs right (the better of Gemini's 12 and Haiku's 14 in Test 3), at most 6
  false "genuine" (the better of 11 and 6), at most 1 missed (the worse of 0 and 1), and 95% usable answers. A usable answer quotes both papers word for
  word; code checks the quotes and repairs nothing.

**Answers that fail.** Missing or malformed answers count as errors. No model is scored until all its requests are settled.
- A request the gateway rejects as unusable (HTTP 400, 413, 422) counts as an invalid answer.
- A request that times out or gets HTTP 5xx on three tries is left for the next sitting. No answer in three sittings, each at least an hour
  after the last, counts as an invalid answer.
- Three failed requests in a row stop the run and are not held against the model: then the fault is probably ours or the gateway's.
- One code fence around a whole answer is removed before scoring, for every candidate, and nothing else is repaired. Production does not do this
  today, so real use would need the same step. The answer is saved as it came.
- In set D a quote must be at least 15 characters. "Not in the text shown" is accepted only with the answer "none".
- The model and snapshot the gateway names are saved with every answer. If more than one snapshot answered for a candidate, the result is
  "MIXED", not a pass: the name moved during the test. If the gateway names no snapshot, a move cannot be seen.

## Allowance and stops

Projected with Test 3's measured sizes, padded x1.5: DeepSeek 2.3%, GLM 5.3 9.4% and GLM 5.4 11.1% of one month on the $5 plan (half that on the
$20 plan), 22.9% together. That is more than one 5-hour window allows (20%), so expect at least two sittings. The tool stops before 19% in any 5
hours and before 90% of the month, and at once on HTTP 402, 403 or 429. The same command resumes; no answered request is sent twice.
Use is recorded in `data/spend_ledger_tokenpass.json`, apart from the Gemini and Anthropic ledgers.

## Limits stated in advance

- **No human gold standard exists for the new papers.** The bars count errors code can prove (a quote not in the text, a number not in its
  source). They cannot see a claim that was missed or misread. Measuring that needs a person to label papers; nobody has.
- **The 23 pair labels were made by an AI audit during the build, not by a person**, and are reused. Seven are genuine: a weak check.
- A fully paired study-design comparison on the new papers would need paid Gemini and Haiku runs. Not done, and not assumed.
- Set D's pairs overlap the job it would allow: 11 of the 23 are pairs of papers in the list to be re-read. For most of them only an abstract is available.
- Gemini's stored answers came from its batch API with the same prompts; the candidates answer one request at a time.
- Three candidates give three chances to pass by luck. "No higher" bars can also fail an equal model by one error.
- 16 full-text papers: one paper is 6 points.
- Nothing here is validation of the site's findings; that phase is still outstanding.
