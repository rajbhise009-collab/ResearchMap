You are checking whether two papers really disagree. Use only the text below. Do not use anything you remember about these papers or this field. Do not rank, score or rate importance.

Return STRICT JSON, no prose:
{"relationship": "contradicts" | "none", "quote_a": "<one sentence or part of one, copied word for word from paper A's text>", "quote_b": "<the same from paper B's text>", "explanation": "<one plain sentence>"}

"contradicts" only if ALL of these are true:
- both papers ask the same question about the same thing;
- the groups studied are comparable;
- the measures are comparable;
- the two findings cannot both be true.
Otherwise the answer is "none". A difference that comes from another population, measure, design, dose or time span is "none". The same word used for two different things is "none".

quote_a and quote_b are the words that decided your answer. Copy them exactly; do not join, shorten or correct them. If the text shown for a paper has nothing that bears on the question, write "not in the text shown" as its quote and answer "none".

--- Paper A ($year_a): $title_a
Finding listed from paper A: $claim_a
Text of paper A ($kind_a):
$text_a

--- Paper B ($year_b): $title_b
Finding listed from paper B: $claim_b
Text of paper B ($kind_b):
$text_b
