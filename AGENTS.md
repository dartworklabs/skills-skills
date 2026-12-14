# `skills-skills` Project Guide

This repository is `dartworklabs/skills-skills`, a public agent skill repository licensed under `Apache-2.0`. Follow this entry contract before modifying code, skills, or documentation.

## Handbook Entry and Navigation Contract

1. Before starting any new feature, behavioral change, refactor, or verification rule change, read [docs/handbook/index.md](docs/handbook/index.md) and load only the relevant topics (`arch-handbook(read)`).
2. Verify current reality in the authoritative sources listed in [docs/handbook/purpose-and-domain.md](docs/handbook/purpose-and-domain.md), and read design rationale, invariants, and verification gates from the corresponding Handbook topics.
3. Follow the standard change sequence:
   `arch-handbook(read) -> arch-design(spec) -> arch-design(plan) -> implement -> arch-review(guard) -> arch-review(review) -> arch-handbook(sync)`
4. Record irreversible or high-trade-off decisions, blueprint departures, and CLI surface compatibility changes as new ADRs in `docs/adr/`, updating `docs/adr/index.md` in the same change. Never edit the body of an approved ADR.

## Repository Invariants

- **Fixed identifiers**: The single routing skill is `skills-engineering` (`skills/skills-engineering/SKILL.md`), and its future `skm` catalog logical name is `skills`. Do not rename either.
- **Canonical language**: All public documentation (`README.md`, `AGENTS.md`, `docs/`) and the `skills/skills-engineering/` bundle are authored in English.
- **Self-containment and tool neutrality**: Files inside `skills/skills-engineering/` must never reference paths outside the skill folder (`../`), write inside the skill folder, or hardcode host-specific agent tools, paths, or skill managers.
- **Pre-frozen evaluation scenarios**: Before editing skill prose that changes behavior, commit the reproduction inputs and grading criteria under `tests/evals/`.
- **Preserve `skm` metadata**: Do not add `.agents` or `.claude` to `.gitignore`, and never delete symlinks under `.agents/skills/` or `.claude/skills`.
