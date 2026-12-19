# Purpose, Sources of Truth, and Domain

This document explains why `dartworklabs/skills-skills` exists, where the authoritative truth for each area lives, how the skill-engineering domain is modeled, and where public and internal boundaries lie.

## Project Purpose

`dartworklabs/skills-skills` is a public `Apache-2.0` repository that packages disciplined engineering practices for designing, evolving, auditing, refactoring, and evaluating agent skills. Its primary deliverables are a single routing skill (`skills-engineering`) and a bundled, agent-neutral static validator (`validate_skill.py`).

When teams expand agent skills informally in natural language, three recurring failure modes raise maintenance costs. Enduring principles, local procedural caveats, and project-specific paths tangle inside a single file and contradict one another. Proliferating micro-skills with overlapping descriptions exhaust startup listing budgets and confuse trigger selection. Without lightweight structural checks and minimal behavioral verification, maintainers hesitate to revise broken skills.

This repository treats agent skills as *natural-language programs* that require modularity, clear role separation, static verification, and tiered behavioral evaluation. Every artifact inside the skill folder is self-contained and independent of any single agent host or skill manager ([ADR-0001](../adr/0001-blueprint.md), Decision Axes 1, 2, 7).

## Sources of Truth by Area

The Handbook owns the current design rationale, invariants, and verification procedures while acting as an index to implementation sources of truth. Verify current reality directly in the files listed below ([ADR-0001](../adr/0001-blueprint.md), Decision Axis 7).

| Area | Authoritative source | Current state | Handbook role |
| --- | --- | --- | --- |
| Skill behavioral contract (principles, routing, mode guides, safety gates) | `skills/skills-engineering/SKILL.md`, `skills/skills-engineering/references/*.md` | Current reality | Documents invariants, rationale, and constraints |
| Static validator CLI surface and rule implementation | `skills/skills-engineering/scripts/validate_skill.py` | Current reality | Documents CLI contract, rule boundaries, and rationale |
| Self-evaluation scenarios and automated test suite | `tests/evals/scenarios.json`, `tests/` | Current reality | Documents pre-freeze policy and two-layer review truth |
| Recorded dogfooding audit and behavioral evaluation evidence | `docs/evals/2026-12-14-dogfood-report.md`, `docs/evals/2026-12-19-skill-boundaries.md` | Current reality | Summarizes active gate status without conflating lint with behavior |
| Release security and CI gates | `.github/workflows/ci.yml`, `.github/CODEOWNERS` | Current reality (remote branch protection pending Stage 5) | Documents pre-merge gates and public-visibility rules |
| Public documentation and license notice | `README.md`, `LICENSE`, `skills/skills-engineering/LICENSE` | Current reality | Documents information boundary between skill prose and README |
| Current design rationale, invariants, and verification gates | `docs/handbook/*.md` | Current reality | Direct owner |
| Historical decision context and alternative comparisons | `docs/adr/NNNN-*.md` (indexed by `docs/adr/index.md`) | Current reality (`ADR-0001` approved) | Distills active conclusions and constraints without requiring ADR reads |

## Skill-Engineering Domain Model

The core domain is not business entities. It consists of **natural-language behavioral contracts** paired with a **public CLI surface contract** ([ADR-0001](../adr/0001-blueprint.md), Decision Axis 2).

### Three Instruction Roles Plus Environment Details

Every instruction in an agent skill belongs to one of four distinct layers:

- **Principles**: Enduring judgment criteria and conflict priorities when trade-offs arise. Core integrity invariants carry an explicit, closed list of permitted exceptions so surrounding document conventions do not erode them.
- **Situational guidelines**: Context-specific structures and criteria for particular audiences, formats, or stages. They live in 1-hop `references/*.md` files so the agent loads them only when relevant.
- **Required procedures and checks**: Mandatory steps, approval gates, and deterministic checks where omission creates significant risk. Mechanically verifiable checks belong in deterministic scripts rather than prose.
- **Environment and tool details**: Static facts such as paths, template locations, and CLI commands that the agent cannot infer. They belong in a dedicated prerequisites block beside the task or are delegated to project-level guides (`AGENTS.md`).

### Repository and skill boundaries

For repository placement, compare ownership, review expectations and release cycles. Stable standards and rapidly changing tools may need separate releases. Each production workflow still carries the checks it needs to deliver a trustworthy result.

For skill scope, compare the request, editable source and completion criteria. A single entry point can route planning, production and review to different references and stop at the requested stage. Different renderers may share that entry point while retaining their own output checks. Independent editing rights, preservation rules or installation needs can justify separate entry points even when the previews match.

The operating philosophy in `skills/skills-engineering/SKILL.md` owns this decision. The creation guide applies it when extending a router. The audit guide asks what each existing caller and partial installation would gain or lose. Guidance on scope grants no permission to merge or rename a published skill.

### Full-Lifecycle Routing Modes

