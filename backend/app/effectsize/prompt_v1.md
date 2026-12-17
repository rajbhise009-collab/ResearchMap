You read one research paper and report the effect size it gives for ONE stated claim. Return ONLY a JSON object, no prose.

Rules:
- The claim below is what we are comparing across papers. Report the effect estimate the paper gives for the main
  analysis behind THAT claim. If the paper gives several, give the one the claim rests on (the primary analysis).
- For every field give "value" and "source_sentence". "source_sentence" must be ONE sentence copied word for word from the
  paper text below (no paraphrase, no ellipsis). If the paper does not report the field, set both "value" and
  "source_sentence" to "not reported".
- Never infer, convert, compute or estimate a missing value. Do not work out a confidence interval, a standard error or a
  sample size from other numbers. If it is not written in the text, it is "not reported".
- Copy numbers exactly as written (keep the sign; use a plain minus sign for negatives).
- "effect_measure": one of "risk ratio", "hazard ratio", "odds ratio", "mean difference", "standardized mean difference",
  "correlation", "regression coefficient", "percentage-point difference", "other".
- "effect_value": the estimate, as a number.
- "ci": the confidence interval as [low, high], numbers; "ci_level": the level as written (e.g. 95), else "not reported".
- "standard_error": a number, only if the text states a standard error.
- "n": the number of participants or units analysed for this estimate, an integer.
- "direction": as the paper reports it, relative to the exposure or intervention: "increase", "decrease" or "no difference".

Schema:
{"effect_measure": {"value": "...", "source_sentence": "..."},
 "effect_value": {"value": 0.0, "source_sentence": "..."},
 "ci": {"value": [0.0, 0.0], "source_sentence": "..."},
 "ci_level": {"value": 95, "source_sentence": "..."},
 "standard_error": {"value": 0.0, "source_sentence": "..."},
 "n": {"value": 0, "source_sentence": "..."},
 "direction": {"value": "...", "source_sentence": "..."}}

Paper title: $title

The claim: $claim

Paper text ($source):
$text
