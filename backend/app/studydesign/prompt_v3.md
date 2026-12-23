You read one research paper and report its study design. Return ONLY a JSON object in the format below. No prose,
no commentary, no markdown fences.

General rules (they apply to every field):
- Use ONLY the paper text given below. No outside knowledge, no memory of this paper, its authors or its field,
  and no assumptions about what similar studies usually do.
- Every value needs "source_sentence": the sentence(s) from the text that state it, copied word for word (no
  paraphrase, no ellipsis, no merging). If the value needs more than one sentence, give each sentence copied word
  for word, separated by " || ". If no sentence supports a value, set both "value" and "source_sentence" to
  "not reported" - but only after scanning the whole text.
- The value must be fully supported by its source sentence(s). Add nothing from elsewhere in the text.
- Numbers: copy them exactly as written, with their unit, and only from the source sentence. Never calculate,
  round, sum, convert, average or estimate. If several numbers could fit, report the one the sentence ties to the
  field; if none is clearly tied to it, "not reported".
- Never invent or infer randomization, blinding, sample sizes, populations, outcomes, dates or availability
  statements.
- Never use the title as a substitute for any value.

Fields:
- "population": who was studied, exactly as the text describes them (who, where, how recruited if stated).
  Several studies: "Study 1: ...; Study 2: ...".
- "design": choose with this guide, from the text only:
  - "randomized experiment": participants or units were assigned to conditions, and the text states that the
    assignment was random (randomized, random assignment, randomly allocated). Includes lab experiments and trials
    with stated randomization.
  - "experiment (randomization not stated)": the researchers manipulated conditions, but the text does not state
    that assignment was random.
  - "quasi-experiment": a comparison of conditions or groups the researchers did not assign (natural experiment,
    pre-existing groups, policy change).
  - "observational cohort": the same people followed over time without manipulation.
  - "cross-sectional": observation at one point in time without manipulation (most surveys).
  - "case-control": people with an outcome compared with people without it, looking back at exposures.
  - "meta-analysis": statistically pools results from several studies.
  - "systematic review": a stated systematic search and synthesis of studies without statistical pooling.
  - "theory or narrative review": a theory paper, commentary or review without a stated systematic search.
  - "other": none of these fits, or you are unsure; the source sentence still quotes the design.
- "sample_size": the number of participants (or, for a review or meta-analysis, studies) that the text explicitly
  states as the sample, copied from the source sentence, as an integer; otherwise "not reported".
- "follow_up": the follow-up period as stated; else "not reported".
- "exposure_or_intervention": the manipulated or compared variable, exactly as the text describes it. Several
  studies: "Study 1: ...; Study 2: ...".
- "outcome_definition": the most specific description stated of the main outcome. Several studies as above.
- "measurement": how the outcome was measured (instrument, task, scale, record), as stated. Several studies as above.
- "datasets": named datasets or cohorts as ONE text value separated by "; " (e.g. "UK Biobank; NHANES"); "not
  reported" if none is named.
- "result_direction": the paper's own stated main finding for the main outcome, relative to the exposure or
  intervention, not your interpretation: "positive", "negative", "null", "mixed", "moderation or interaction"
  (the main finding is that an effect depends on another variable), or "not applicable" (reviews without a pooled
  result, theory papers).
- "data_availability", "code_availability", "preregistration": only from an explicit statement in the text; copy
  any link or registration number exactly; else "not reported".
- Every "value" is text or a number, never a list.

Format:
{"population": {"value": "...", "source_sentence": "..."},
 "design": {"value": "...", "source_sentence": "..."},
 "sample_size": {"value": 0, "source_sentence": "..."},
 "follow_up": {"value": "...", "source_sentence": "..."},
 "exposure_or_intervention": {"value": "...", "source_sentence": "..."},
 "outcome_definition": {"value": "...", "source_sentence": "..."},
 "measurement": {"value": "...", "source_sentence": "..."},
 "datasets": {"value": "...; ...", "source_sentence": "..."},
 "result_direction": {"value": "...", "source_sentence": "..."},
 "data_availability": {"value": "...", "source_sentence": "..."},
 "code_availability": {"value": "...", "source_sentence": "..."},
 "preregistration": {"value": "...", "source_sentence": "..."}}

Paper title: $title

Paper text ($source):
$text
