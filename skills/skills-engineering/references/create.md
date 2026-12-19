# Creating and Triaging Agent Skills (`create`)

Use this guide when asked to create a new agent skill, decide whether an instruction belongs in a skill, extend an existing routing skill, or migrate always-loaded project rules into skills.

Before drafting or editing prose, also read [references/prose-standards.md](prose-standards.md) and [references/eval-guide.md](eval-guide.md) so behavioral scenarios (`none` vs `new`, or `base` vs `new` when extending an existing skill) are pre-frozen before drafting skill prose.

## Step 1: Run Four-Way Triage

Creating an unnecessary skill adds maintenance overhead and consumes startup metadata budget. Classify the request into one of four outcomes before creating files:

| Outcome | Criteria | Action |
| --- | --- | --- |
| **1. One-off task fix** | Applies only to the current task, file, or response | Resolve the issue in the current task. Create no skill and modify no shared skill files. |
| **2. Project-specific policy or local context** | Holds only for one repository (local directory paths, database ports, build commands, client templates, repository conventions, named approvers) | Record the guidance in the project's guide (`AGENTS.md`, `CLAUDE.md`, or local configuration). Do not create a shared skill. |
| **3. Extension of an existing routing skill** | Adds a stage or format to the same user outcome while preserving the existing editing and installation scope | Check the Source-of-Truth Location Gate and preserve the target skill's language (Step 2), pre-freeze regression and near-miss scenarios before editing (Step 3), add a direct 1-hop file under that skill's `references/` directory linked from its `SKILL.md` dispatch table instead of creating a sibling micro-skill, and verify via Step 4. |
| **4. New shared skill** | Recurring judgment standard, workflow, or domain capability reused across projects with a distinct trigger boundary | Proceed to Step 2 and author a new self-contained skill folder. |

### Choose between an extension and a separate skill

Complete this sentence for both the existing skill and the proposed addition. “When the user asks for ___, we work on ___ and finish when ___.” Compare the answers using the boundary principle in the operating philosophy.

For example, a briefing planner can arrange approved claims into a timed sequence. An outline request ends with the sequence. Print and browser versions can use separate references for pagination and rendering. Both must preserve the supplied figures. Deciding whether the cited study supports a claim requires a separate evidence review. For a mixed request, flag unresolved claims and plan with the confirmed material.

If the two workflows need different owners or release schedules, decide where each belongs before adding files. Keep a standalone workflow complete enough to verify its own output.

### Standing-Rule Migration Check (Always-Loaded Project Rules)

When migrating an existing always-loaded rule file or long standing prompt file:

1. Separate repository-local facts (paths, ports, branch rules, project commands, local templates, approvers) from reusable domain guidance.
2. Keep repository-local facts in the project's guide (`AGENTS.md`, `CLAUDE.md`, or local config).
3. Move only reusable, selectively-triggered standards or multi-step workflows into a shared skill (or extend an existing routing skill if one already owns that domain).

## Step 2: Confirm Location, Language, and Repository Conventions

1. **Source-of-Truth Location Gate**: Author the skill inside the canonical source repository or a development worktree — never inside a symlink target, skill-manager clone, or deployed copy.
2. **Delegate repository layout**: Follow the project's guide (`AGENTS.md`, `CLAUDE.md`, etc.) or your skill manager's conventions for folder placement, licensing, and catalog registration.
3. **Preserve requested language**: Author in the language requested for the target skill. When extending an existing non-English skill, preserve its existing language unless translation is explicitly requested.

## Step 3: Pre-Freeze Scenarios and Draft the Skill Structure

### Pre-Freeze Behavioral Scenarios First

Before drafting or editing behavioral prose, lock evaluation scenarios and grading criteria following [references/eval-guide.md](eval-guide.md):

- For a new shared skill (Outcome 4), freeze `none` (no skill) vs `new` (candidate skill) scenarios sized to one scenario per core behavior, plus near-miss probes for trigger boundaries.
- For an extension of an existing routing skill (Outcome 3), freeze `base` vs `new` scenarios covering the new reference behavior, existing sibling routes, and near-miss probes whenever `description` changes.

### Frontmatter Contract

Include minimal, valid YAML frontmatter in `SKILL.md`:

- `name`: Exact match to the skill folder name, lowercase alphanumeric with single hyphen separators (`^[a-z0-9]+(-[a-z0-9]+)*$`, at most 64 characters).
- `description`: Single-line YAML string (no block scalars `|` or `>`, at most 1,024 characters) describing what the skill does and when to trigger it. Focus on user intent and trigger boundaries; omit internal procedures, sibling skill names, and untested exclusion clauses.
- `license`: Include when required by the repository or standalone distribution.

### Role and Environment Separation

Organize instructions into clear sections by role:

- **Principles**: Core judgment standards, conflict priorities, and closed permitted exceptions for core integrity invariants.
- **Situational guidelines**: Format-, audience-, or stage-specific rules moved into direct 1-hop `references/*.md` files when selective loading reduces entry-point noise.
- **Required procedures and checks**: Mandatory sequences, safety gates, and deterministic scripts for mechanically verifiable checks.
- **Environment and tool details**: Static execution context placed in a dedicated prerequisites block beside the task that needs it, or delegated to project guides (`AGENTS.md`, etc.) when it varies across projects.

Match layer weight to the domain. Do not force all three instruction roles when a library or CLI guide consists primarily of environment details and required checks.

### Self-Containment and 1-Hop Progressive Disclosure

- Keep `SKILL.md` focused on core principles, dispatch, and shared gates.
- Link every file in `references/*.md` directly from `SKILL.md` using skill-relative Markdown links (`references/topic.md`). Avoid 2-hop chains where `SKILL.md` links to file A, which alone links to file B.
- Never reference paths outside the skill folder (`../`), rely on external `_shared` directories, hardcode host-specific tool names or paths, or write files inside the skill directory during execution.
- Apply [references/prose-standards.md](prose-standards.md) to eliminate proxy quotas, sweeping bans, and loopholes.

## Step 4: Validate and Verify

1. **Run structural validation**: Execute the bundled read-only validator from this skill's directory:

```bash
uv run scripts/validate_skill.py --fail-on-warn <target_skill_dir>
```

   Resolve every error (`E001`–`E007`) and active warning (`W001`–`W005`).
2. **Run behavioral evaluation**: Execute the pre-frozen scenarios (`none` vs `new`, or `base` vs `new` for Outcome 3 extensions) and near-miss checks via the project's harness or the minimal direct procedure in [references/eval-guide.md](eval-guide.md) (or report `NOT RUN` with the concrete blocking reason if execution is impossible).
3. **Report outcomes separately**: Never present a passing `validate_skill.py` run as behavioral verification.
