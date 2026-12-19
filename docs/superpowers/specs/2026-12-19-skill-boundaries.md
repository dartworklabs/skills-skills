# How to decide which skills belong together

## Goal and scope

An author should be able to explain why two procedures share an entry point, why two skills ship separately, and what a user would lose in either arrangement. Apply the same test during creation and audit. Keep existing names, approval gates, modes, validator behavior and deployment settings intact. This guidance authorizes no migration.

## Current authority and state

Question under review: how authors choose boundaries. Base revision: `5905e2b`.

| Role | Handbook path | Source and verified behavior |
| --- | --- | --- |
| purpose | docs/handbook/purpose-and-domain.md | `skills/skills-engineering/SKILL.md` distinguishes principles, situational guidance, procedures and environment details. It does not give authors a common decision rule for grouping skills. |
| architecture | docs/handbook/architecture.md | `references/create.md` under the skill covers extending an existing router. Its sibling `audit-refactor.md` protects incoming callers and published names. |
| verification | docs/handbook/verification.md | `tests/evals/scenarios.json` supplies behavioral criteria separately from the static validator and CI. |

## Invariants to preserve

Preserve self-contained installation, direct reference links, target language, owner approval, existing callers and per-task checks. Keep repository paths and distribution procedures outside the portable guidance.

## Rationale and constraints

The purpose and architecture topics assign reusable judgments to the skill and environment facts to project guides. A single entry point reduces competition between stages but can hide independent authoring responsibilities. Splitting by tool preserves individual installs but can strand a necessary check. Optimizing only for fewer names misses both risks.

## Conflicts and unknowns

A shared artifact may have independently edited sources. Where ownership, standalone use or acceptance tests are unknown, describe what must be verified and preserve current access. No validator or repository layout changes are needed.

## Decision

1. Group repositories by responsibility and maintenance needs. Separate stable integrity rules from fast-changing production toolkits when they need different owners, review or release cycles. Keep the minimum checks for each production task with it.
2. For a skill, state what the user asks for, which artifact or state changes and what must hold when finished. Separate independently maintained results with different acceptance criteria, even when they share a file.
3. Keep planning, implementation and review together when they serve one lifecycle and the same outcome. Allow a request to end at any stage.
4. Put format and tool variants behind direct references when they preserve that outcome. Keep format-specific validation there.
5. Retain independent entry points when installation scope or editing contracts differ. Check partial installs before recommending consolidation. A tool name alone does not decide the boundary.

Use one worked example. Arranging supplied claims into timed slides belongs with deck production. Revising an argument or assessing citation support is separate. An independently edited canvas may require its own workflow even if both outputs look identical. Present this guidance in the operating philosophy and apply it in the create and audit guides.

## Verification and stopping rule

Axis 6 permits bounded prose evaluation after approval. Commit additional boundary cases before changing prose. Run the existing suite and new cases with no guidance, baseline and candidate under matched conditions. Mask conditions for grading. Check for false triggers, lost safeguards and independent installation regressions. Stop on a failed criterion and record the evidence. Keep static tests, strict validation and public hygiene results separate from behavioral findings.

## Approval

The requesting owner explicitly approved revision `15f0427` on 2026-12-19 for implementation and a pull request. Publication remains separate.
