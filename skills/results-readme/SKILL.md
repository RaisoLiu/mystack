---
name: results-readme
description: "Structure a research repository's README, About and APPENDIX.md around its results. Use when changing the README, the About or APPENDIX.md, and when the user picks a figure or finding from an experiment report to put into the README."
---

# Structure Repo Around Results

The reader gets the message from the figures.
One abstract is the source for the About and the README.
The user selects what the README shows. Put nothing into it unasked.

## Documents

- The About is the abstract's problem sentence and
  nothing else.
- The README has four parts in this order: title,
  Abstract, Results, Appendix.
- The abstract is English, at most 150 words, one
  sentence per role: background, problem, method,
  result 1..n, meaning.
- The Appendix part of the README is only a link to
  `APPENDIX.md`.
- Write a part that is not settled as `<To be finish>`.
  It keeps its position and its figure number.
- Do not mention SVG files in the README.

## Results

- Results are numbered figures. Each has an image, a
  caption, and a horizontal rule before the next figure.
- Convey results by figures and videos. Everything else
  must be readable from the figure itself.
- Show a video as a short GIF excerpt, enough for the
  reader to get the feel. Keep each at most 5 MB.
- Figures follow [figure-conventions](../figure-conventions/SKILL.md).

## From a report to the README

Experiments live on branches, each with a folder and a report
([experiment-branch](../experiment-branch/SKILL.md)). The user picks
what moves from a report into the README.

- Move only what the user names.
- The experiment must already be merged into the branch that holds
  the README. If it is not, say so and ask whether to merge it.
- Point to the image where it is: `<branch>/name.png`. Do not copy
  or move the file.
- Use the user's caption. If they gave none, carry the report's
  caption over in English.
- Number the figure by its position in the README, and renumber
  the figures after it.
- A plot in the README is a figure. If it does not meet the figure
  conventions, place it as asked and list what is missing. Change
  the figure when the user says so.

## Appendix

- `APPENDIX.md` lists the experiment reports, one line each: a link
  to `<branch>.md` and the question it answers. Add the line when
  the experiment is merged.
- Detail of one experiment stays in its report: inputs, methods,
  reproduction, verification and exploration plots.
- Detail shared by several experiments goes to `APPENDIX.md`.
- Exploration is not a figure. Exploration plots stay in the
  report and need not be assembled into panels.

## Check

After a change to the README or `APPENDIX.md`, run this from the
repository root, with `<skill>` the folder that holds this file:

    python3 <skill>/../experiment-branch/scripts/layout.py readme

It fails when the four parts are out of order, the abstract is over
150 words, a figure lacks its image, its caption or its number in
sequence, an image or link does not resolve, a GIF is over 5 MB, the
README mentions an SVG file, the Appendix part is more than the link,
or a merged experiment is not listed in `APPENDIX.md`.
Then open the README as rendered and look at each figure you touched.
