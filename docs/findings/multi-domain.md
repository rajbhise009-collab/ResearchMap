# Multi-domain expansion — results across the libraries

**First written 2026-09-29; numbers regenerated 2026-10-04.** Wave 2 of
ResearchMap. Built two additional libraries alongside the frozen
LLM-calibration library (113 papers, manifest label `44981e91c40dfe6d`,
unchanged; a frozen identifier, not a content hash — the content
fingerprint is in `data/llm_cal_fingerprint.json`), then compared contradiction yield, assertion-strength
distribution, and full-text coverage across all three.

Every table in this document is generated from data files by
`python -m backend.app.corpus.doc_numbers` (sources listed in that
script). Prose between the tables is hand-written.

**Update 2026-12-11.** The tables below are regenerated for every library
built so far, now including ego depletion (built 2026-12-10). Its audit
of the flagged disagreements has its own note, `ego-depletion-hand-audit.md`
(an AI audit in the build session, not a person's and not expert review). The title said "3-library" when the
note was first written and no longer does; the slug is unchanged.

FX: 1 USD = ₹84.

## 1. Corpus stats

<!-- gen:corpus -->
| library | slug | papers | core | peripheral | full text | claims extracted |
|:--|:--|--:|--:|--:|--:|--:|
| LLM calibration | `llm-calibration` | 113 | 100 | 13 | 67 (59%) | 113 of 113 |
| Diet & mortality | `diet-and-mortality` | 551 | 518 | 33 | 23 (4%) | 551 of 551 |
| ML fairness | `ml-fairness` | 313 | 313 | 0 | 63 (20%) | 313 of 313 |
| Nudges | `nudge-effectiveness` | 393 | 386 | 7 | 15 (4%) | 393 of 393 |
| Social media & teens | `social-media-teen-mental-health` | 737 | 705 | 32 | 30 (4%) | 736 of 737 |
| Ego depletion | `ego-depletion` | 395 | 387 | 8 | 4 (1%) | 395 of 395 |
| Growth mindset | `growth-mindset` | 535 | 530 | 5 | 0 (0%) | 535 of 535 |
| Stereotype threat | `stereotype-threat` | 430 | 430 | 0 | 0 (0%) | 430 of 430 |
| Moderate drinking | `moderate-drinking-health` | 555 | 555 | 0 | 0 (0%) | 555 of 555 |
| Ultra-processed foods | `ultra-processed-foods-health` | 520 | 520 | 0 | 0 (0%) | 520 of 520 |
| Remote work | `remote-work-productivity` | 548 | 548 | 0 | 0 (0%) | 548 of 548 |
<!-- /gen:corpus -->

Diet & mortality was completed in iteration 3 (synchronous API). ML
fairness went 51 → 73 papers in iteration 3 (synchronous) and 73 → 100 in
iteration 4 (batch API). Both new libraries are at full extraction
coverage.

## 2. Contradiction yield

<!-- gen:yield -->
| library (shortlist settings) | shortlisted pairs | classified | flagged by classifier | AI-audited genuine | artifact | duplicate |
|:--|--:|--:|--:|--:|--:|--:|
| LLM calibration (frozen 2026-07; threshold 0.78, cap 10) | 437 | 437 | 2 | 0 | — | — |
| Diet & mortality (threshold 0.80, cap 2) | 2761 | 406 | 78 | 23 | 36 | 19 |
| ML fairness (threshold 0.80, cap 2) | 336 | 94 | 0 | 0 | — | — |
| Nudges (threshold 0.80, cap 2) | 676 | 132 | 32 | 6 | 24 | 2 |
| Social media & teens (threshold 0.80, cap 2) | 3520 | 748 | 375 | 25 | 333 | 17 |
| Ego depletion (threshold 0.80, cap 2) | 1607 | 204 | 62 | 14 | 42 | 6 |
| Growth mindset (threshold 0.80, cap 2) | 2701 | 625 | 218 | 20 | 195 | 3 |
| Stereotype threat (threshold 0.80, cap 2) | 2103 | 476 | 228 | 32 | 185 | 11 |
| Moderate drinking (threshold 0.80, cap 2) | 4660 | 775 | 422 | 32 | 358 | 32 |
| Ultra-processed foods (threshold 0.80, cap 2) | 3651 | 665 | 281 | 21 | 242 | 18 |
| Remote work (threshold 0.80, cap 2) | 2306 | 562 | 324 | 43 | 268 | 13 |
<!-- /gen:yield -->

The hand-audited columns are the project builder's own reading against the
papers' abstracts, not expert review. The ego-depletion audit is written up
in `ego-depletion-hand-audit.md`.

Only shortlisted pairs are ever checked: a pair of claims reaches the
classifier only if their embeddings are at least as similar as the
library's threshold, and each claim keeps at most its top few neighbours.
A disagreement between two claims that are not similar enough to be
shortlisted is never looked at.

LLM calibration uses its own, earlier settings (threshold 0.78, cap 10).
Its classifier flagged 2 pairs; a later regime-context check (see
`RESEARCHMAP-FINDINGS.md`, "Experimental-regime conflation") set both
aside, so its confirmed count is 0.

Iteration 3 mistakenly ran its incremental pass at 0.72 / 4, so the
ML-fairness verdict files also hold verdicts for pairs outside the
documented shortlist; none of those is a contradiction, and they are kept
rather than deleted. They are not counted in the table above.

### Diet & mortality — hand-audit of every flagged pair

<!-- gen:diet-audit -->
| pair | verdict | topic | papers | reason |
|--:|:--|:--|:--|:--|
| 1 | genuine | red meat / stroke | `W2109401990` vs `W2513212958` | Both are meta-analyses of unprocessed red meat and incident stroke on comparable adult populations; a 2010 pooled null vs a 2016 updated point estimate — the canonical time-updated red-meat disagreement. |
| 2 | artifact | alcohol / MI dose-shape | `W2126726883` vs `W2787107952` | Different populations (US male health professionals only vs mixed IPD across 19 countries) AND different dose constructs (per-drinking-day vs per-week). The apparent conflict evaporates once the measures are reconciled — a regime-conflation, not a real disagreement. |
| 3 | genuine | alcohol / stroke — is there an association? | `W2109129984` vs `W2787107952` | Both are meta-analyses of adult drinkers with comparable methods; an older pooled null vs a newer IPD's linear positive slope. Direct disagreement on whether an aggregate association exists. |
| 4 | genuine | alcohol / ischemic stroke dose-shape | `W2064137374` vs `W2787107952` | Both meta-analyses on comparable populations; the disagreement is model choice (fractional-polynomial J-shape vs assumed linear). A modelling-choice disagreement on the same construct is a substantive disagreement. |
| 5 | genuine | red meat / type 2 diabetes | `W2109401990` vs `W2955331731` | Same time-updated red-meat pattern as pair #1: 2010 pooled null vs 2019 umbrella-positive on the same construct. |
| 6 | genuine | alcohol / all-cause mortality — J-shape vs quality-adjusted null | `W2109129984` vs `W2311763102` | Same construct (light drinking vs abstention on all-cause mortality) but with Stockwell's abstainer-bias correction applied. The central controversy in alcohol epidemiology; systematic reviews reaching opposite conclusions after quality adjustment. |
| 7 | duplicate | alcohol / all-cause mortality — duplicate of previous | `W2109129984` vs `W2311763102` | Same paper pair and same topic as the pair immediately above (BMJ 2011 vs Stockwell 2016 alcohol/mortality). The other Claim B here is a near-identical restatement of the abstainer-bias correction. Counted once. |
| 8 | artifact | triglycerides / coronary heart disease — independent of other risk factors? | `W1976428272` vs `W2127427274` | Different adjustment and contrast: Sarwar 2006's own conclusion says its triglyceride–heart-disease link depends heavily on other risk factors and leaves any independent link open, while the 2009 pooled analysis reports the per-standard-deviation estimate alongside the other blood lipids, so both statements can be true. |
| 9 | duplicate | triglycerides / coronary heart disease — EPIC-Norfolk estimate (duplicate) | `W1976428272` vs `W2127427274` | Same paper pair and same finding as the triglyceride pair above; the EPIC-Norfolk estimate is one component of Sarwar 2006's pooled result. |
| 10 | duplicate | triglycerides / coronary heart disease — Reykjavik estimate (duplicate) | `W1976428272` vs `W2127427274` | Same paper pair and same finding as the triglyceride pair above; the Reykjavik estimate is one component of Sarwar 2006's pooled result. |
<!-- /gen:diet-audit -->

Pairs flagged after this audit are not in the table. They were audited by AI
on 2026-12-23, and each one's page on the site gives its verdict and reason.

All verdicts are the builder's hand review against the source abstracts,
not expert review. The expert-review packet in
`docs/review/diet-contradictions/` is what settles disputed pairs. The
three "duplicate" verdicts are the same two papers counted more than once
through different claims (see `duplicate-check.md`).

**Diet-and-mortality is the first ResearchMap library with hand-confirmed
contradictions.**

### The audited genuine diet contradictions

Every pair below is two claims from two different papers that Gemini
classified as `"relationship": "contradicts"` at temperature 0 AND that
survived a hand-audit for population / dose / study-design comparability.

1. **Red meat and stroke.** A (`W2109401990`, Circulation 2010,
   dose-response meta-analysis): "Unprocessed red meat consumption is
   not associated with incident stroke." B (`W2513212958`, J Intern
   Med 2016, literature review + meta-synthesis): "Consumption of 100
   g/day of unprocessed red meat is associated with an 11% increased
   risk of stroke." Same construct (unprocessed red meat + incident
   stroke), both meta-analytic; a 2010 pooled null vs a 2016 updated
   point estimate.