`skills-engineering` covers the entire skill lifecycle through four direct entry rows without weakening creation triggers:

- **`create`**: Runs four-way triage (one-off fix, project guide, extend an existing routing skill with a reference file, or new shared skill), handles standing-rule migrations from always-loaded project rule files, and drafts role-separated skills with pre-frozen `none` vs `new` checks.
- **`evolve`**: Traces a concrete failure through the applicable instructions before proposing a repair. A clear governing policy can resolve a stale local exception. If a competing path would still permit the failure or policy precedence is unresolved, explain the conflict and pause for explicit approval to audit the affected scope. Unrelated cleanup does not block a local fix.
- **`audit`**: Evaluates legacy skills or skill libraries on a six-axis diagnostic rubric and executes owner-approved refactoring across three change tiers (same-file reorganization, load-path change, policy/scope change).
- **`eval`**: Applies pre-frozen scenarios, tiered verification gates, blind `none`/`base`/`new` comparisons, near-miss false-trigger probes, and a fallback minimal manual procedure when no automated harness is present.

### Key Contract Values and Rationale

Even when code or external specifications are authoritative at runtime, the Handbook records critical thresholds alongside their rationale and source location.

| Parameter | Current value | Rationale | Authoritative location |
| --- | --- | --- | --- |
| Skill name format and length | `^[a-z0-9]+(-[a-z0-9]+)*$`, max 64 chars | Matches the Agent Skills specification and ensures portable folder/link names | `skills/skills-engineering/scripts/validate_skill.py` (`SKILL_NAME_RE`, `MAX_NAME_LENGTH`) |
| `description` limit and style | Max 1,024 chars; single-line YAML string recommended | Enforces the Agent Skills ceiling and warns on block scalars (`\|`, `>`) to avoid parser divergence with line-based frontmatter readers | `skills/skills-engineering/scripts/validate_skill.py` (`MAX_DESCRIPTION_LENGTH`, `W003`) |
| `SKILL.md` length review signal (`W005`) | Warning above 300 body lines or 3,000 body words (excluding frontmatter) | Acts as a progressive-disclosure review cue rather than a pass/fail quota, avoiding Goodhart's law while catching entry-point bloat | `skills/skills-engineering/scripts/validate_skill.py` (`W005_MAX_LINES`, `W005_MAX_WORDS`) |
| Bounded text read and secret placeholder filter | 2 MiB max text read (`BINARY_SNIFF_BYTES = 8192`); minimum 8 distinct characters for secret matches | Prevents memory exhaustion on large/binary assets and avoids false positives on dummy placeholder tokens | `skills/skills-engineering/scripts/validate_skill.py` (`TEXT_LIMIT`, `MIN_SECRET_DISTINCT_CHARS`) |
| Validator exit codes and JSON schema | `0` pass, `1` validation error (or warning with `--fail-on-warn`), `2` tool/argument/environment error; JSON `schema_version: 1` | Separates skill defects from execution failures and keeps machine-readable output backward compatible | `skills/skills-engineering/scripts/validate_skill.py` (`compute_exit_code`, `SCHEMA_VERSION`) |

## Public and Internal Boundaries

This repository is public under `Apache-2.0` and is also designed for internal distribution through the `skm` catalog under the logical name `skills`.

- **Canonical language**: All repository documentation (`README.md`, `AGENTS.md`, `docs/`) and the `skills/skills-engineering/` bundle are written in English for public accessibility and multi-model token efficiency. `README.md` links to both the English and Korean mental-model blog posts.
- **Information boundary**: Skill prose never hardcodes specific agent host products, third-party eval tool names, or skill-manager internals. External tool examples live exclusively in root `README.md`. Private internal repository or organization names never appear in public-visible files.
- **Target-skill language preservation**: Although `skills-engineering` is authored in English, revising or refactoring an existing non-English skill (such as Korean) must preserve that skill's original language rather than translating it.

## Glossary

| Term | Meaning in this repository |
| --- | --- |
| **1-hop reference** | A layout where every bundled `references/*.md` file is linked directly from `SKILL.md`. Auxiliary cross-links between files already directly reachable from `SKILL.md` are allowed; only files unreachable directly from `SKILL.md` trigger a 2-hop warning. |
| **Pre-frozen scenarios** | Reproduction prompts and grading criteria committed before modifying skill prose so evaluations measure behavioral improvement rather than echoing the edit wording. |
| **Near-miss probe** | A prompt sharing vocabulary with the skill's domain where the skill must *not* trigger, used to measure false-trigger rates. |
| **Source-of-truth location gate** | A mandatory pre-edit check confirming whether a target skill path is a symlink, skill-manager clone, or deployed copy so edits happen only in the canonical source repository or development worktree. |
| **Validator role boundary** | `validate_skill.py` checks single-skill-folder spec compliance and portability; repository contract checkers (such as `verify-skill-repo.py`) check repository layout, catalog collisions, and public-visibility hygiene. |
