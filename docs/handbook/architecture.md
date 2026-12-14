# Architecture, Invariants, Change Flow, and Operations

This document defines the primary structure of `dartworklabs/skills-skills`, the invariants every change must uphold, the HARD-GATE change workflow, and release operations for a public repository that feeds automated internal distribution.

## Primary Structure

Because this repository ships both a natural-language behavioral bundle and a standalone CLI validator, it deliberately departs from the default capability-slice blueprint and adopts a **dual structure: self-contained behavioral bundle plus a single-file 3-layer CLI validator** ([ADR-0001](../adr/0001-blueprint.md), Decision Axes 1 and 3).

### 1. Behavioral Contract Bundle (`skills/skills-engineering/`)

To satisfy the Agent Skills specification and standalone per-skill installation, the skill folder is completely self-contained:

- `SKILL.md`: Thin routing entry point containing operating principles, the four-row mode dispatch table (`create`, `evolve`, `audit`, `eval`), and shared safety gates.
- `references/*.md`: Five 1-hop reference guides (`create.md`, `evolve.md`, `audit-refactor.md`, `prose-standards.md`, `eval-guide.md`). Each dispatch row names both its primary reference and conditional secondary references so every file is reachable in one hop from `SKILL.md`.
- `scripts/validate_skill.py`: Bundled inside the skill directory so standalone installations always ship with the validator.
- `LICENSE`: Duplicated inside the skill folder alongside root `LICENSE` so license notices travel with standalone skill installs and symlinks.

Tests (`tests/`), design records (`docs/`), and CI workflows (`.github/`) live strictly at the repository root. Only skill directories may sit directly beneath `skills/`.

### 2. Static Structural Validator (`scripts/validate_skill.py`)

The validator is distributed as a single PEP 723 Python script runnable via `uv run` with zero separate packaging step. Internally, it enforces a 3-layer CLI dependency direction and Functional Core, Imperative Shell boundaries ([ADR-0001](../adr/0001-blueprint.md), Decision Axes 1 and 3):

```text
[CLI Arguments & Filesystem Loading (Imperative Shell)]
        |  Parse paths, bytes, and symlinks into bounded immutable values
        v
[Frontmatter, Link, Secret, Portability & Graph Rules (Pure Core)]
        |  Return immutable typed findings (no severity discriminator strings)
        v
[Text / JSON Rendering & Exit Code Mapping (Output Shell)]
```

- **Pure Core**: Never touches the filesystem or standard streams. It takes a `SkillSnapshot` value and returns a `ValidationReport` composed of distinct finding types (`ErrorFinding`, `WarningFinding`, `SuppressedFinding`). This lets unit and property tests exercise every rule directly without mocks.
- **Imperative Shell**: Handles argument parsing, bounded UTF-8 file reads, realpath/symlink containment checks, case-preserving directory listing, output rendering (`stdout` for results, `stderr` for execution errors), and exit code mapping (`0`/`1`/`2`).

The accepted cost is maintaining three internal layers inside a single Python file. In return, standalone skill installation avoids import-path breakage and external build steps.

## Invariants

Any violation of the invariants below stops implementation and escalates to design review or an ADR.

| Invariant | Scope | Consequence of violation | Enforcement |
| --- | --- | --- | --- |
| **Fixed skill and catalog names** | `skills/skills-engineering/`, future `skm` catalog name `skills` | Renaming breaks installed project links and selection manifests | `arch-review(review)`, CI |
| **Skill-folder self-containment** | `skills/skills-engineering/**` | `../` links, symlink escapes, or root dependencies break standalone installs | `validate_skill.py`, `verify-skill-repo.py` |
| **Read-only skill directory** | `validate_skill.py` and bundled procedures | Writes inside shared clones pollute all linked projects and break sync | Unit tests, `arch-review(review)` |
| **1-hop reachability** | `SKILL.md` -> `references/*.md` | Files unreachable directly from `SKILL.md` are skipped and obscure dependencies | `validate_skill.py` (`W001`, `W002`) |
| **Host and manager neutrality** | `skills/skills-engineering/**` | Hardcoded agent tools, host paths, or other skill names break portability | `validate_skill.py` (`W004`), `verify-skill-repo.py` |
| **Zero secret-value echo** | Validator diagnostics and CI logs | Echoing matched secrets leaks credentials into logs | `validate_skill.py` unit & property tests |
| **Structural check != behavioral eval** | Skill prose, eval reports, reviews | Passing lint gets mistaken for behavioral correctness, shipping regressions | `arch-review(review)`, `eval-guide.md` |
| **Pre-frozen scenarios** | `tests/evals/` vs `skills/skills-engineering/**` | Post-hoc tests validate edit phrasing instead of behavior | Git commit ordering, `arch-review(review)` |
| **No meta-irony** | `skills/skills-engineering/**` | Embedding proxy quotas ("~120 lines", "rubric score") violates the skill's own principles | `arch-review(review)`, dogfooding `audit` |
| **Location gate and non-interactive safety** | Shared safety gates in `SKILL.md` | Editing deployed copies or applying unapproved refactors causes uncontrolled drift | `tests/evals/`, `arch-review(review)` |