2. **Alcohol and stroke, presence of association.** A (`W2109129984`,
   BMJ 2011 systematic review + meta-analysis): "Alcohol consumption
   is not significantly associated with overall incident stroke
   compared with non-drinking (pooled adjusted RR 0.98)." B
   (`W2787107952`, Lancet 2018 IPD meta-analysis, n=599 912): "Higher
   alcohol consumption is roughly linearly associated with a higher
   risk of stroke (HR 1.14 per 100 g/week)." Same construct (alcohol
   + incident stroke); both meta-analytic on general adult drinkers.
3. **Alcohol and ischemic stroke, dose-response shape.** A
   (`W2064137374`, BMC Public Health 2010 meta-regression with
   fractional polynomials): "Alcohol consumption exhibits a curvilinear
   J-shaped dose-response relationship with the relative risk of
   ischemic stroke." B (`W2787107952`, Lancet 2018 IPD linear model):
   "Higher alcohol consumption is roughly linearly associated with a
   higher risk of stroke." Both meta-analyses; the disagreement is
   model choice (fractional-polynomial J-shape vs linear).
4. **Red meat and type 2 diabetes.** A (`W2109401990`, Circulation
   2010 dose-response meta-analysis): "Unprocessed red meat intake is
   not associated with incident diabetes mellitus." B (`W2955331731`,
   BMJ 2019 umbrella review of meta-analyses): "Higher intake of red
   meat is associated with increased incidence of type 2 diabetes."
   Same time-updated red-meat pattern as #1. (Doubt raised in iteration
   4: A says *unprocessed* red meat, B says red meat — possibly a
   different exposure. Verdict unchanged pending expert review.)
