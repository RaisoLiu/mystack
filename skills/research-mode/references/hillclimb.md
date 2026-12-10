# Hillclimb

For sustained improvement of one metric against a target: a model score, a reconstruction error, a runtime. A single comparison is an ordinary experiment.

One change, one measurement, keep or revert. Never stack untested changes. Never claim a gain from reading code.

1. Run the work as an experiment branch ([experiment-branch](../../experiment-branch/SKILL.md)). Its report is the log.
2. Fix the metric, the direction that counts as better, and a stop rule that pairs a target with a minimum number of attempts, so an early lucky run cannot end the work. Use the user's numbers when given.
3. Build the evaluation, then freeze it. One command prints the metric, the number of samples it scored and the number of errors. Fix the data split and the seeds. Never tune on the data that scores the final result.
4. Measure the noise floor before any change. Run the unchanged baseline over several seeds or folds and record the median and the spread. Vet it with [Explain the Number](../../principle-explain-the-number/SKILL.md).
5. Open the attempts table in the report's Results, one row per attempt: number, hypothesis, change, before, after, difference, verdict.
6. Loop, one hypothesis per attempt.
   - State the mechanism you expect to act, not the thing to try. "The first seconds drift, so removing the trend should lower early-window error" is a hypothesis. "Try detrending" is not.
   - Make the one change. Measure it with the frozen evaluation.
   - Keep the change only when the gain is larger than the noise floor. Otherwise revert it in full.
   - Add the row either way. Commit once per kept change.
7. On a plateau, change the category of idea, combine near misses, or go back to the data. Keep a simplification that holds the metric. Revert a gain that breaks correctness.
8. Stop when the stop rule is met, or when the ideas left are marginal. Do not relax the rule to meet it.
9. Finish as an experiment: plot the metric over the attempts, write the Conclusion, run the check.

**Reply:** the metric and the target, baseline to final with the noise floor, attempts kept and reverted, each kept change in one line, and the best idea you did not try.
