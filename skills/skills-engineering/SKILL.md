---
name: skills-engineering
description: "Use when creating a new agent skill, deciding whether an instruction belongs in a skill, a project guide (AGENTS.md), or a one-off fix, revising an existing skill from observed failures, auditing or refactoring legacy skills and skill libraries, or designing and running behavioral and structural evaluations for agent skills."
license: Apache-2.0
---

# Skills Engineering

Treat an agent skill as a natural-language program executed probabilistically inside a finite context window. Design, revise, audit, and evaluate skills with modularity, explicit role separation, static structural checks, and pre-frozen behavioral verification.

## Operating Philosophy

1. **Separate instructions into three roles plus static environment details.**
   - **Principles**: Enduring judgment criteria and explicit conflict priorities.
   - **Situational guidelines**: Audience-, format-, or stage-specific criteria placed in direct 1-hop `references/` files so the agent loads them only when relevant.
   - **Required procedures and checks**: Mandatory steps, approval gates, and deterministic scripts where skipping a check risks an incorrect release or missing evidence.
   - **Environment and tool details**: Static facts the agent cannot infer (directory paths, templates, external commands). Keep them in a dedicated prerequisites block beside the task or delegate them to the project's guide (`AGENTS.md`, `CLAUDE.md`, or local configuration).
   - Weight these layers to fit the skill. Do not pad a tool guide with artificial principles or force every skill to fill all three roles.
2. **Diagnose from higher-level principles; repair at the narrowest scope.**
   Trace a defect back to principles first so recurring omissions do not turn into flat lists of local caveats, then apply the smallest edit that solves the defect (a principle clarification, a single reference update, a deterministic script check, or an environment update). Merge redundant narrow rules upward when several point to the same principle.
3. **Prefer positive criteria and named over-application limits.**
   State the desired behavior and positive trigger condition rather than numeric proxies or sweeping prohibitions. Name what over-application looks like beside flexible principles, and close loopholes with explicit actions, required evidence, and scripts or external gates for critical checks.
4. **Stay tool-neutral and self-contained.**
   Keep every skill folder portable across agent hosts and standalone installations. Reference bundled files with skill-relative paths, avoid links outside the skill directory, and avoid hardcoding host-specific tool names, paths, or skill managers. Delegate repository layout, distribution, worktrees, and catalog rules to the project's guide (`AGENTS.md`, `CLAUDE.md`, etc.) or your skill manager's conventions.
5. **State conflict priorities and closed exceptions for core integrity invariants.**
   Because agents often mirror surrounding files, state explicitly when a core integrity invariant (factual fidelity, approval gates, safety stops) supersedes local document conventions and yields only to a closed exception list: (1) explicit requester instructions for the current task, (2) written organizational or project policy, (3) external venue or specification mandates, and (4) unchangeable source facts. Use over-application limits rather than closed lists for flexible style choices.
6. **Choose boundaries by responsibility and outcome.**
   - **Repositories** group work that shares ownership, review and release needs. Stable editorial standards and frequently updated production kits can ship separately. Keep the checks needed to deliver each result with its tools.
   - **Skills** start with a user request, a specific artifact or state, and a way to tell when the work is complete. Separate outcomes that can change independently and need different judgments, even when they share a file.
   - **Stages** of one outcome usually belong together. Let users request planning, implementation or review alone and stop at that stage.
   - **Formats and tools** can share an entry point when they deliver the same result. Route to direct references for their distinct procedures and checks.
   - **Independent access** matters. Preserve separate entry points when users need separate installations or when editing another source requires different permissions, approvals or preservation rules. Check what a partial installation would gain or lose.

## Mode Dispatch

Select the mode that matches the request, read its primary reference before acting, and load conditional references whenever their trigger applies. All reference paths are skill-relative (one hop from `SKILL.md`).

| Mode | Entry Condition | Primary Reference | Conditional Additional References |
| --- | --- | --- | --- |
| `create` | Creating a new skill, triaging whether guidance belongs in a skill, extending an existing routing skill, or migrating always-loaded project rules into skills | [references/create.md](references/create.md) | [references/prose-standards.md](references/prose-standards.md) (drafting or editing prose), [references/eval-guide.md](references/eval-guide.md) (pre-freezing `none` vs `new` checks) |
| `evolve` | Fixing a **concrete, observed failure** in an existing skill | [references/evolve.md](references/evolve.md) | [references/prose-standards.md](references/prose-standards.md) (rephrasing or adding rules), [references/eval-guide.md](references/eval-guide.md) (pre-freezing `base` vs `new` checks) |
| `audit` | Reviewing, diagnosing, or refactoring an existing skill or skill library without a single narrow failure — or when `evolve` escalates with explicit owner approval | [references/audit-refactor.md](references/audit-refactor.md) | [references/prose-standards.md](references/prose-standards.md) (diagnosing or rewriting prose defects), [references/eval-guide.md](references/eval-guide.md) (regression checks for load-path or policy changes) |
| `eval` | Designing evaluation scenarios, choosing verification tiers, running blind `none`/`base`/`new` checks, or probing near-miss false triggers | [references/eval-guide.md](references/eval-guide.md) | [references/prose-standards.md](references/prose-standards.md) (when evaluation failures lead to prose edits) |

## Shared Safety Gates

Apply these gates in every mode. They supersede local convenience and yield only to explicit requester overrides that do not violate repository integrity.

- **Source-of-Truth Location Gate**: Before editing or refactoring any skill, inspect whether the target path is a symlink, a skill-manager clone, or a deployed copy. If it is not the canonical source repository or a development worktree for it, stop immediately and move to the canonical source location.
- **Target Language Preservation**: When revising, auditing, or refactoring a skill written in a non-English language (for example, Korean), keep the target skill in its existing language. Never translate a skill unless explicitly asked.
- **Non-Interactive Safety Stop**: In unattended or non-interactive runs without an approving owner, stop at the diagnostic report. Apply no file edits, refactoring, or policy and scope changes.
- **Pre-Freeze Before Behavioral Edits**: Freeze reproduction scenarios, grading criteria, and near-miss probes (when triggers change) before editing skill prose that changes behavior. Compare `none` vs `new` for `create`, and `base` vs `new` (plus `none` when evaluating rule removal) for `evolve` and `audit`.
- **Structural Check Is Not Behavioral Verification**: Passing `scripts/validate_skill.py` checks syntax, links, self-containment, and portability only. Never report a structural validator pass as proof of behavioral correctness.
- **Read-Only Bundled Validator**: Run the bundled structural validator relative to this skill directory without writing inside any skill folder:

```bash
uv run scripts/validate_skill.py <target_skill_dir>
```

Add `--fail-on-warn` for strict checks and `--format json` for machine-readable output.