5. **Alcohol and all-cause mortality, J-shape vs quality-adjusted null.**
   A (`W2109129984`, BMJ 2011 systematic review + meta-analysis):
   "Alcohol consumption is associated with a lower risk of all-cause
   mortality compared with non-drinking (pooled adjusted RR 0.87)."
   B (`W2311763102`, J Stud Alcohol Drugs 2016 systematic review +
   meta-regression): "Analyses of higher-quality, bias-free studies
   fail to find a reduced mortality risk for low-volume alcohol
   drinkers." An abstainer-bias-adjusted re-analysis set against the
   earlier J-shape.

The single regime-conflation artifact among the first seven flags (alcohol
/ MI dose-shape) is the same failure LLM-calibration's scorer showed in an
earlier iteration; catching it here is a reminder that the hand-audit is
part of the honest contradiction count, not optional polish.

### ML fairness — what was measured

<!-- gen:mlf-facts -->
- Claims extracted from 313 of 313 papers.
- 94 of 336 shortlisted pairs classified; 0 flagged as contradictions.
<!-- /gen:mlf-facts -->
- Pairs touching the impossibility-result papers, rebuilt from the cached
  claim embeddings at the library's shortlist settings:

<!-- gen:impossibility -->
| paper | shortlisted pairs | classified | flagged |
|:--|--:|--:|--:|
| Inherent Trade-Offs in the Fair Determination of Risk Scores (2016) (`W4386564359`) | 16 | 12 | 0 |
| Fair Prediction with Disparate Impact: A Study of Bias in Recidivism Prediction Instruments (2017) (`W2543774860`) | 7 | 7 | 0 |
| On the (im)possibility of fairness (2016) (`W2524301210`) | 0 | 0 | 0 |
| Fairness in Criminal Justice Risk Assessments: The State of the Art (2018) (`W2599025709`) | 10 | 10 | 0 |
| Algorithmic Decision Making and the Cost of Fairness (2017) (`W2584805976`) | 1 | 0 | 0 |
| The cost of fairness in binary classification (2018) (`W2790025105`) | 0 | 0 | 0 |
| Inherent Trade-Offs in Algorithmic Fairness (2018) (`W2808105152`) | 4 | 1 | 0 |
<!-- /gen:impossibility -->

