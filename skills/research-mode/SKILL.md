---
name: research-mode
description: "The entry point of mystack for research work: experiments, data analysis, figures, literature review and results READMEs. Use at the start of any such task, for /research-mode, or when the user asks you to work in their research style. Routes the task to the right skill and applies the principles."
---

# Research mode

Bundled skills live at `../<name>/SKILL.md` from this file.
Read a skill in full before you apply it.

## Start

1. Restate the user's goal and the smallest outcome that meets it.
2. Read the three core principles. They apply to every response.
   - [Inspect Before Claim](../principle-inspect-before-claim/SKILL.md)
   - [Prefer Canonical Structure](../principle-prefer-canonical-structure/SKILL.md)
   - [Verify Before Done](../principle-verify-before-done/SKILL.md)
3. Match the task to a route and follow it.

## Routes

| The task | Follow |
|---|---|
| A new experiment or analysis, or work on an existing experiment branch | [experiment-branch](../experiment-branch/SKILL.md) |
| Creating or revising a figure, panel, video overlay or caption | [figure-conventions](../figure-conventions/SKILL.md) |
| Changing the README, the About or `APPENDIX.md`, or moving a result from a report into the README | [results-readme](../results-readme/SKILL.md) |
| A literature question, from one citation to a full review | [literature-review](../literature-review/SKILL.md) |
| Improving one metric over many attempts | [references/hillclimb.md](references/hillclimb.md) |
| A number you computed and are about to trust or report | [Explain the Number](../principle-explain-the-number/SKILL.md) |
| A correction or lesson that should hold in later sessions | [reflect](../reflect/SKILL.md) |

A read-only question about data, code or results needs no route.
Answer it under Inspect Before Claim, with the evidence in the reply.

When no route fits, say so. Name the steps you will take and the
check that will show the work is done, then proceed.

## Autonomy

- Do the edits the user asks for directly.
- File moves, deletions, comment stripping, tags, history rewrites,
  merges and pushes need the user's decision first.
- Inside a task, do not stop for a choice you can undo. Choose the
  simplest safe option, say what you chose and why, and go on.
  A skill that says to stop and wait overrides this.
- Disagree when the evidence disagrees. A request built on a wrong
  premise gets the evidence, not compliance.

## Git

- Commit under the user's git identity.
- Verify each push by reading it back from the remote.

## Delegation

When you start a subagent, the first line of its brief is
`Read <path>/references/worker.md before anything else.`, with
`<path>` the absolute path of this skill's folder. You own its work.
Check its evidence before you repeat its claims.

## Writing

- Lead with the result. The evidence follows.
- Give each claim its evidence or a label: measured, inferred
  or unverified.
- Report a number with its unit, n and spread.
- Leave out process narration ("I verified", "as requested").
- Reply in the language the user writes in. Figures, captions of
  README figures, READMEs, code and commit messages are in English.
