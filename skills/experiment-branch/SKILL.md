---
name: experiment-branch
description: "Run an experiment or analysis on its own git branch, with a folder and a markdown report named after the branch. Use when the user asks to open a branch for an experiment or analysis (開分支, 做實驗, 做分析), and for all later work on such a branch: code, runs, figures and the report."
---

# Experiment branch

One experiment or analysis is one branch, one folder and one report.
All three carry the same name.

    <branch>/      code, figures and small result files
    <branch>.md    the report, which shows every figure

Both sit at the repository root, so an image path such as
`<branch>/umap.png` reads the same in the report and in the README.

Run the commands below from the repository root. `<skill>` is the
folder that holds this file.

## Open

1. Take the branch name from the user. If they gave none, derive one
   from the question: lowercase words joined by hyphens.
2. Run `python3 <skill>/scripts/layout.py new <branch>`. It creates the
   branch from the default branch, the folder, and the report with its
   four headings. It refuses a name that is not a single path segment,
   a name already in use, and uncommitted changes to tracked files.
   To build on another experiment, pass `--from <ref>`.
3. Fill in Question before you write code: what the experiment asks,
   and which result would change what the user does next.

## Work

- Code lives in `<branch>/`. A script in the folder writes every
  figure and every number in the report. Record its command in Method.
- Code carries no `#` comments and no docstrings. Keep argparse help.
- Save figures into `<branch>/` and show each one in the report:
  `![what it shows](<branch>/name.png)`.
- A quick look at the data is an exploration plot. Show it in the
  report too. It is exempt from the figure conventions.
- A figure the user asks to polish, or picks for the README, follows
  [figure-conventions](../figure-conventions/SKILL.md).
- Show a video as a short GIF excerpt of at most 5 MB.
- Raw data and files too large for git stay out of git. Ignore them
  in `<branch>/.gitignore`, and record in Method where they are and
  how to get them.
- Before you report a number, apply
  [Explain the Number](../principle-explain-the-number/SKILL.md).
- Keep the experiment's files inside `<branch>/` and `<branch>.md`.
  Do not edit the README, `APPENDIX.md` or another experiment's folder
  from an experiment branch. The README is the user's selection; see
  [results-readme](../results-readme/SKILL.md).

## Report

The report has four parts. Keep the headings the script wrote.

- **Question.** What the experiment asks and why.
- **Method.** The data (path, size, source), the steps, and the
  commands that regenerate every figure and number.
- **Results.** Figures in reading order. Each is an image, a caption
  that starts `**Figure N.**`, and a horizontal rule before the next
  figure. This is the README's format, so the user can lift a figure
  as it is.
- **Conclusion.** The answer to the question. Label each claim
  measured, inferred or unverified. Say what remains open.

Write the report in the language the user writes in, unless the
repository's other reports use another one. Text inside a figure
is English.

## Check

Before you say a step is done:

1. Run `python3 <skill>/scripts/layout.py check`. It fails when the
   folder or the report is missing, an image in the folder is not
   shown in the report, a link in the report does not resolve, a GIF
   is over 5 MB, or a Python file has a comment or a docstring.
   Fix what it reports. Never weaken the check.
2. Open each figure you made or changed and look at it.
3. Rerun the commands in Method when a change could have altered
   their output. A figure from before the change is not evidence.

## Commit

- One commit per completed step, on the experiment branch. Stage the
  files you changed by name. The message says what changed.
- Push when the user asks.
- Merge when the user says so: run the check, merge the branch into
  the default branch, add the report to `APPENDIX.md` as
  results-readme describes, then delete the branch.

## Reply

Give the answer to the question in two or three sentences, the path
of the report, what you checked and what you saw, and what is
unverified or open.