"On the (im)possibility of fairness" was never compared with anything:
none of its claims reached the similarity threshold against another
paper's claims.

### Why zero? Not established

The zero is a measurement of this pipeline on this corpus. Why it is
zero has not been tested. Candidate explanations, none of them tested:

- **(a)** Fairness disagreements are mostly definitional or theoretical
  (which criterion to use), not between empirical claims of the kind the
  classifier is asked about.
- **(b)** The shortlist threshold or the classifier misses them: the
  disagreeing claims are not similar enough to be shortlisted, or the
  classifier labels them `supports` or `none`.
- **(c)** Extraction phrased the claims so they no longer conflict (for
  example, by dropping the conditions under which each holds).

Only shortlisted pairs were ever checked, so nothing here says the
literature contains no disagreements.

### Audit doubts

No published verdict has changed. These are doubts about our own checks,
written down so a reader can weigh them (generated from each library's
`reasoning/audit_doubts.json` by `backend/app/corpus/audit_doubts.py`):

<!-- gen:audit-doubts -->
- **Diet & mortality.** We doubt our own "disagreement" verdict on red meat / stroke: one paper reports no link while the other gives a risk per 100 g a day — the same kind of difference in how results were measured that got the triglyceride pair set aside. It was read again on 2026-12-24 and set aside: The 2010 pooled estimate (RR 1.17, CI 0.40 to 3.43, two studies) is too imprecise to clash with the later 11% higher risk; the numbers agree.
- **Diet & mortality.** We doubt our own "disagreement" verdict on red meat / type 2 diabetes: one paper is about unprocessed red meat and the other about red meat in general, which may not be the same exposure. It was read again on 2026-12-24 and set aside: The two estimates are almost the same: RR 1.16 per 100 g a day (CI 0.92 to 1.46) in 2010 and 1.17 (1.08 to 1.26) in 2019. Only the precision changed.
- **ML fairness.** 123 of this library's classifier verdicts are for pairs outside the ones we report: 113 were made with a looser matching setting than the library's documented one (similarity below 0.80; iteration 3 ran at 0.72 with up to 4 matches per claim), and 10 no longer rank among each claim's top 2 matches. None of them is a disagreement, and none is counted.
<!-- /gen:audit-doubts -->

