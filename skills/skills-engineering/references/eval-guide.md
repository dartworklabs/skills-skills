# Evaluating Agent Skills (`eval`)

Use this guide when designing evaluation scenarios, selecting verification tiers, running blind behavioral comparisons, or probing near-miss false triggers.

If evaluation failures lead to skill prose edits, also load [references/prose-standards.md](prose-standards.md).

## Core Rule: Pre-Freeze Scenarios Before Editing Prose

Freeze reproduction prompts, near-miss probes, expected behaviors, forbidden behaviors, and grading criteria **before** modifying skill prose that changes behavior. Scenarios written after an edit tend to reward the wording of the patch instead of measuring real behavioral improvement.

| Mode | Required Baseline Comparison | Additional Probes |
| --- | --- | --- |
| `create` | `none` (no skill) vs `new` (candidate skill) | Near-miss probes for trigger boundaries; no-skill-correct triage scenarios when applicable |
| `evolve` | `base` (prior skill) vs `new` (revised skill) | Add `none` when testing whether a rule is still necessary; add near-miss probes if `description` or trigger boundaries changed |
| `audit` | Tier 1: diff review only; Tier 2 (load-path change): `base` vs `new`; Tier 3 (policy/scope/pruning): `none` vs `base` vs `new` | Mandatory `none` baseline before deleting capability-overlap removal candidates; near-miss probes whenever `description`, names, or scope change |

Never modify existing `evals/` files or grading criteria in the same change as skill prose edits without separate explicit owner approval.

## Scenario Sizing (Behavioral Criteria, No Fixed Quotas)

Size scenarios to the behaviors at risk rather than a fixed numeric quota:

- Write **one scenario per behavior touched** (including triage, safety stops, escalations, and language preservation when relevant).
- Include **no-skill-correct** scenarios whenever triage or scope boundaries are under test (requests that should be resolved as a one-off task or recorded in a project guide rather than turned into a skill).
- Add **near-miss probes** — prompts sharing vocabulary with the skill's domain where the skill must *not* trigger — whenever `description`, routing structure, or trigger boundaries change.
- Include realistic non-English prompts when the skill may be invoked in multiple languages or must preserve a target skill's non-English language.

## Three Verification Tiers

Scale verification depth to the magnitude and risk of the change:

### Tier 1: Static Structural Check (Every Commit)
Run the bundled read-only validator from this skill's directory:

```bash
uv run scripts/validate_skill.py --fail-on-warn <target_skill_dir>
```

Also run any repository contract checker declared in the project's guide (`AGENTS.md`, `CLAUDE.md`, etc.).

- **What Tier 1 proves**: Valid YAML frontmatter, spec-compliant `name` and `description`, case-sensitive relative links, self-containment (no `../` or escaping symlinks), 1-hop reference reachability, secret hygiene, and host/tool neutrality.
- **What Tier 1 never proves**: Whether an agent triggers the skill accurately or follows its behavioral instructions. Never report a Tier 1 pass as behavioral verification.

### Tier 2: Narrow Behavioral Spot Check (Targeted Minor Edits)
Appropriate for a narrow fix in a single reference file or isolated rule where principles, routing, load paths, and `description` remain unchanged.

- Run a single-pass `base` vs `new` comparison on the pre-frozen failure reproduction scenario and any directly adjacent regression scenarios.

### Tier 3: Full Blind Behavioral & Trigger Evaluation (Major Changes & Adoption)
Required for new skill creation (`create`), principle or safety-gate changes, load-path reorganizations (change Tier 2 or 3 in [references/audit-refactor.md](audit-refactor.md), numbered separately from the verification tiers here), trigger/`description` changes, capability-overlap pruning, and pre-release adoption.

- Run isolated clean-context trials comparing `none`, `base` (for revisions), and `new`.
- Run all pre-frozen near-miss false-trigger probes.
- Include held-out scenarios when available to guard against overfitting to development prompts.
- Grade anonymized trial outputs blind against pre-frozen grading criteria.

## Execution Procedure (Delegation Without Loopholes)

Follow the first applicable path below. Never treat a missing harness as a passing check.

### Path A: Repository Eval Harness or External Eval Tool Exists
Run the project's configured eval harness or external evaluation tool against the pre-frozen scenarios according to the project's guide or tool documentation. Record the exact command, scenario set, model identifier, and grading method.

### Path B: No Automated Harness Exists — Minimal Direct Verification Procedure
Execute this procedure directly during the task:

1. **Confirm freeze**: Verify that the scenarios and grading criteria were locked before the candidate prose edits (for example, via git history or pre-edit record).
2. **Run isolated trials**: Execute each required condition (`none`, `base`, `new`) in a clean context with no cross-trial state, no condition labels revealed to the tested agent, and no grading rubric leaked into the prompt.
3. **Probe near-misses**: Run each near-miss prompt in a clean context and record whether the skill triggered or remained inactive.
4. **Grade blind**: Strip condition identifiers from trial outputs (assign neutral labels such as A/B/C) and grade each output against the pre-frozen expected and forbidden behavioral criteria.
5. **Compare outcomes**: Confirm `new` improves over `none`/`base` with zero regressions on frozen criteria and zero false triggers on near-miss probes.

### Path C: Execution Is Impossible in the Current Environment
If clean isolated trials cannot be executed (for example, no trial runtime, no model access, or non-interactive environment constraints), record behavioral verification explicitly as **`NOT RUN`** and state:

- The exact blocking reason.
- Which scenarios and conditions remain unverified.
- What must be run before release or adoption.

## Mandatory Verification Report Fields

Every evaluation report must include all five fields:

1. **Tiers executed**: Exact tiers run (Tier 1, Tier 2, Tier 3), commands executed, and pass/fail summaries.
2. **Tiers skipped and reasons**: Any tier not executed (or `NOT RUN`) with its concrete reason.
3. **Grader identity**: Who or what graded behavioral outputs (human owner, fresh blind reviewer, automated rubric judge, or N/A if `NOT RUN`).
4. **Blind status**: `blind` or `non-blind` (if `non-blind`, state why blind grading was unavailable).
5. **Explicit evidence boundary**: Separate static structural outcomes (`validate_skill.py`) from behavioral outcomes, and state clearly that behavioral results apply only to the tested scenarios and models.
