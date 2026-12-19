# Evolving an Existing Skill from Observed Failures (`evolve`)

Use this guide when revising an existing skill to fix a **concrete, observed failure**.

When rephrasing or adding instructions, also read [references/prose-standards.md](prose-standards.md). Before editing behavioral prose, also read [references/eval-guide.md](eval-guide.md) to pre-freeze `base` vs `new` scenarios.

## Entry Requirement: Concrete Observed Failure

Proceed in `evolve` mode only when the request names a specific defect with three elements:

1. **Input or task context**: What the agent was asked to do.
2. **Expected behavior**: What the skill should have caused the agent to produce or verify.
3. **Observed defect**: What went wrong in practice.

If the request asks for a broad quality review, cleanup, or restructuring without a concrete failure, switch to [references/audit-refactor.md](audit-refactor.md).

## Step 1: Apply Shared Safety Gates

1. **Source-of-Truth Location Gate**: Check whether the target skill directory is a symlink, a skill-manager clone, or a deployed copy. If it is not the canonical source repository or a development worktree for it, stop immediately and move to the canonical source location before editing any file.
2. **Target Language Preservation**: Keep the skill's existing language (for example, Korean) when editing. Never translate an existing non-English skill unless explicitly asked.
3. **Non-Interactive Safety Stop**: In an unattended or non-interactive run without an approving owner, stop after producing the root-cause diagnosis and proposed repair plan. Apply no file edits.

## Step 2: Re-Verify Three-Way Triage

Confirm that the observed failure belongs in this shared skill before changing it:

- **One-off task fix**: If the issue occurred only because of a unique requirement in one task, fix that task and leave the shared skill unchanged.
- **Project-specific policy or local fact**: If the failure stemmed from a repository-specific path, template, build command, or local approval rule, record it in the project's guide (`AGENTS.md`, `CLAUDE.md`, or local config) and keep the shared skill project-neutral.
- **Shared skill gap**: Proceed to Step 3 only when the defect reflects a recurring gap across projects or tasks governed by this skill.

## Step 3: Decide whether a narrow repair can hold

**Before drafting a patch**, replay the failed task through the governing rules, exceptions and referenced procedures. Find the instruction that allowed the failure. Ask whether an agent following any applicable path could still repeat it after the proposed local change.

- **A local change resolves the defect.** If a clear governing rule settles the issue and correcting a stale exception or missing step makes the affected paths consistent, continue to Step 4. Leave unrelated cleanup alone.
- **The defect depends on conflicting instructions.** If a local change leaves a competing path intact, requires choosing between unresolved policies or depends on reorganizing the skill, stop here. A request for a quick fix does not authorize a broader audit.

When you stop, cite the conflicting instructions by file and line. Trace how they permit the failure and explain why another local rule would be unreliable. Include relevant structural evidence such as mixed responsibilities, embedded project settings, indirect references or unreachable instructions.

Ask the owner explicitly whether to switch to [audit](audit-refactor.md) and name the affected scope. **End the response at that decision.** Withhold patch text and edits until the owner decides. An audit suggested after a patch comes too late. If the owner has already approved that scope, proceed directly under the audit guide and its separate change approvals.

## Step 4: Choose the narrowest reliable repair

Use this table only after the local repair passes Step 3. Diagnose from the highest applicable layer before choosing what to change.

| Diagnosis | Narrowest Repair |
| --- | --- |
| The same omission recurs across multiple task types because a governing criterion or conflict priority is unclear | Clarify the relevant principle (and its over-application limit or conflict priority) in `SKILL.md` rather than appending another incident-specific caveat. |
| The defect occurs only in one format, audience, or mode | Update only the matching 1-hop `references/` file. |
| The failure is mechanically checkable (arithmetic totals, missing units, broken links, schema compliance, secret leakage) | Add or extend a deterministic check script instead of adding more prose. |
| A directory path, template location, or external command changed | Update only the static prerequisites/environment block or project configuration. |
| Several narrow caveats already point in the same direction | Consolidate them upward into one clear principle and delete the redundant narrow lines. |

Apply [references/prose-standards.md](prose-standards.md) to ensure the edit uses positive criteria, closes loopholes, stays host-neutral, and avoids proxy quotas.

## Step 5: Pre-Freeze, Edit, and Verify

1. **Pre-freeze scenarios before editing prose**: Lock the failure reproduction scenario (`base` vs `new`) and grading criteria before changing any behavioral instruction. Add adjacent regression scenarios for other behaviors in the edited section, and add near-miss probes if `description` or trigger boundaries change. Follow [references/eval-guide.md](eval-guide.md).
2. **Apply the narrow repair**: Keep the diff confined to the diagnosed layer and preserve 1-hop reachability from `SKILL.md`.
3. **Run structural validation**: Execute the bundled read-only validator from this skill's directory:

```bash
uv run scripts/validate_skill.py --fail-on-warn <target_skill_dir>
```

4. **Run behavioral verification**: Compare `base` vs `new` (scaled to change magnitude per [references/eval-guide.md](eval-guide.md)) via the project harness or minimal direct procedure, or report `NOT RUN` with the concrete blocking reason.
5. **Keep evidence layers distinct**: Report structural checks and behavioral verification results separately.