The two doubted diet pairs have been added to a second expert-review
packet, `docs/review/diet-contradictions-v2/`. Which packet items they are
is recorded only in the private answer key, so the packet stays blind.

## 3. Predictor check

Diet-and-mortality was picked despite its moderate contested score, on the
reputational grounds that meta-analyses in this field famously disagree.

<!-- gen:predictor -->
| library | predictor contested score | AI-audited confirmed contradictions |
|:--|--:|--:|
| LLM calibration | 0.818 (high) | 0 |
| Diet & mortality | 0.44 (moderate) | 6 |
| ML fairness | 0.667 (high) | 0 |
| Nudges | 0.504 (moderate) | 0 |
| Social media & teens | 0.833 (high) | 4 |
| Ego depletion | 0.5 (moderate) | 8 |
| Growth mindset | 0.465 (moderate) | 2 |
| Stereotype threat | 0.585 (moderate) | 8 |
| Moderate drinking | 0.577 (moderate) | 7 |
| Ultra-processed foods | 0.72 (high) | 2 |
| Remote work | 0.741 (high) | 0 |
<!-- /gen:predictor -->

On these three libraries the predictor's ordering does not match the
measured yield: the two libraries it scored highest have zero confirmed
contradictions, and the one it scored moderate has the only non-zero
count. Three libraries are far too few to fit or reject the predictor;
`domain-coherence-predictor.md` already flagged diet as its likely miss
(high modularity is ambiguous between "distinct schools argue" and
"distinct application areas don't interact"). The diet result is
consistent with the first reading; it does not establish it.

## 4. Assertion-strength — REPORTED AS UNTESTED

The prediction going into this run: **biomedical hedges more than ML**,
so diet-and-mortality would show a lower firm-share than LLM-cal.

**No number in this section survives the honesty bar.** Three
successive attempts and why each was dropped:

1. **Lexical hedge classifier** (`is_hedged` in
   `multi_domain_findings.py`) came in at diet 99.7% / fairness 98.4%
   firm vs the LLM-cal hand baseline of 91.1% (n=56,
   `docs/schema-pressure-test.md` §2). Dropped as blunt on this
   vocabulary.
2. **LLM-based classifier** (`multi_domain_hedge.py`, Gemini-3.6-flash,
   temp 0) ran on 200 of 338 diet claims before being halted at the
   ₹150 gate (actual hedge-stage spend: see §6, `hedge_diet-and-mortality`).
   Reported diet at 96% firm — same directional signal as the lexical
   run. **Halted with partial data**, so no cross-domain contrast to
   publish.
3. **Extraction-strip audit** (hand-comparison of 5 firm-labelled
   diet claims against their source abstracts): 2 of 5 showed
   extraction stripping hedge language ("inconsistently associated"
   → "not associated"; "indicate" → "shows"), 3 of 5 had firm source
   wording (typically epidemiological RR-with-CI reporting) that the
   extractor preserved faithfully.

**Interpretation:** the firm-share numbers a classifier produces
against these extractions are a mix of (a) genuine source-abstract
firmness — biomedical papers often report primary findings as RRs
with CIs, which reads firm — and (b) extraction-prompt-induced
firmness — the v1.1.0 prompt tends to rewrite "may reduce" as
"reduces" when producing atomic claims. **No classifier that sees
only the extracted claim text can separate (a) from (b).**

The honest verdict: **domain-conditional hedging cannot be measured
from these extractions.** A fair three-way contrast would need to
either (i) apply the classifier to source-abstract sentences before
extraction, or (ii) re-prompt extraction to preserve hedge tokens.
Both are structural changes to the pipeline, not a follow-up run.

