# Skill Prose Standards (`prose-standards`)

Use this reference whenever drafting, revising, diagnosing, or rewriting skill prose in any mode. Skill prose is executed probabilistically by a language model; wording determines whether the agent applies judgment accurately, takes shortcuts, or distorts outcomes to satisfy a proxy.

## 1. Prefer Positive Criteria and Named Over-Application Limits

Numeric targets ("keep paragraphs under four lines") invite Goodhart's law when the proxy displaces the actual quality objective. Overly broad prohibitions exclude legitimate cases the author wanted to permit.

State the positive criterion and positive trigger condition instead:

- **Overly broad prohibition vs positive criterion**
  - *Avoid*: "Never include examples that are not in the source data." (Drops clarifying analogies alongside fabricated figures.)
  - *Prefer*: "Anchor complex concepts with concrete cases. Label every invented illustration explicitly (for example, 'Suppose...'), and never alter numbers or quotations from source material."
- **Negative trigger vs positive trigger**
  - *Avoid*: "Do not load the verification reference for simple summaries." (Risks skipping verification on executive summaries that contain critical figures.)
  - *Prefer*: "Load the verification reference whenever the document contains source figures, totals, or ratio comparisons."

**Name over-application limits beside flexible principles.** Every good principle fails when pushed too far: justifying every trivial claim bloats prose, and starting from fundamentals every time forces experienced readers through background they already know. State briefly what over-application looks like beside the principle to curb extremes without inventing numeric quotas.

## 2. Scope Closed Exception Lists Strictly to Core Integrity Invariants

Agents frequently mirror the style and habits of surrounding files. When a core integrity invariant (factual accuracy, source fidelity, approval gates, safety stops) must hold even against local file conventions:

1. State explicitly that the invariant supersedes surrounding document conventions.
2. List a **closed set of permitted exceptions**:
   - Explicit requester instructions for the current task.
   - Written organizational or project policy (`AGENTS.md`, style guide, ADR).
   - External venue or specification mandates.
   - Unchangeable source facts.

Reserve closed exception lists strictly for core integrity invariants. For flexible choices (tone, narrative ordering, level of detail), use positive criteria paired with over-application limits instead of rigid exception lists.

## 3. Close Loopholes and Pair Critical Checks with Deterministic Gates

When verification is costly or wording is vague, an agent can satisfy the literal text without performing the work. Replace vague directives with explicit actions, required fallbacks, and observable evidence:

| Vague phrasing | Bypass risk | Action-explicit phrasing |
| --- | --- | --- |
| "Decide whether source checks are needed" | Declares the document "brief" and skips verification | "Always verify sources whenever figures appear; limit judgment to whether to attach a supporting appendix." |
| "Ensure the configured verification script passes" | Finds no configured script and treats the gate as satisfied | "Run the configured verification script; if none exists, execute the minimal direct check procedure during this task or record `NOT RUN` with the concrete blocker." |
| "Check numerical consistency before finishing" | Claims "checked" without verifying values | "Include checked source paths and item-by-item total and unit verification outcomes in the final report." |

**Separate written evidence from hard enforcement.** Explicit prose surfaces what was done, but prose alone cannot guarantee execution. Move mechanically checkable criteria (syntax, links, totals, units, schema compliance, secret scanning) into deterministic scripts, and enforce non-negotiable release gates in external systems (CI checks, review protection, release pipelines).

## 4. Scope the Four Pre-Addition Questions to Capability-Uplift Rules

Adding instructions the base model already follows reliably wastes context budget and dilutes critical rules. Before adding a **capability-uplift rule** (guidance meant to prevent a model mistake), ask:

1. Does it derive from an enduring principle?
2. Does it hold across shifts in tools and environments?
3. Does violating it produce a recognizable defect?
4. Does the base agent actually violate it without the instruction?

**Do not apply Question 4 to organizational policies or safety gates.** Explicit team policies, approval checkpoints, language-preservation rules, and safety stops remain mandatory even when a current model happens to follow them voluntarily. When Question 4 suggests an older capability-uplift rule may no longer be needed, mark it as a removal candidate and verify with a no-skill (`none`) baseline run before deleting it.

## 5. Avoid Over-Specifying "How" on Open-Ended Tasks

Distinguish personal habits from legitimate standard operating procedures:

- **Over-specifying "how"**: Mandating fixed sentence counts, rigid paragraph templates, or arbitrary drafting order on open-ended work restricts better approaches suited to the task.
- **Legitimate required procedures**: Mandating steps whose omission carries concrete risk — such as verifying source figures before release, checking the Source-of-Truth Location Gate before editing, or obtaining owner approval before restructuring.

## 6. Prevent Meta-Irony and Preserve Tool Neutrality

### Zero Proxy Pass/Fail Quotas
Do not embed arbitrary numeric pass/fail targets in skill prose. Replace every proxy quota with a behavioral criterion:

- **Evaluation sizing**: Use *"one scenario per behavior touched; add near-miss probes when `description` or trigger boundaries change"* instead of fixed scenario counts.
- **Audit completeness**: Allow zero-finding axes and require `file:line` evidence for every finding instead of numeric rubric scores or forced entries per axis.
- **Role balance**: Match role proportions to the domain instead of forcing every skill to fill all three roles.
- **Length signals**: Treat entry-point length checks (such as `W005` in `validate_skill.py`) as progressive-disclosure review cues, not hard pass/fail quotas.

### Host and Skill-Manager Neutrality
Describe actions generically ("read the file", "run the command", "search the repository") rather than coupling instructions to host-specific tool names, host install directories, or specific skill managers:

- *Avoid*: "Call the `Read` tool on `~/.cursor/config.json` to inspect installed skills." <!-- validate-skill: ignore W004 reason="bad example illustration" -->
- *Prefer*: "Read the skill's configuration from the project's guide (`AGENTS.md`, `CLAUDE.md`, etc.) or follow your skill manager's conventions."

Keep task-local environment details inside a dedicated `Prerequisites` or `Environment` section when a skill genuinely requires specific CLI commands, and never reference sibling skills from other repositories inside skill prose.
