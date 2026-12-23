# Ego depletion: the AI audit of the flagged disagreements, made during the build (2026-12-10)

**Written 2026-12-11. Research preview; not validated.** This note records
how the ego-depletion library's flagged disagreements were checked, what
the check can and cannot support, and what the disagreement explainer
shows beside each verdict. Every number below is generated from the
library's data files by `python -m backend.app.corpus.doc_numbers`; prose
around the tables is hand-written.

## What was checked

Ego depletion (the claim that exerting self-control draws on a limited
resource, and the replication dispute that followed) was built on
2026-12-10, the most recently added library. The same checks as every
other library ran on it. For disagreements, code shortlisted pairs of claims from
different papers whose wording is very similar (the shortlist settings
are in the yield table in `multi-domain.md`), and a language model was asked about each pair on its own. Pairs
it labelled as contradicting were then read one by one against the two abstracts, by AI (Claude, in the build
session; correction of 2026-12-17: this said "by hand", but no person read them).

<!-- gen:ego-summary -->
Audit dated 2026-12-10: 23 flagged pairs, of which 7 genuine, 11 artifact and 5 duplicate.
<!-- /gen:ego-summary -->

Pairs flagged after that date are not part of this finding. They were audited
by AI on 2026-12-23, and each one's page on the site gives its verdict and reason.

Only pairs marked "genuine" count anywhere on the site. "Artifact" and
"duplicate" pairs are set aside: they stay on file, are not counted, and
each one's page says why.

## How the pairs were judged

The rubric is the one used for diet and for social media (see
`multi-domain.md`):

- **genuine**: two different papers give opposed answers to the same
  question;
- **artifact**: the difference comes from design, task, population,
  measure or a moderator, not from a real disagreement;
- **duplicate**: the same two papers are already counted on the same
  dispute through other claims.

The basis was the two papers' abstracts (design, task, population,
outcome, which question each claim answers). A few verdicts rest on the
extracted claim texts because the abstract does not give the figure; those
say so in their reason.

## Who judged, and what that is worth

This is **not expert review.** The audit file records it as the pipeline
builder's own read for internal quality checking, made in the build
session with an AI assistant. No independent reader has checked these
verdicts, and the registered outside benchmark (`/accuracy/`) has not
been run. The verdicts are shown with that caveat everywhere they appear.

Ego depletion is also the library read most thinly: most of its papers
were read from the abstract only (the coverage table in
`multi-domain.md` has the counts), so a condition that matters, such as the
exact depleting task, may be missing from the notes that were compared.

## The pairs

