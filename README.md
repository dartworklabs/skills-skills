# `skills-skills`

Public `Apache-2.0` agent skill repository providing **`skills-engineering`** — a single routing skill for creating, evolving, auditing, refactoring, and evaluating agent skills as natural-language programs — together with **`validate_skill.py`**, a standalone agent-neutral static structural validator.

## Mental Model & Background

The design of `skills-engineering` is grounded in treating agent skills as natural-language programs executed probabilistically within a finite context window:

- **English**: [Programs Written in Natural Language: Designing and Operating Agent Skills](https://dartwork.io/en/blog/agent-skills-mental-model)
- **Korean**: [자연어로 작성하는 프로그램: 에이전트 스킬 설계와 운영](https://dartwork.io/ko/blog/agent-skills-mental-model)

## Installation

`skills/skills-engineering/` is completely self-contained (`SKILL.md`, `references/`, `scripts/validate_skill.py`, and `LICENSE`) and works across any host that implements the [Agent Skills specification](https://agentskills.io).

### Quick Install (`npx skills`)

Because this repository follows the standard `skills/<name>/SKILL.md` layout, you can install `skills-engineering` directly with the [`skills` CLI](https://github.com/vercel-labs/skills):

```bash
npx skills add dartworklabs/skills-skills
```

To target the single skill explicitly:

```bash
npx skills add dartworklabs/skills-skills --skill skills-engineering
```

### Standalone Install (Copy or Symlink)

Clone the repository and copy or symlink `skills/skills-engineering/` into your agent's skills directory (for example, `~/.agents/skills/skills-engineering` or a project-local skills folder):

```bash
git clone https://github.com/dartworklabs/skills-skills.git
ln -s "$(pwd)/skills-skills/skills/skills-engineering" ~/.agents/skills/skills-engineering
```

### Skill Manager Install

Register `https://github.com/dartworklabs/skills-skills` in your skill manager's repository configuration and enable the `skills-engineering` skill according to your skill manager's conventions.

## Skill Architecture

`skills-engineering` exposes four entry modes from a thin `SKILL.md` router, with all five reference guides reachable in one hop:

```text
skills/skills-engineering/
├── SKILL.md                       # Operating philosophy, 4-mode dispatch, shared safety gates
├── LICENSE                        # Apache-2.0 (travels with standalone installs)
├── references/
│   ├── create.md                  # 4-way triage, standing-rule migration, skill drafting
│   ├── evolve.md                  # Failure-driven root-cause diagnosis & narrowest repair
│   ├── audit-refactor.md          # 6-axis diagnostic rubric & 3-tier refactoring workflow
│   ├── prose-standards.md         # Positive criteria, loophole closing, anti-meta-irony
│   └── eval-guide.md              # Pre-freezing, 3 verification tiers, blind trials & fallback
└── scripts/
    └── validate_skill.py          # Standalone PEP 723 static structural validator
```

### Entry Modes

| Mode | When to Use | Primary Reference |
| --- | --- | --- |
| `create` | Authoring a new skill, running 4-way triage (one-off / project guide / extend router / new skill), or migrating always-loaded project rules | `references/create.md` |
| `evolve` | Revising an existing skill from a concrete observed failure (escalates to `audit` only with owner approval) | `references/evolve.md` |
| `audit` | Auditing or refactoring a legacy skill or library across 6 diagnostic axes and 3 change tiers | `references/audit-refactor.md` |
| `eval` | Pre-freezing scenarios, running blind `none`/`base`/`new` comparisons, probing near-miss false triggers, and reporting evidence honestly | `references/eval-guide.md` |

### Shared Safety Gates

Every mode enforces six non-negotiable gates:

1. **Source-of-Truth Location Gate**: Stop before editing a symlink, skill-manager clone, or deployed copy; move to the canonical source repository or a development worktree.
2. **Target Language Preservation**: Preserve a non-English target skill's language (for example, Korean) when revising or auditing unless translation is explicitly requested.
3. **Non-Interactive Safety Stop**: In unattended runs without an approving owner, emit the diagnostic report and make zero file edits.
4. **Pre-Freeze Before Behavioral Edits**: Lock reproduction prompts, near-miss probes, and grading criteria before editing behavioral prose.
5. **Structural Check Is Not Behavioral Verification**: Never report a passing `validate_skill.py` run as proof of behavioral correctness.
6. **Read-Only Bundled Validator**: Run the bundled structural validator without writing inside any skill folder.

## Static Structural Validator (`validate_skill.py`)

`skills/skills-engineering/scripts/validate_skill.py` is a read-only PEP 723 Python CLI (`Python >= 3.10`, dependencies `pyyaml>=6.0` and `markdown-it-py>=3.0`). It never writes inside the inspected skill directory or its own folder.

### Usage

Run from the repository root with `uv`:

```bash
uv run skills/skills-engineering/scripts/validate_skill.py [--format text|json] [--fail-on-warn] <skill_dir>
```

From inside an installed `skills-engineering` directory:

```bash
uv run scripts/validate_skill.py --fail-on-warn /path/to/target-skill
```

Without `uv`, install dependencies into Python 3.10+ (`pip install 'pyyaml>=6.0' 'markdown-it-py>=3.0'`) and invoke `python3 scripts/validate_skill.py <skill_dir>`.

### Exit Codes

| Exit Code | Meaning |
| --- | --- |
| `0` | Zero errors (and zero active warnings when `--fail-on-warn` is set) |
| `1` | One or more structural errors (or one or more active warnings with `--fail-on-warn`) |
| `2` | Invalid arguments, missing or unreadable `<skill_dir>`, missing dependencies, or unrecoverable I/O error (reported on `stderr`) |

### Rule Catalog

| Rule ID | Class | Check Summary | Suppressible |
| --- | --- | --- | --- |
| `E001` | Error | `SKILL.md` missing or unreadable as UTF-8 text | No |
| `E002` | Error | Missing/unclosed `---` frontmatter, invalid YAML, non-mapping root, or duplicate top-level key | No |
| `E003` | Error | `name` missing, non-string, blank, > 64 chars, invalid slug (`^[a-z0-9]+(-[a-z0-9]+)*$`), or mismatch with folder name | No |
| `E004` | Error | `description` missing, non-string, blank, or > 1,024 chars | No |
| `E005` | Error | Broken relative Markdown/HTML link or image, including case mismatches on case-insensitive filesystems | No |
| `E006` | Error | Relative link escaping skill root (`../`), absolute path link (`/...`), or escaping/broken symlink inside the skill folder | No |
| `E007` | Error | Secret patterns (API tokens, PEM private keys) in text files; never echoes matched secret values in output | No |
| `W001` | Warning | 2-hop reference (`references/**/*.md` reachable only via another file, not directly from `SKILL.md`) | Yes |
| `W002` | Warning | Orphan reference (`references/**/*.md` unreachable from `SKILL.md` and other references) | Yes |
| `W003` | Warning | YAML block scalar (`\|`, `>`) or multi-line `name`/`description` | Yes |
| `W004` | Warning | Hardcoded host-specific tool names or host paths outside `Prerequisites`/`Environment` sections | Yes |
| `W005` | Warning | `SKILL.md` body exceeds 300 lines or 3,000 words (progressive-disclosure review cue, not a pass/fail quota) | Yes |

Suppress intentional warnings (such as bad-example illustrations) with an explicit rule ID and non-empty reason on the flagged line or the immediately preceding line:

```markdown
<!-- validate-skill: ignore W004 reason="bad example illustration" -->
```

Suppressed warnings are counted transparently in text output (`suppressed=N`) and listed in `--format json` output (`schema_version: 1`). Errors (`E001`–`E007`) cannot be suppressed.

### Role Boundary: `validate_skill.py` vs Repository Contract Checkers

`validate_skill.py` and repository contract checkers have distinct responsibilities:

- **`validate_skill.py` (single skill folder)**: Validates standalone Agent Skills spec compliance, case-sensitive relative links, self-containment, 1-hop reference reachability, secret hygiene, and cross-agent portability for one skill directory.
- **Repository contract checkers (multi-skill repository)**: Validate repository-level invariants across all skills — such as `skills/` directory layout, cross-bundle skill name collisions, catalog manifest parity, and git-tracked public-visibility hygiene.
- **Behavioral evaluation (`tests/evals/` and `references/eval-guide.md`)**: Neither static checker measures whether an agent triggers a skill accurately or follows its judgment principles. Pair static checks with pre-frozen behavioral evaluations.

## External Evaluation Tool Examples

To stay host- and vendor-neutral, `skills-engineering` does not bundle an LLM-calling evaluation runner. Pair the pre-frozen scenarios in `tests/evals/` (or your own skill's frozen scenarios) with any external evaluation harness:

- **[promptfoo](https://www.promptfoo.dev/)**: Run `none`/`base`/`new` comparison matrices and grade outputs with assertions or blind LLM rubrics.
- **[Inspect AI](https://inspect.aisi.org.uk/)**: Execute isolated multi-turn agent evaluation trials in Python with reproducible scoring logs.
- **[OpenAI Evals](https://github.com/openai/evals)** or custom CI harnesses invoking your agent CLI in clean working directories.

When no external harness is configured, `references/eval-guide.md` defines a minimal direct verification procedure and explicit `NOT RUN` reporting rules.

## Development & Verification

Run the automated test suite and self-validation check locally:

```bash
uv run --with pytest --with hypothesis --with pyyaml --with markdown-it-py pytest tests/ -v
uv run skills/skills-engineering/scripts/validate_skill.py --fail-on-warn skills/skills-engineering
```

## License

Licensed under the [Apache License, Version 2.0](LICENSE). A byte-identical copy of the license is bundled inside `skills/skills-engineering/LICENSE` for standalone skill installations.
