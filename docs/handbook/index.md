---
handbook_format: markdown
catalog_schema: 1
---

# `skills-skills` System Handbook

This Handbook documents the purpose, adopted architecture, invariants, verification gates, and release operations of the public agent skill repository `dartworklabs/skills-skills`. During routine work, read only the catalog entries relevant to the task and verify current state directly in the authoritative sources listed under the `purpose` role.

## Catalog

Read topics top to bottom when doing a full pass, or select only the rows whose `responsibility` and `read or update when` match the current task.

| role | file | responsibility | read or update when |
| --- | --- | --- | --- |
| `purpose` | [purpose-and-domain.md](purpose-and-domain.md) | Project purpose, per-area sources of truth, skill-engineering domain concepts, key contract values, public/internal boundaries, and glossary | Changing sources of truth, core terminology, public repository boundaries, or skill design philosophy |
| `architecture` | [architecture.md](architecture.md) | Dual primary structure (behavioral skill bundle + single-file 3-layer CLI validator), self-containment/1-hop/tool-neutrality invariants, change workflow, and `main` release security | Modifying folder structure, routing/reference contracts, validator boundaries, HARD-GATE rules, or release/CI operations |
| `verification` | [verification.md](verification.md) | Two-layer review truth (static contract checks + pre-frozen behavioral evals), test commands, pass criteria, and evidence boundaries | Changing test strategy, CI workflows, validator rules, evaluation scenarios, or pre-merge review gates |

## Semantic File Map

Representative path patterns and update triggers across the repository.

| Path pattern | Responsibility | Current state | Review alongside |
| --- | --- | --- | --- |
| `docs/handbook/*.md` | Current adopted structure, rationale, invariants, verification, and operations | Current reality | Sync via `arch-handbook(sync)` whenever authoritative sources change |
| `docs/adr/NNNN-*.md`, `docs/adr/index.md` | Immutable decision records for irreversible/trade-off choices and derived index | Current reality | Approved ADRs are frozen; new ADRs update `index.md` and Handbook citations together |
| `docs/superpowers/specs/*.md`, `docs/superpowers/plans/*.md` | Design specs and task-level implementation plans | Current reality | Require explicit approval before implementation |
| `docs/evals/*.md` | Recorded self-audit, pre-frozen behavioral evaluation, and architecture review reports | Current reality | Keep static structural checks separated from behavioral verification outcomes |
| `skills/skills-engineering/SKILL.md` | Single routing entry point, operating principles, and shared safety gates | Current reality | Maintain 1-hop parity with `references/*.md`; pre-freeze `tests/evals/` before edits |
| `skills/skills-engineering/references/*.md` | Mode guides (`create`, `evolve`, `audit-refactor`) and shared standards (`prose-standards`, `eval-guide`) | Current reality | Must be directly reachable in 1 hop from `SKILL.md` |
| `skills/skills-engineering/scripts/validate_skill.py` | Agent-neutral PEP 723 static structural validator for any single skill folder | Current reality | Check CLI surface compatibility (flags, exit codes, rule IDs, suppression syntax) |
| `tests/` | Unit/property/integration tests for `validate_skill.py`, public hygiene tests, and pre-frozen self-evals (`tests/evals/`) | Current reality | Pre-freeze behavioral scenarios before editing skill prose |
| `.github/workflows/ci.yml`, `.github/CODEOWNERS` | CI verification gates and `main` auto-deployment review protection | Current reality | Preserve least privilege, action pinning, and public-visibility hygiene |
| `README.md`, `LICENSE` | Public guide (English/Korean blog links, installation, role boundaries, external eval tool examples) and `Apache-2.0` notice | Current reality | Keep `skills/skills-engineering/LICENSE` byte-identical to root `LICENSE` |