The **91.1% LLM-cal baseline** in
`docs/schema-pressure-test.md` §2 stands — it was a hand-classified
sample of 56 raw source-abstract sentences, not extracted claims, and
does not have the extraction-strip problem this section flags.

Files kept for the audit: `data/domains/diet-and-mortality/hedge/`
directory (partial run, no labels.json written because the process was
killed mid-loop; the ledger entries in `data/spend_ledger.json` under
`hedge_diet-and-mortality` record the calls that ran).

## 5. Full-text coverage

<!-- gen:fulltext -->
| library | full text | abstract only | full-text share |
|:--|--:|--:|--:|
| LLM calibration | 67 | 46 | 59% |
| Diet & mortality | 23 | 528 | 4% |
| ML fairness | 63 | 250 | 20% |
| Nudges | 15 | 378 | 4% |
| Social media & teens | 30 | 707 | 4% |
| Ego depletion | 4 | 391 | 1% |
| Growth mindset | 0 | 535 | 0% |
| Stereotype threat | 0 | 430 | 0% |
| Moderate drinking | 0 | 555 | 0% |
| Ultra-processed foods | 0 | 520 | 0% |
| Remote work | 0 | 548 | 0% |
<!-- /gen:fulltext -->

Diet's full-text share is the lowest of the three. Biomedical journals are
frequently not open access, and green-OA copies often return 403 at the
publisher. The persistent-limitations and orphaned-future-work scorers
draw on full text where it exists, so raw diet limitation counts are not
directly comparable with the other two libraries.

Gap-type raw counts from the extractions:

<!-- gen:gap-types -->
| library | papers extracted | limitations | future-work items |
|:--|--:|--:|--:|
| Diet & mortality | 551 (23 full text) | 441 | 170 |
| ML fairness | 313 (63 full text) | 455 | 257 |
| Nudges | 393 (15 full text) | 262 | 152 |
| Social media & teens | 736 (30 full text) | 548 | 423 |
| Ego depletion | 395 (4 full text) | 158 | 99 |
| Growth mindset | 535 (0 full text) | 156 | 124 |
| Stereotype threat | 430 (0 full text) | 98 | 86 |
| Moderate drinking | 555 (0 full text) | 352 | 93 |
| Ultra-processed foods | 520 (0 full text) | 266 | 244 |
| Remote work | 548 (0 full text) | 183 | 140 |
<!-- /gen:gap-types -->

## 6. Spend

The whole ledger (`data/spend_ledger.json`), by stage. This includes
spend from before this multi-domain wave. The
`correction_mock_test_entries` row is an appended negative entry that
removes 190 entries proven to have been written by mock-transport unit
tests, not by billed calls (`ledger-unknown-entries.md`); no history was
edited.

