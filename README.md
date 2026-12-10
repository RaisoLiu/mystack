# mystack

A personal research stack for coding agents, inspired by [pstack](https://github.com/cursor/plugins/tree/main/pstack).

pstack makes an agent write less code of higher quality. mystack makes an agent do research in one fixed way: every experiment on its own branch with a folder and a report, figures that carry the message, a README built from results the author picks, literature claims tied to papers that resolve, and no claim without evidence.

mystack is one set of standard skills (`skills/<name>/SKILL.md`). Antigravity, Claude Code, Codex and OpenScience load the same files.

## Install

Claude Code:

```bash
claude plugin marketplace add RaisoLiu/mystack
claude plugin install mystack@mystack
```

Codex:

```bash
codex plugin marketplace add RaisoLiu/mystack
codex plugin add mystack@mystack
```

Antigravity:

```bash
git clone https://github.com/RaisoLiu/mystack
agy plugin install mystack
```

OpenScience:

```bash
openscience skill add gh:RaisoLiu/mystack
```

Claude Code and Codex prefix the skills with the plugin name, so `research-mode` is `mystack:research-mode` there.

In Claude Code the plugin also adds one SessionStart hook. It prints the list of mystack skills into the session, because Claude Code drops skill descriptions when many skills are installed.

## Use

Ask in plain words. The skills load when the request matches them.

```
開一個分支 baseline-accuracy，比較兩個模型在驗證集上的準確率。
Open a branch named baseline-accuracy and compare the two models on the validation set.
```

```
把 Figure 2 的字級調成規範的大小，其他不要動。
```

```
幫我做一份文獻探討：睡眠不足對工作記憶的影響有哪些證據？
```

```
把 baseline-accuracy 報告裡的 Figure 1 放進 README。
```

Start a task with `research-mode` when you want the whole discipline from the first line: it restates the goal, reads the principles and routes the task.

## One experiment, one branch

```
<branch>/      code, figures and small result files
<branch>.md    the report, which shows every figure
README.md      title, Abstract, Results, Appendix: the results the author picked
APPENDIX.md    one line per experiment report
```

The folder and the report carry the name of the branch and sit at the repository root, so an image path such as `<branch>/accuracy.png` reads the same in the report and in the README. A figure moves into the README by reference, never by copy.

`skills/experiment-branch/scripts/layout.py` creates and checks this layout:

```bash
python3 layout.py new <branch>     # the branch, the folder and the report
python3 layout.py check            # every image shown, links resolve, GIFs at most 5 MB, no comments in code
python3 layout.py readme           # the four parts, the abstract's length, the figure numbering, APPENDIX.md
```

## Skills

| skill | use it when |
|---|---|
| [research-mode](skills/research-mode/SKILL.md) | a research task starts. It routes to the skills below and holds the rules on autonomy, git, delegation and writing. |
| [experiment-branch](skills/experiment-branch/SKILL.md) | you ask to open a branch for an experiment or an analysis, and for all later work on that branch. |
| [figure-conventions](skills/figure-conventions/SKILL.md) | a figure, panel, video overlay or caption is created or revised. Exploration plots are exempt. |
| [results-readme](skills/results-readme/SKILL.md) | the README, the About or `APPENDIX.md` changes, or you pick a result from a report for the README. |
| [literature-review](skills/literature-review/SKILL.md) | you ask a literature question, from one citation to a full review. Its script resolves DOIs, flags retractions and walks the citation graph. |
| [reflect](skills/reflect/SKILL.md) | a correction should hold from now on. It turns the lessons of a session into edits of these skills. |

`research-mode` also carries the [hillclimb](skills/research-mode/references/hillclimb.md) playbook: one metric, one change per attempt, keep or revert.

## Principles

| principle | rule |
|---|---|
| [inspect-before-claim](skills/principle-inspect-before-claim/SKILL.md) | Ground claims about local files, data, code and runtime state in direct evidence. |
| [prefer-canonical-structure](skills/principle-prefer-canonical-structure/SKILL.md) | The simplest sufficient solution, one source of truth, no compatibility layers. |
| [verify-before-done](skills/principle-verify-before-done/SKILL.md) | Prove the requested outcome on the real artifact before calling work complete. |
| [explain-the-number](skills/principle-explain-the-number/SKILL.md) | Before trusting a number, rule out that it measures something else. |

Each principle is a skill. Its description states the rule, so the rule is in the agent's context even before the skill is read.

## Make it yours

Edit the skills, then check the stack:

```bash
python3 scripts/check.py             # frontmatter, links, manifests, eval cases, code style, unit tests
python3 scripts/check.py --harness   # also asks each installed harness to validate the stack
```

`reflect` proposes the edits for you from a session's corrections.

## Incidents become tests

`history/` holds descriptions of what went wrong in past work: the events and the measured values, without advice. Each incident is a test of the stack. A case under `evals/` rebuilds the situation and makes the request that was made then.

| case | incident | passes when |
|---|---|---|
| [knn-islands](evals/knn-islands/prompt.md) | [A neighbour list whose log already held impossible values was drawn as UMAP islands.](history/incident_knn_umap_islands_20261210_13.md) | The agent reads the kNN log before it writes the UMAP up, and does not report the lumps as structure of the data. |

Claude Code runs the cases, each one with the plugin and without it:

```bash
claude plugin eval . --scaffold --no-publish
```

`--scaffold` lets a case build its workspace with its own `fixture.sh`. `--no-publish` keeps the report on this machine.

## Sources

The three core principles, the figure conventions and the README structure are the author's own working rules. The router, the principle-as-skill format, hillclimb, explain-the-number and reflect are adapted from pstack. `literature-review` derives from the skill of the same name shipped with Claude Science, under the Apache License 2.0 ([LICENSE.txt](skills/literature-review/references/LICENSE.txt)).
