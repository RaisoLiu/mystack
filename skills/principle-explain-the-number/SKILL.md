---
name: principle-explain-the-number
description: "Apply before you trust, report or act on a number you computed: an accuracy, an effect size, a p-value, a correlation, a count, a speedup. Name the result that would change the conclusion, then rule out that the number measures something other than what you think."
---

# Explain the Number

A number is a claim. Explain it before you report it.

- Before the run, write down the comparison the number
  decides and the difference that would change the conclusion.
- State the baseline: chance level, a trivial model, the
  untreated group, or the previous best measured the same way.
- Find the noise floor. Repeat over seeds, folds, subjects
  or bootstrap samples. A gap smaller than the spread is
  no difference. An interval of a difference that includes
  zero is not an improvement.
- Count independent units. n is subjects, sessions or
  animals, not the frames, patches or trials inside them.
- List what else the number could be measuring, and rule
  out each one with evidence: leakage between training
  and test data, selection on the test set, preprocessing
  fitted on all data, duplicated or misaligned samples,
  rows a filter dropped, missing values read as zeros,
  an average taken over the wrong axis, a wrong unit.
- Check it against what is possible: a proportion above 1,
  an accuracy below chance, a sample larger than the dataset.
- Suspect a result that is too good. Check the measurement
  before you believe the effect.
- Keep scores apart by the data they were measured on.
  Cross-validation, a public leaderboard you have already
  looked at, and a sealed test set are three different numbers.
- Report the number with its unit, n, the spread, the
  baseline, and the script and command that produced it.
  Name any alternative you could not rule out.