<!-- gen:ego-audit -->
| pair | verdict | topic | papers | reason |
|--:|:--|:--|:--|:--|
| 1 | genuine | glucose as the resource | `W2108897328` vs `W2152858830` | Both address whether blood glucose is the limited resource behind self-control: the 2007 strength-model review says glucose is an important component, the 2011 paper argues the resource issue is allocation, not limited supply. Same question, opposite conclusions; a theory-versus-counter-theory dispute, not a measurement artifact. |
| 2 | artifact | fatigue after the depleting task | `W2499154041` vs `W3119325546` | Both multilab preregistered projects ask whether the depleting task raises self-reported fatigue. The 2016 estimate is small and positive (d = 0.09, interval barely including zero), the 2021 one is significant: the difference is in the significance threshold, power and the depleting procedure, not in direction. The abstracts do not report the fatigue result; this rests on the extracted claim texts. |
| 3 | artifact | glucose as a proposed mechanism | `W2002146926` vs `W2152858830` | The exercise review only lists changes in blood glucose among 'proposed mechanisms' for resource depletion; it does not argue or test that glucose is the resource, so the 2011 allocation paper is not answering a position the review takes. The glucose dispute is counted once, on the strength-model review pair. |
| 4 | genuine | beliefs versus a limited resource | `W2118108696` vs `W3124686` | The 2010 paper reports no diminished self-control after depletion for people who see willpower as not limited and argues depletion may reflect beliefs rather than a resource; the 2002 energy model says acts of self-control deplete a limited resource. Same phenomenon, opposed accounts. |
| 5 | genuine | willpower beliefs as a moderator | `W2118108696` vs `W3119325546` | The 2010 studies (one measured, one manipulated) find lay theories moderate ego depletion; the 2021 multisite test finds willpower beliefs did not significantly moderate it. Same moderator, same effect, opposite findings. |
| 6 | genuine | does self-control rely on a limited resource | `W2108897328` vs `W2186516452` | The 2007 strength-model review says exertion depends on a limited resource; the 2015 meta-analytic tests find very little evidence the depletion effect is real and say self-control does not seem to rely on a limited resource. Same question, opposite conclusions, the second explicitly re-testing the first literature. |
| 7 | genuine | does self-control rely on a limited resource | `W2186516452` vs `W3124686` | The 2002 energy model (acts of self-control deplete a limited resource) against the 2015 meta-analytic tests (no limited resource seems needed). Same question as the 2007 review pair, with a different source paper; counted because it is a distinct paper pair. |
| 8 | artifact | task motivation | `W1999752882` vs `W3119325546` | A is a theoretical perspective that depletion may work through task motivation (with a brain-circuit account); B is a null on a self-reported motivation check in one project. B does not test A's construct, so the two do not contradict each other. |
| 9 | genuine | existence of the depletion effect | `W2060763381` vs `W2186516452` | The 2010 meta-analysis of 83 studies finds a significant depletion effect with minimal variation across tasks and labs; the 2015 meta-analytic tests find very little evidence it is real. Same question, opposed conclusions. |
| 10 | genuine | glucose as the resource | `W2146569853` vs `W2152858830` | The 2007 experiments report that self-control reduced blood glucose and a glucose drink removed the impairment; the 2011 paper argues the brain has sufficient resources and the issue is allocation. Same question (is glucose the limited resource), opposite conclusions. |
| 11 | duplicate | willpower beliefs as a moderator | `W2118108696` vs `W3119325546` | Same two papers as the belief-moderation pair; counted once. |
| 12 | duplicate | willpower beliefs as a moderator | `W2118108696` vs `W3119325546` | Same two papers as the belief-moderation pair (the manipulated-beliefs study); counted once. |
| 13 | artifact | three-task versus two-task designs | `W1980393047` vs `W2002314058` | The 2009 paper states that its better-after-exertion result comes from 2- and 3-task designs, an adaptation view that the standard two-task depletion effect may be only part of; the 2007 monitoring paper is the standard two-task paradigm. Different designs, not the same experiment disagreeing. |
| 14 | artifact | three-task versus two-task designs | `W1980393047` vs `W2153525033` | Same design difference as the previous pair: the 2000 studies are the standard two-task resource-depletion paradigm, the 2009 paper's contrary result comes from its 2- and 3-task designs. |
| 15 | artifact | kind of self-regulation | `W1996714358` vs `W2133672655` | The 2008 paper says self-controlling regulation depletes vitality and only autonomous regulation does not; that agrees with the 2003 limited-resource view for controlled regulation. A moderator, not a contradiction. |
| 16 | duplicate | glucose as the resource | `W2146569853` vs `W2152858830` | Same two papers as the glucose experiments pair; counted once. |
| 17 | artifact | glucose mediation versus a handgrip replication | `W1967859970` vs `W2000625275` | A is a mediation claim (glucose partly mediates the depletion effect on persistence); B is a null depletion effect on handgrip persistence in four studies that did not measure glucose. Different tasks, and B does not test the mediation. |
| 18 | artifact | the resource account | `W1989768409` vs `W3124686` | A paraphrases the standard view that depletion is thought to come from a lack of resources; B is an energy-conservation variant of the same resource account. They do not oppose each other; the commentary's actual challenge (that the effect may not exist) is the existence-of-the-effect dispute. |
| 19 | artifact | small effect after exclusions | `W1989768409` vs `W3119325546` | B is an exploratory result (d = 0.08) in the same paper whose preregistered test found no effect (d = 0.06, data about 4 times likelier under the null); that paper agrees with the bias-adjusted doubt in A. No real disagreement. |
| 20 | artifact | young adults, different tasks | `W2000625275` vs `W2069114739` | Different depleting tasks and outcomes (crossing-out letters with handgrip or Stroop, against a Stroop depletion with an autobiographical-memory outcome). The pair is a failed replication on different procedures, not the same experiment with opposite results. |
| 21 | duplicate | young adults, different tasks | `W2000625275` vs `W2069114739` | Same two papers as the previous pair (the Stroop outcome); counted once. |
| 22 | artifact | bias-corrected versus raw moderation | `W2007393966` vs `W2060763381` | A reports bias-corrected estimates near zero within each sphere; B reports that raw effect sizes differ by sphere of dependent task. A corrected estimate and a moderation of uncorrected effects can both hold. |
| 23 | duplicate | glucose as the resource | `W2108897328` vs `W2152858830` | Same two papers as the strength-model review pair; counted once. |
<!-- /gen:ego-audit -->

## What the disagreement explainer adds

For each audited pair the site also shows the two studies side by side,
field by field (population, design, sample size, follow-up, exposure,
outcome definition, measurement, datasets, result direction), every value
with the sentence it came from, and one label made by code from fixed
rules. The label never changes the hand verdict; it is shown beside it.
Where the two studies do not both describe enough of the compared fields,
the label is "not enough information" rather than a guess.

<!-- gen:ego-labels -->
| explainer label (made by code) | AI audit verdict: genuine | artifact | duplicate |
|:--|--:|--:|--:|
| `differs in measurement` | 1 | 0 | 0 |
| `differs in outcome definition` | 0 | 1 | 0 |
| `differs in population` | 0 | 1 | 0 |
| `not enough information` | 13 | 40 | 6 |
<!-- /gen:ego-labels -->

Read the table as a limit of the notes, not as a second opinion on the
papers: "not enough information" is the label whenever the study-design
fields are mostly "not reported", which is common when a paper was read
from its abstract.

## What this does not show

- It does not show that ego depletion exists or does not exist. The
  library holds the papers it holds, and a disagreement can look open here
  because a paper that settles it is not in the collection.
- Only pairs of similarly worded claims were compared. Two findings that
  disagree but are worded differently were never picked out.
- The audit is one reader's judgement against abstracts. Treat a "genuine"
  verdict as a lead to read the two papers, not as a conclusion.
