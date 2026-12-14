# ADR-0001: `skills-skills` Blueprint Decision

| | |
| --- | --- |
| **Number** | ADR-0001 |
| **Title** | `skills-skills` Blueprint Decision |
| **Status** | Approved |
| **Decision Date** | 2026-12-14 |
| **Decision Maker** | Sangwon Lee (`@Sangwon91`) |
| **Sources** | `docs/handoff-brief.md`, `agent-skills-mental-model` blog post (EN) |

## Context

`dartworklabs/skills-skills` is a public `Apache-2.0` repository providing full-lifecycle engineering guidance for agent skills (`skills-engineering`) together with a bundled, agent-neutral static validator (`scripts/validate_skill.py`). Although the repository is public, `main` will also serve as an automated distribution source for the internal `skm` catalog under the logical bundle name `skills`.

Before implementation, the repository needed explicit blueprint decisions across the 11 design axes, including where it intentionally departs from the default capability-slice blueprint.

## Decision — Adopted Axes and Blueprint Departures

**Design Axes Covered:** Axes 1 through 11

1. **Axis 1 (Primary Structure) — Blueprint Departure: Dual structure (behavioral bundle + single-file 3-layer CLI)**
   - The skill lives in a self-contained folder `skills/skills-engineering/` (`SKILL.md`, five 1-hop `references/*.md`, `scripts/validate_skill.py`, `LICENSE`) conforming to the Agent Skills specification and standalone installation.
   - The validator ships as a single PEP 723 Python script for zero-packaging portability, structured internally into `command/load shell -> pure core -> output shell`.
2. **Axis 2 (Domain Identity) — Behavioral contract + public CLI surface contract**
   - Core domain models are natural-language decision/safety contracts for skills and deterministic validation rules, JSON/text output formats, suppression syntax, and exit codes (`0`/`1`/`2`) for the validator.
3. **Axis 3 (FDDD Scope) — Inverted for skill prose; spirit-only FC/IS for the validator**
   - Skill prose expresses behavioral policy directly.
   - `validate_skill.py` separates pure rule evaluation from filesystem/stream I/O and models outcomes with distinct immutable types (`ErrorFinding`, `WarningFinding`, `SuppressedFinding`) rather than string severity discriminators.
4. **Axis 4 (Review Truth) — Two-layer truth (static contract + behavioral evals)**
   - Static checks (`pytest`, `validate_skill.py --fail-on-warn`, public hygiene, `verify-skill-repo.py`) and behavioral evals (pre-frozen `tests/evals/` blind `none`/`base`/`new` + near-miss probes) are kept strictly distinct; static passes never substitute for behavioral verification.
5. **Axis 5 (Review Timing) — Pre-merge release gate**
   - Because `main` feeds automated `skm` distribution, every change requires PR review via `.github/CODEOWNERS` (`* @Sangwon91`) and passing CI checks before merge.
6. **Axis 6 (HARD-GATE Target) — Dual branch (standard + exploratory exception)**
   - Code, CLI surface, CI, and structural changes enforce no implementation before design approval.
   - Prose tuning and dogfooding eval loops within an approved spec may use bounded exploratory spikes only after `tests/evals/` scenarios are pre-frozen.
7. **Axis 7 (Canonical Medium & Handbook Role) — Git-versioned files + Handbook as rationale/invariant owner and index**
   - Runtime authority lives in `skills/`, `tests/`, `.github/`, and `README.md`; `docs/handbook/` owns rationale, invariants, and verification procedures while indexing authoritative files.
8. **Axis 8 (Handbook Responsibility Layout) — Lean 3-topic Markdown-only Handbook (no HTML/PDF publisher)**
   - Three English topics (`purpose-and-domain.md`, `architecture.md`, `verification.md`) assign all three mandatory roles (`purpose`, `architecture`, `verification`) once each and cover all seven coverage questions.
9. **Axis 9 (Economic / Cost Gate) — Listing budget + change-proportional eval tiers**
   - One routing skill entry point (`description` <= 1,024 chars) preserves startup listing budgets; behavioral evals scale across three tiers by change magnitude.
10. **Axis 10 (External Review Authority) — Owner `CODEOWNERS` + Apache-2.0 public community + internal `skm` contract**
    - Public standards (Agent Skills spec) and internal distribution checks (`verify-skill-repo.py`) remain cleanly separated.
11. **Axis 11 (Temporal Compatibility) — Frozen skill identifier + backward-compatible validator CLI surface**
    - The skill name `skills-engineering` and `validate_skill.py` CLI arguments, exit codes, rule IDs (`E001`-`E007`, `W001`-`W005`), JSON schema, and suppression comment syntax remain backward compatible once published.

## Trade-offs

**Benefits:**
- Zero lines copied from Anthropic's `skill-creator`, avoiding upstream merge conflicts, host-specific CLI lock-in (`claude -p`), and self-contradictions with the repository's own design principles.
- Complete standalone portability of `skills/skills-engineering/` without `_shared/` folders or repository-root dependencies.
- High testability of `validate_skill.py` via a pure evaluation core despite single-file distribution.
- Lean English documentation across the entire public repository without HTML/PDF build toolchain overhead.

**Costs and sacrifices:**
- No built-in LLM evaluation runner or automatic trigger-optimization loop; quantitative multi-run execution is delegated to external harnesses or a minimal direct procedure.
- Maintaining internal 3-layer separation inside one Python script requires discipline as rule count grows.
- Operating a public repository with automated internal distribution requires maintaining `.github/CODEOWNERS` and branch protection rules on `main`.

## Alternatives Considered

| Alternative | Why not selected |
| --- | --- |
| Fork and extend Anthropic's `skill-creator` | Creates recurring upstream merge conflicts, ties execution to Claude-specific CLI flags, and contradicts tool-neutrality principles |
| Split `create`, `evolve`, `audit`, and `eval` into four separate micro-skills | Multiplies startup listing budget consumption by 4x and introduces trigger overlap among sibling descriptions |
| Package `validate_skill.py` as a multi-module root Python package | Breaks standalone per-skill installation and `skm` symlink distribution, violating self-containment |
| Bundle an LLM-calling eval runner inside `scripts/` | Couples the skill to specific model APIs, credentials, and cost controls, undermining tool neutrality |
| Maintain a multi-chapter Handbook with HTML/PDF publication pipeline | Adds Pandoc/Playwright/Chromium/font maintenance overhead disproportionate to a single-skill repository |

## Consequences

- All files in `skills/skills-engineering/` must remain self-contained, tool-neutral, read-only at runtime, and 1-hop reachable from `SKILL.md`.
- `tests/evals/` scenarios must be committed before authoring `skills/skills-engineering/SKILL.md` and `references/*.md`.
- Any breaking change to `validate_skill.py` CLI surface, rule IDs, JSON schema, or suppression syntax requires an Axis 11 compatibility review and a new ADR.
- This ADR is frozen upon approval and commit to `main`; future changes must be recorded in superseding or partially-superseding ADRs.