## Change Flow and HARD-GATE

Changes follow the standard sequence:

```text
arch-handbook(read) -> arch-design(spec) -> [Owner Approval] -> arch-design(plan)
  -> Implement -> arch-review(guard) -> arch-review(review) -> arch-handbook(sync)
```

### Dual-Branch HARD-GATE (Axis 6)

HARD-GATE behavior branches by work type ([ADR-0001](../adr/0001-blueprint.md), Decision Axis 6):

- **Standard branch (code, CLI contract, CI, repository structure)**: No production code, test harness, or workflow edits before design approval.
- **Exploratory exception (prose tuning and dogfooding eval loops)**: Within an approved spec, iterative prose refinement and behavioral evaluation may run as bounded spikes (`state spike goal and exit criteria -> run -> record finalized design/evidence`), provided `tests/evals/` scenarios are already frozen before editing prose.

Small edits do not bypass pre-freezing or CLI backward-compatibility checks.

### Project-Specific Guard Signals

In addition to core stop triggers (`T1`-`T8`), halt implementation and escalate to design review or ADR when any of the following occurs:

- Changing `validate_skill.py` CLI arguments, JSON schema, exit codes (`0`/`1`/`2`), rule IDs, or suppression comment syntax (Axis 11 compatibility).
- Removing or narrowing any of the four `skills-engineering` routing modes or shared safety gates (Axis 2 behavioral contract).
- Substituting static validation for behavioral evaluation in verification claims (Axis 4 review truth).
- Introducing host-specific tool rules, skill-manager internals, or private organization names into skill files (public/internal boundary).

## Operations and Release Security

### Public Repository Feeding Automated Internal Distribution

Although `dartworklabs/skills-skills` is a public `Apache-2.0` repository, once registered in the internal `skm` catalog every commit merged to `main` propagates automatically to subscribed workstations within minutes ([ADR-0001](../adr/0001-blueprint.md), Decision Axes 5 and 10).

- **Branch protection and code ownership**: All changes land via pull requests rather than direct pushes to `main`. `.github/CODEOWNERS` assigns `@Sangwon91` as required owner for all paths (`* @Sangwon91`), paired with required CI status checks on `main`.
- **Public-visibility hygiene**: Public CI verifies license parity and secret hygiene without referencing private internal repositories. Before internal catalog registration or releases, run `verify-skill-repo.py` locally to verify full `skm` contract and visibility compliance.
- **Catalog registration**: Registering the logical bundle name `skills` in `skills-skm/catalog.toml` and `bundle-skills.toml` occurs only after implementation, CI, and self-dogfooding pass.

### Recovery and Rollback

Recover from a faulty merge to `main` by opening a `git revert` pull request through normal CI and owner review rather than force-pushing. Subscribed `skm` workstations converge automatically on the next refresh cycle after the revert lands on `main`.

## Current Reality vs Remaining Adopted Targets

### Current Reality

The full local repository implementation is in place across four areas:

- **Skill bundle**: `skills/skills-engineering/` (`SKILL.md`, five 1-hop `references/*.md`, `scripts/validate_skill.py`, and bundled `LICENSE`).
- **Tests and pre-frozen evals**: `tests/test_validate_skill.py`, `tests/test_eval_scenarios.py`, `tests/test_public_hygiene.py`, and `tests/evals/` (`scenarios.json`, `README.md`).
- **Governance, CI, and public docs**: `.github/workflows/ci.yml`, `.github/CODEOWNERS`, root `README.md`, root `LICENSE`, and `AGENTS.md`.
- **Architecture and evaluation records**: `docs/handbook/*.md`, `docs/adr/0001-blueprint.md`, `docs/superpowers/specs/2026-12-14-skills-engineering-design.md`, `docs/superpowers/plans/2026-12-14-skills-engineering-implementation.md`, and `docs/evals/2026-12-14-dogfood-report.md`.

### Remaining Adopted Targets (Stage 5 Release Operations)

Four release operations remain adopted targets until public push and internal catalog onboarding complete:

1. **Pre-push cleanup and full repo contract pass**: Remove the temporary handoff brief (`docs/handoff-brief.md`), configure the public `origin` remote (`dartworklabs/skills-skills`), and re-run `verify-skill-repo.py .` to confirm exit `0` across the entire repository.
2. **Public GitHub push**: Push the verified repository to public `dartworklabs/skills-skills`.
3. **Remote `main` branch protection**: Enable branch protection rules on GitHub `main` requiring pull requests, `@Sangwon91` `CODEOWNERS` approval, and passing `test` and `self-validate` CI checks.
4. **Internal `skm` catalog registration**: Register the logical bundle name `skills` in the separate internal `skm` catalog repository (`skills-skm/catalog.toml` and `bundle-skills.toml`).
