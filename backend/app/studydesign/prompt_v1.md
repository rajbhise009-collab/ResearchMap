You read one research paper and report its study design. Return ONLY a JSON object, no prose.

Rules:
- For every field give "value" and "source_sentence". "source_sentence" must be ONE sentence copied
  word for word from the paper text below (no paraphrase, no ellipsis). If the paper does not report
  the field, set both "value" and "source_sentence" to "not reported".
- Do not infer or guess. Do not judge quality or importance.
- "design": one of "randomized controlled trial", "cohort", "case-control", "cross-sectional",
  "meta-analysis", "systematic review", "modelling or simulation", "qualitative", "other".
- "sample_size": the number of participants or units analysed, as an integer, else "not reported".
- "result_direction": the main result for the main outcome, one of "positive", "null", "negative",
  "mixed" (as the authors report it, relative to the exposure or intervention).
- "datasets": a list of named datasets or cohorts (e.g. "UK Biobank", "NHANES"); [] if none named,
  with "source_sentence": "not reported".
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
 "datasets": {"value": ["..."], "source_sentence": "..."},
 "result_direction": {"value": "...", "source_sentence": "..."},
 "data_availability": {"value": "...", "source_sentence": "..."},
 "code_availability": {"value": "...", "source_sentence": "..."},
 "preregistration": {"value": "...", "source_sentence": "..."}}

Paper title: $title

Paper text ($source):
$text