<!-- gen:spend -->
| stage | entries | USD | INR |
|:--|--:|--:|--:|
| `brief_extract_test-2026-12-09-defaults` | 23 | $0.3027 | ₹25.42 |
| `brief_extract_test-2026-12-09-social-media` | 37 | $0.6801 | ₹57.13 |
| `contradiction_diet-and-mortality` | 267 | $0.8849 | ₹74.33 |
| `contradiction_ego-depletion` | 289 | $0.3997 | ₹33.57 |
| `contradiction_ml-fairness` | 218 | $0.6878 | ₹57.77 |
| `contradiction_nudge-effectiveness` | 19 | $0.0269 | ₹2.26 |
| `contradiction_social-media-teen-mental-health` | 179 | $0.3005 | ₹25.24 |
| `correction_mock_test_entries` | 1 | $-0.0057 | ₹-0.48 |
| `embed_diet-and-mortality` | 34 | $0.2073 | ₹17.41 |
| `embed_ego-depletion` | 18 | $0.0913 | ₹7.67 |
| `embed_fw_diet-and-mortality` | 3 | $0.0099 | ₹0.83 |
| `embed_fw_ml-fairness` | 3 | $0.0132 | ₹1.11 |
| `embed_fw_nudge-effectiveness` | 1 | $0.0055 | ₹0.46 |
| `embed_fw_social-media-teen-mental-health` | 1 | $0.0060 | ₹0.50 |
| `embed_growth-mindset` | 32 | $0.1656 | ₹13.91 |
| `embed_ml-fairness` | 12 | $0.0642 | ₹5.39 |
| `embed_moderate-drinking-health` | 45 | $0.2646 | ₹22.23 |
| `embed_nudge-effectiveness` | 19 | $0.1055 | ₹8.86 |
| `embed_remote-work-productivity` | 36 | $0.1744 | ₹14.65 |
| `embed_social-media-teen-mental-health` | 51 | $0.2648 | ₹22.24 |
| `embed_stereotype-threat` | 23 | $0.1321 | ₹11.10 |
| `embed_ultra-processed-foods-health` | 42 | $0.2357 | ₹19.80 |
| `extract_diet` | 101 | $4.6220 | ₹388.25 |
| `extract_ego_batch` | 68 | $0.6897 | ₹57.93 |
| `extract_fairness` | 75 | $3.5563 | ₹298.73 |
| `extract_fairness_batch` | 28 | $0.8660 | ₹72.75 |
| `extract_nudges_batch` | 42 | $0.5980 | ₹50.24 |
| `extract_social-media_batch` | 100 | $1.5277 | ₹128.32 |
| `fw_match_diet-and-mortality` | 43 | $0.0739 | ₹6.21 |
| `fw_match_ego-depletion` | 30 | $0.0404 | ₹3.40 |
| `fw_match_ml-fairness` | 314 | $0.4937 | ₹41.47 |
| `fw_match_nudge-effectiveness` | 59 | $0.0738 | ₹6.20 |
| `fw_match_social-media-teen-mental-health` | 221 | $0.3706 | ₹31.13 |
| `grow_contradiction_diet-and-mortality` | 32 | $0.0875 | ₹7.35 |
| `grow_contradiction_ml-fairness` | 11 | $0.0343 | ₹2.88 |
| `grow_contradiction_nudge-effectiveness` | 9 | $0.0262 | ₹2.20 |
| `grow_contradiction_social-media-teen-mental-health` | 119 | $0.3368 | ₹28.29 |
| `grow_embed` | 76 | $0.0756 | ₹6.35 |
| `grow_extract_diet-and-mortality_batch` | 18 | $0.3142 | ₹26.40 |
| `grow_extract_ml-fairness_batch` | 26 | $0.5545 | ₹46.58 |
| `grow_extract_nudge-effectiveness_batch` | 13 | $0.1998 | ₹16.78 |
| `grow_extract_social-media-teen-mental-health_batch` | 23 | $0.3929 | ₹33.00 |
| `haiku_ab_t2_gemini` | 80 | $0.6937 | ₹58.27 |
| `hedge_diet-and-mortality` | 200 | $0.3444 | ₹28.93 |
| `hole_confirm_ml-fairness` | 39 | $0.0530 | ₹4.45 |
| `hole_confirm_nudge-effectiveness` | 1 | $0.0011 | ₹0.09 |
| `hole_confirm_social-media-teen-mental-health` | 2 | $0.0037 | ₹0.31 |
| `studydesign_diet-and-mortality` | 89 | $2.1682 | ₹182.13 |
| `studydesign_ego-depletion` | 1 | $0.6702 | ₹56.29 |
| `studydesign_nudge-effectiveness` | 46 | $0.7367 | ₹61.88 |
| `studydesign_social-media-teen-mental-health` | 98 | $1.4684 | ₹123.34 |
| `test3_baseline` | 78 | $1.0871 | ₹91.31 |
| `unknown` | 200 | $0.0060 | ₹0.50 |
| `validation_v1_embed` | 5 | $0.1351 | ₹11.35 |
| **total (ledger, after corrections)** | 3600 | **$27.3182** | **₹2,294.72** |
| ceiling (config/money.json: account total − safety buffer) |  |  | ₹2,050.00 |
| remaining (money rule) |  |  | ₹96.79 |
<!-- /gen:spend -->

