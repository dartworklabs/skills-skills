# Verification Contract and Gates

This document specifies the two-layer review truth for `dartworklabs/skills-skills`: automated static contract gates and pre-frozen behavioral evaluation gates.

## Two-Layer Review Truth

Because this repository ships both executable Python code and natural-language behavioral contracts, green unit tests alone do not prove the skill drives intended agent behavior. Review truth is split into two distinct layers ([ADR-0001](../adr/0001-blueprint.md), Decision Axis 4):

1. **Static contract layer**: Unit/property/integration tests for `validate_skill.py`, self-validation of `skills/skills-engineering/`, public hygiene checks, and `skm` repository contract checks. These run automatically on every pull request and block merge.
2. **Behavioral verification layer**: Blind `none`/`base`/`new` comparisons and near-miss false-trigger probes run against scenarios pre-frozen in `tests/evals/` before prose edits. Verification depth scales across three tiers based on change magnitude.

> Passing `validate_skill.py` verifies syntax, links, self-containment, and portability only. It must never be reported as behavioral verification.

## Gate Catalog

Gates 1–3 are implemented in `tests/` and `.github/workflows/ci.yml`; remote merge-blocking enforcement on `main` activates once Stage 5 remote push and branch protection are configured.

### Gate 1: Validator Unit, Property, and Integration Tests

- **Measures**: Frontmatter parsing and duplicate-key rejection (`E002`), name/description specs (`E003`, `E004`), strict case-sensitive relative link checks (`E005`), symlink/path escape blocking (`E006`), secret detection without value echoing (`E007`), 2-hop/orphan/block-scalar/tool-portability/length warnings (`W001`-`W005`), suppression syntax, CLI exit codes (`0`/`1`/`2`), `--format text|json`, `--fail-on-warn`, read-only directory invariant, and `tests/evals/scenarios.json` schema coverage.
- **Applies when**: Any commit or PR touching `skills/skills-engineering/scripts/validate_skill.py`, `tests/`, or `.github/workflows/`.
- **Procedure**:
  ```bash
  uv run --with pytest --with hypothesis --with pyyaml --with markdown-it-py pytest tests/ -v
  ```
- **Pass criteria and evidence scope**: At least one collected test, zero failures, zero skips. Proves validator rule correctness, output surface stability, and secret redaction; does not measure skill behavioral quality.

### Gate 2: Self-Validation Dogfooding Check

- **Measures**: Whether `skills/skills-engineering/` itself satisfies the Agent Skills specification, 1-hop reference reachability, self-containment, tool neutrality, and zero secret patterns.
- **Applies when**: Any commit or PR touching `skills/skills-engineering/**`.
- **Procedure**:
  ```bash
  uv run skills/skills-engineering/scripts/validate_skill.py --fail-on-warn skills/skills-engineering
  ```
- **Pass criteria and evidence scope**: Exit code `0` — zero errors and zero unsuppressed warnings (only bad-example illustrations with explicit `rule_id` and non-empty `reason` suppression comments are permitted). Guarantees structural and portability compliance of the bundled skill.

### Gate 3: Public Hygiene and `skm` Repository Contract Check

- **Measures**: License parity (`LICENSE` byte-identical to `skills/skills-engineering/LICENSE`), `CODEOWNERS` protection, least-privilege pinned CI workflow YAML, absence of secrets across tracked files, `skills/` directory naming, single-line frontmatter compatibility, absence of cross-bundle skill mentions, and absence of private names in public view.
- **Applies when**: All pull requests (public hygiene via `tests/test_public_hygiene.py` inside the `test` CI job) and before internal `skm` registration/releases (full `verify-skill-repo.py` locally with `origin` configured).
- **Procedure**:
  - Public CI runs `tests/test_public_hygiene.py` inside the `test` job without referencing private internal repositories.
  - Local pre-release check runs:
    ```bash
    python3 "${SKM_DATA_HOME:-${XDG_DATA_HOME:-$HOME/.local/share}}/skm/repos/_basics/scripts/verify-skill-repo.py" .
    ```
- **Pass criteria and evidence scope**: Exit code `0` (zero failures). Guarantees public release hygiene and internal `skm` distribution compatibility.

### Gate 4: Pre-Frozen Behavioral Evaluation (`tests/evals/`)

- **Measures**: Whether `skills-engineering` exhibits expected decisions and avoids forbidden behaviors across `create` (including no-skill-correct triage and existing-router extension), `evolve` (including `audit` escalation), `audit` (including non-interactive/unowned stops), `eval`, Korean prompts with target-language preservation, and near-miss non-triggers.
- **Applies when**: Scaled across three tiers by change magnitude:
  1. **Tier 1 (typo/formatting, no behavioral change)**: Run Gates 1-3 only; note behavioral eval skipped as non-behavioral.
  2. **Tier 2 (narrow behavioral edit to a single guide or rule)**: Pre-freeze the target scenario and run a single-pass `base` vs `new` comparison.
  3. **Tier 3 (new skill authoring, principles/routing/`description`/safety-gate changes, or pre-release dogfooding)**: Run blind `none` vs `new` (or `none` vs `base` vs `new` for revisions) across all pre-frozen scenarios plus near-miss probes.
- **Procedure**: Use an external eval harness if configured; otherwise run the minimal direct procedure defined in `references/eval-guide.md` (clean isolated trials, blind grading against frozen criteria, near-miss trigger check). If execution is impossible in the current environment, record `NOT RUN` with the exact reason rather than inferring a pass.
- **Pass criteria and evidence scope**:
  - Zero regressions against frozen grading criteria and zero false triggers on near-miss probes.
  - Report explicitly states executed tiers, skipped tiers with reasons, grader identity, and blind status.
  - Evidence covers tested scenarios and models only; it does not prove flawlessness on untested prompts.

## Current Verification Status

All local static gates and initial Tier 3 blind behavioral evaluations are active and recorded in [2026-12-14-dogfood-report.md](../evals/2026-12-14-dogfood-report.md). Remote GitHub Actions enforcement on `main` remains a Stage 5 adopted target pending remote push and branch protection activation.

- **Gate 1 (`pytest tests/ -v`)**: Active and passing (`43 passed`, 0 failed, 0 skipped), covering validator unit/property/integration/CLI tests, `tests/evals/scenarios.json` schema checks, and `tests/test_public_hygiene.py`.
- **Gate 2 (`validate_skill.py --fail-on-warn skills/skills-engineering`)**: Active and passing (`errors=0 warnings=0 suppressed=1`, single documented bad-example suppression in `references/prose-standards.md:76`).
- **Gate 3 (Public hygiene & `verify-skill-repo.py`)**: Public hygiene checks pass via `tests/test_public_hygiene.py`. Local `verify-skill-repo.py .` reports zero errors and zero warnings inside `skills/skills-engineering/`; full-repository exit `0` verification awaits Stage 5 remote `origin` setup and pre-push removal of `docs/handoff-brief.md` (unconfigured `origin` currently triggers student-mode checks on root docs).
- **Gate 4 (Pre-frozen behavioral evals)**: Tier 3 blind `none` vs `new` evaluation across all 13 pre-frozen scenarios passes (`new` 10/10 PASS vs `none` 2/10 PASS, 10–0 blind wins, 13/13 trigger accuracy, 0/3 false triggers on near-miss probes).
