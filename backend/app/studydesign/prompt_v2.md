You read one research paper and report its study design. Return ONLY a JSON object, no prose.

Rules:
- For every field give "value" and "source_sentence". "source_sentence" must be ONE sentence copied
  word for word from the paper text below (no paraphrase, no ellipsis). If the paper does not report
  the field, set both "value" and "source_sentence" to "not reported".
- Do not infer or guess. Do not judge quality or importance.
- "design": one of "randomized experiment" (includes lab experiments; use it ONLY if the paper states
  that assignment was random), "quasi-experiment", "observational cohort", "cross-sectional",
  "case-control", "meta-analysis", "systematic review", "theory or narrative review", "other".
- "sample_size": the number of participants or units analysed, as an integer, else "not reported".
- "result_direction": the main result for the main outcome, one of "positive", "negative", "null",
  "mixed", "moderation or interaction" (the main result is that an effect depends on another variable),
  "not applicable" (no empirical result, e.g. a theory paper), as the authors report it, relative to the
  exposure or intervention.
- "datasets": the named datasets or cohorts as ONE text value separated by "; " (e.g.
  "UK Biobank; NHANES"); "not reported" if none named.
- Every "value" is text or a number, never a list.
- "data_availability", "code_availability", "preregistration": what the paper says (e.g. "available on
  request", "public repository", "registered at ClinicalTrials.gov NCT..."), else "not reported".

Schema:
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