The project budgets against this ledger, which records more spend than
Google's billing console showed when last checked
(`ledger-reconciliation-2026-10-02.md`). Embedding calls were not
ledgered before iteration 5, so their past cost is not measured; from
iteration 5 on they are recorded (estimated tokens, upper-bound rate).

## 7. Cuts applied (in order)

- **(a) Skip structural-hole LLM confirmations** — applied at dry-run.
- **(b) Tighten per-claim contradiction cap 4→2, threshold 0.72→0.80** —
  applied after the first diet shortlist produced 596 pairs (2-hour
  runtime). These remain the settings for both new libraries.
- **(c) Reduce corpus size** — not applied to the corpus itself (100
  kept per domain). Extraction was halted at 59 diet + 51 fairness papers
  in the first wave to preserve budget; both libraries were completed to
  100 of 100 in iterations 3 and 4. ML fairness has 99 papers since the
  2026-10-04 merge of a duplicate (`duplicate-check-v2.md`).

## 8. All four scorers on the new libraries (2026-10-07)

The two new libraries now run the same scorers, thresholds and plain-language
translation as LLM calibration (`backend/app/api/library_cards.py`,
`backend/app/reasoning/library_corpus.py`). Results per scorer:

<!-- gen:scorer-yields -->
| library | disagreements kept after checking | recurring limitations | method-transfer leads | unfollowed questions | set aside after checking | total results |
|:--|--:|--:|--:|--:|--:|--:|
| LLM calibration | 0 | 1 | 2 | 63 | 10 | 66 |
| Diet & mortality | 6 | 17 | 0 | 29 | 72 | 52 |
| ML fairness | 0 | 4 | 0 | 68 | 6 | 72 |
| Nudges | 0 | 7 | 0 | 27 | 32 | 34 |
| Social media & teens | 4 | 23 | 0 | 41 | 371 | 68 |
| Ego depletion | 8 | 3 | 0 | 29 | 54 | 40 |
| Growth mindset | 2 | 8 | 0 | 16 | 216 | 26 |
| Stereotype threat | 8 | 3 | 0 | 15 | 220 | 26 |
| Moderate drinking | 7 | 12 | 0 | 21 | 415 | 40 |
| Ultra-processed foods | 2 | 10 | 0 | 20 | 279 | 32 |
| Remote work | 0 | 8 | 0 | 14 | 324 | 22 |
<!-- /gen:scorer-yields -->

- **Persistent limitations** — free, code only, same minimum of 3
  independent papers.
- **Structural holes** — topic groups k = max(2, round(√N)) = 10 (the
  scaling study's correction), the same similarity threshold (0.72) and
  weak-bridge rule (at most 2 citation edges between groups). Diet has 1
  method-type claim among its 562, so the method-transfer scorer has almost
  nothing to work from and found no leads. ML fairness has many candidate
  pairs above the similarity threshold, but its topic groups cite each other
  heavily, so only 2 pass the weak-bridge rule. Both were checked by the
  language model with LLM calibration's prompt and labelled "not
  addressing"; they are shown as unverified leads with that label.
- **Orphaned future work** — the two-stage matcher (cosine shortlist 0.70,
  up to 4 later papers per item, then a language-model check) ran on Diet.
  For ML fairness its projection, doubled for safety, did not fit the
  remaining budget, so it was skipped and the site says so.
- **Disjoint bridging** — off in every library, as before.
- Diet's five audited disagreements and their audit are unchanged.

Why these counts are what they are is described above as measured; whether
more papers, or a different scorer, would change them has not been tested.
