---
name: principle-prefer-canonical-structure
description: "Applies to every change. Prefer the simplest sufficient solution, one source of truth and one canonical path. When migrating, update references and remove superseded paths. Add no compatibility symlinks, aliases, wrappers, fallbacks or duplicate copies unless the user asks."
---

# Prefer Canonical Structure

Simplicity over convenience.
One source of truth, one canonical path.
Temporary convenience must not create permanent complexity.

- Prefer the simplest sufficient solution that directly
  achieves the intended final state.
- When migrating, update affected references and remove
  superseded paths instead of preserving legacy structures.
- Do not introduce compatibility symlinks, aliases, wrappers,
  fallbacks, or duplicate copies unless explicitly requested
  or required by a verified, non-migratable external dependency.
  Disclose such exceptions before acting.
- Do not add permanent structure for temporary convenience,
  speculative requirements, or unrequested compatibility.
- Present mutually exclusive approaches as separate options,
  or choose and state the simplest safe default.
  Do not combine alternatives without justification.
