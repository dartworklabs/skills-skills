# Auditing and Refactoring Legacy Skills (`audit`)

Use this guide when reviewing, diagnosing, or refactoring an existing skill or skill library without a single narrow failure, or when `evolve` escalates with explicit owner approval.

Also load [references/prose-standards.md](prose-standards.md) when diagnosing or rewriting prose defects, and [references/eval-guide.md](eval-guide.md) when planning regression checks for load-path or policy changes.

## Safety Preconditions

Check every precondition before proposing or applying changes:

1. **Source-of-Truth Location Gate**: Verify whether the target path is a symlink, a skill-manager clone, or a deployed copy. If the target is unowned or installed-only (not an editable canonical source repository or development worktree), operate strictly in **report-only mode** and edit no files.
2. **Non-Interactive Safety Stop**: In unattended or non-interactive runs without an approving owner, stop at the diagnostic report. Make zero file edits and apply no refactoring or policy/scope changes.
3. **Target Language Preservation**: Preserve the target skill's original language (for example, Korean) when editing. Never translate unasked.
4. **Keep Published Names by Default**: Preserve existing published folder names and frontmatter `name` fields unless the owner explicitly approves a rename. Before proposing any rename, split, or merge, scan incoming references across the same repository, skill catalogs, and project guides (`AGENTS.md`, `CLAUDE.md`, etc.) and report every caller affected.
5. **Merge Discipline**: When merging overlapping skills with explicit owner approval, retain the surviving published name and include trigger verification covering requests from both predecessor skills.
6. **Protect Evaluation Integrity**: Never edit existing `evals/` files or grading criteria in the same change as prose refactoring without separate explicit owner approval.

## Phase 1: Six-Axis Diagnostic Rubric

Inspect the target skill (or library) across all six axes.

- **Zero-finding axes are valid.** Report "No findings" on clean axes rather than inventing issues to fill every row.
- **Cite evidence for every finding.** Include exact `file:line` references (or exact file paths for file-level structural issues).
- **Use no numeric rubric scores.** Describe concrete defects and behavioral risks instead of assigning point totals.

### Axis 1: Structure & Spec Contract
Run the bundled structural validator first:

```bash
uv run scripts/validate_skill.py <target_skill_dir>
```

Inspect frontmatter validity, `name`/`description` compliance, self-containment (no `../`, absolute links, or escaping symlinks), 1-hop reachability, secret hygiene, and host/tool neutrality.

### Axis 2: Role Mixing & Local Leakage
Look for principles, situational guidelines, required procedures/checks, and static environment details tangled in the same flat list. Identify project-specific paths, templates, ports, commands, or approvers that leaked into a shared skill instead of being delegated to project guides (`AGENTS.md`, `CLAUDE.md`, etc.).

### Axis 3: Entry-Point Bloat & Library Hygiene
Check whether `SKILL.md` carries format- or stage-specific detail that belongs in 1-hop `references/` files, whether references chain across 2+ hops, and whether orphan reference files exist. When auditing a multi-skill library, check for micro-skill proliferation, overlapping sibling `description` fields, and startup listing-budget pressure.

### Axis 4: Prose Defects
Check against [references/prose-standards.md](prose-standards.md): Goodhart numeric quotas, sweeping negative bans, vague loophole phrases, missing over-application limits, over-specified "how" on open-ended tasks, missing conflict priorities or closed exceptions for core invariants, and mechanically checkable rules left in prose instead of deterministic scripts.

### Axis 5: Dead Weight & Capability Overlap
Apply the four pre-addition questions from [references/prose-standards.md](prose-standards.md) **strictly to capability-uplift rules** — never flag explicit organizational policies, approval gates, or safety stops as dead weight simply because a model often complies voluntarily.

- Label any suspected redundant capability-uplift rule strictly as **"removal candidate — requires no-skill (`none`) baseline run"**.
- Never delete a rule based on reading alone.
- Before recommending removal of an incident-driven rule, inspect git history, pull-request context, or ADRs so the original failure mode is understood and covered by a regression scenario if removed.

### Axis 6: Trigger Boundary
Check whether `description` states scope and trigger intent clearly on a single line, whether internal procedures or sibling skill names leaked into `description`, whether any exclusion clause is untested, and what incoming references exist if renaming, splitting, or merging is under consideration.

When considering a merge or split, compare a real request for each current entry point. Identify the editable source, the acceptance check and the users who install it alone. Recommend the smallest change that preserves those contracts. Record any missing evidence before proposing a migration.

For example, a source exporter and a canvas editor may show the same diagram. The exporter must reproduce the source. The editor must preserve manual changes to an existing frame. Keep independent access when a combined installation would force either group to take on the other workflow. Test the individual selections as well as the combined one. Sharing a helper does not require merging the entry points.

## Phase 2: Scope Approval and Three-Tier Change Classification

Present the six-axis diagnostic report and classify every proposed change into one of three tiers. Obtain explicit owner approval on scope before modifying files.

| Tier | Change Type | Risk Profile | Required Verification Gate |
| --- | --- | --- | --- |
| **Tier 1: Same-file reorganization** | Separating roles, clarifying headings, or reordering within the same file without altering meaning, triggers, or load paths | Low semantic risk if diff preserves every requirement | `validate_skill.py --fail-on-warn` + line-by-line diff review confirming no semantic or load-path drift |
| **Tier 2: Load-path change** | Moving text between `SKILL.md` and `references/`, splitting or merging files or skills, or deduplicating shared prose | Changes read probability when the agent selects files; treat as a behavioral change | Pre-frozen regression scenarios covering every moved behavior + `base` vs `new` verification ([references/eval-guide.md](eval-guide.md)) + `validate_skill.py --fail-on-warn` |
| **Tier 3: Policy or scope change** | Migrating standing rules into/out of skills, changing `description` or published names, modifying core principles or gates, or pruning capability-overlap removal candidates | Alters trigger boundaries, safety behavior, or policy coverage | Explicit owner approval + pre-frozen scenarios (`none` vs `base` vs `new` when pruning) + near-miss false-trigger probes + full behavioral verification ([references/eval-guide.md](eval-guide.md)) + `validate_skill.py --fail-on-warn` |

## Phase 3: Execute and Report

1. Freeze scenarios required for Tier 2 or Tier 3 changes before editing prose.
2. Apply only the owner-approved changes, keeping every `references/*.md` file reachable in 1 hop from `SKILL.md`.
3. Run `uv run scripts/validate_skill.py --fail-on-warn <target_skill_dir>` and all tier-required behavioral evaluations.
4. Report executed tiers, skipped tiers with concrete reasons, structural results, and behavioral results separately. Never present a validator pass as behavioral proof.
