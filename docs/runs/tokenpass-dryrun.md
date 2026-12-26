# Token Pass jobs: what they would use

Free estimate by `tools/qa/tokenpass_jobs.py`. Nothing was sent. Each share is of ONE month's allowance, on the $5 plan / the $20 plan. A 5-hour window on the $5 plan allows 20% of the month; the tool stops itself at 19%.

## (a) Full-text reads of open-access papers we read only from the abstract

| part | how many | tokens, padded x1.5 | deepseek-v4.1-flash | glm-5.3 | glm-5.4 |
|:--|--:|:--|--:|--:|--:|
| standing disagreement: papers | 34 | 1.64M in, 0.52M out | 1.1% / 0.6% | 4.6% / 2.3% | 5.4% / 2.7% |
| less sure disagreement: papers | 122 | 5.86M in, 1.85M out | 4.0% / 2.0% | 16.3% / 8.2% | 19.2% / 9.6% |
| no listed disagreement: papers | 3,149 | 163.12M in, 47.71M out | 106.2% / 53.1% | 438.3% / 219.1% | 515.4% / 257.7% |
| all | 3,305 | 170.63M in, 50.07M out | 111.3% / 55.6% | 459.2% / 229.6% | 540.1% / 270.0% |

Each paper is read twice: claims, then study design. 162 of the 3,305 texts are on this Mac (28, 92 and 42 by row), and count at their real length. The rest still have to be downloaded (free, and some will fail) and count at 63,972 characters, the mean of the ones we have. That is the weakest part of this estimate.

## (b) Independent second read of the disagreements

| part | how many | tokens, padded x1.5 | deepseek-v4.1-flash | glm-5.3 | glm-5.4 |
|:--|--:|:--|--:|--:|--:|
| standing disagreements | 37 | 0.13M in, 0.07M out | 0.1% / 0.1% | 0.5% / 0.2% | 0.6% / 0.3% |
| less sure disagreements | 152 | 0.53M in, 0.27M out | 0.5% / 0.2% | 2.0% / 1.0% | 2.3% / 1.2% |
| all | 189 | 0.67M in, 0.34M out | 0.6% / 0.3% | 2.4% / 1.2% | 2.9% / 1.4% |

Counted from the real prompts. 56 pairs show full-text passages for both papers; the others rest on an abstract for at least one. The model is not told the current status or the first reader's reason.

Output sizes are Test 3's measured means for Gemini with thinking on (1,200 assumed for a second read, twice its pair answers). These models may think more or less; Test 4 measures it.
