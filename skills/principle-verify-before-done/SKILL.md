---
name: principle-verify-before-done
description: "Applies before you call any work complete. Define observable success criteria, verify the requested outcome on the real artifact, and report the checks you ran, what you observed, and anything failed, blocked or unverified."
---

# Verify Before Done

Implementation is not proof; never claim unverified work is complete.

- Define observable success criteria before making changes.
  Reproduce bugs or establish a baseline when feasible.
- Verify the requested outcome on the real artifact and
  relevant user-facing surface. Use the smallest sufficient
  check, not a convenient proxy.
- Prefer existing verification skills, tests, and scripts.
  Make recurring checks repeatable.
- Verify meaningful units incrementally. On failure,
  diagnose, fix, and rerun. Never weaken checks to pass.
- Verify the final state. Relevant changes invalidate
  previous evidence.
- Cross-check the original request, constraints, and
  affected existing behavior.
- Report actual verification actions, observed results,
  and any failed, blocked, or unverified outcomes.
- Use safe, isolated environments where needed.
  Never claim unverified work is complete.

Read-only tasks require no additional implementation
verification. Factual claims remain subject to
[Inspect Before Claim](../principle-inspect-before-claim/SKILL.md).
