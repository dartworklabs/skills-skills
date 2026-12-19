# Apply the skill boundary decision

Goal: make creation and audit use the same boundary test. The owner approved [the design](../specs/2026-12-19-skill-boundaries.md) at `15f0427` on 2026-12-19.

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

## Task 1. Freeze the evaluation

- [ ] Step 1: Add repository, lifecycle, format and editing cases in `tests/evals/scenarios.json`. Confirm the old inventory test flags the additions.
- [ ] Step 2: Update `tests/test_eval_scenarios.py` and `tests/evals/README.md`. Run the schema test. Expect all original cases unchanged and all new IDs covered. Commit before prose edits.

## Task 2. Apply the decision

- [ ] Step 1: Add the decision test in `skills/skills-engineering/SKILL.md`. Apply it in `references/create.md` and `references/audit-refactor.md` under that skill. Check that approval gates, public names and mode dispatch remain intact.
- [ ] Step 2: Compare masked responses for all cases under the three conditions in the verification contract. Expect no regression or false trigger. Record limitations and any follow-up in `docs/evals/2026-12-19-skill-boundaries.md`. Commit the guidance and findings.

## Task 3. Review and sync

- [ ] Step 1: Compare the diff against the design. Sync the purpose and verification topics in `docs/handbook/`. Check that current evidence and historical baselines are distinct.
- [ ] Step 2: Run the full test suite, strict self-validation and repository checker specified in `docs/handbook/verification.md`. Expect no failures. Commit the synchronized documents and open a PR.
