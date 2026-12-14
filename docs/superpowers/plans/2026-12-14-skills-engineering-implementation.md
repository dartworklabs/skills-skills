# `skills-engineering` & `validate_skill.py` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build and dogfood the public `dartworklabs/skills-skills` repository: pre-frozen self-evaluation scenarios (`tests/evals/`), the agent-neutral PEP 723 static validator (`skills/skills-engineering/scripts/validate_skill.py`), repository governance/CI, the English canonical `skills-engineering` routing skill bundle (`SKILL.md` + 5 1-hop `references/*.md`), and public `README.md`.

**Architecture:** Dual structure per approved `ADR-0001`: (1) a completely self-contained behavioral skill folder `skills/skills-engineering/` with 1-hop references and bundled `LICENSE` + `scripts/validate_skill.py`, and (2) a single-file Python CLI structured internally as `Input Shell (bounded fs/symlink load) -> Pure Core (immutable typed rules E001-E007, W001-W005, suppressions) -> Output Shell (text/json + exit codes 0/1/2)`.

**Tech Stack:** Python >= 3.10, `uv` (PEP 723 script runner), `pyyaml>=6.0`, `markdown-it-py>=3.0`, `pytest`, `hypothesis`, GitHub Actions.

**Spec & Approval:** `docs/superpowers/specs/2026-12-14-skills-engineering-design.md` (commit `65f0de7`, approved by `@Sangwon91` on `2026-12-14`; `docs/adr/0001-blueprint.md` approved).

---

## Global Constraints

- **Fixed names**: Skill folder and `name` are `skills-engineering`; future `skm` catalog logical name is `skills`. Never rename.
- **Canonical language**: All files under `skills/skills-engineering/`, `README.md`, `AGENTS.md`, `docs/`, and `tests/` are written in English.
- **Zero copied upstream code**: Zero lines copied or forked from Anthropic's `skill-creator`.
- **Self-containment**: No `../` links, no symlink escapes, no `_shared/` dependencies, and no repository-root assumptions inside `skills/skills-engineering/`.
- **Read-only skill directory**: `validate_skill.py` must never write any file inside `<skill_dir>` or its own directory.
- **Tool neutrality**: Skill prose never hardcodes host agent tool names, host paths, external skill names, or external eval product names (product examples belong solely in root `README.md`).
- **Pre-freeze order**: `tests/evals/scenarios.json` and `tests/test_eval_scenarios.py` MUST be committed before creating `skills/skills-engineering/SKILL.md` or any file in `skills/skills-engineering/references/`.
- **No discriminator fields in validator domain models**: Use distinct immutable types (`ErrorFinding`, `WarningFinding`, `SuppressedFinding`) instead of a string `severity` field.
- **Zero secret echo**: `E007` diagnostics must never include the matched secret substring in stdout, stderr, or JSON output.
- **Structural != behavioral**: Never report `validate_skill.py` passing as behavioral verification.
- **Preserve `skm` metadata**: Never add `.agents` or `.claude` to `.gitignore`, and never touch `.agents/skills/` or `.claude/skills`.

---

## Handbook Context (`arch-handbook(read)` Injection)

### Current Authority and State

- **Question type**: Implementation plan for approved adopted targets
- **role**: `purpose` | **path**: `docs/handbook/purpose-and-domain.md`
  - **Authoritative sources**: `skills/skills-engineering/` (not yet created), `tests/` (not yet created), `.github/` (not yet created), `README.md` & `LICENSE` (not yet created), `docs/handbook/*.md` (current reality)
  - **Observed state**: English 3-topic Handbook, approved `ADR-0001`, approved spec (`65f0de7`), and `AGENTS.md` are committed on `main`. None of the runtime targets exist yet.
- **role**: `architecture` | **path**: `docs/handbook/architecture.md`
  - **Authoritative sources**: `skills/skills-engineering/`, `.github/` (adopted targets)
  - **Observed state**: Dual primary structure, 10 invariants, and dual-branch HARD-GATE are active.
- **role**: `verification` | **path**: `docs/handbook/verification.md`
  - **Authoritative sources**: `tests/`, `.github/workflows/` (adopted targets)
  - **Observed state**: Two-layer review truth (Gates 1-3 static, Gate 4 behavioral eval) is specified; quantitative CI gates do not yet exist until Tasks 1-5 land.

### Current Invariants to Preserve

1. Skill name `skills-engineering` and catalog name `skills` remain fixed.
2. `skills/skills-engineering/` is self-contained with zero `../` references or symlink escapes.
3. `validate_skill.py` never writes inside the skill directory.
4. All five `references/*.md` files are directly reachable in 1 hop from `SKILL.md`.
5. Skill prose is tool- and manager-neutral with zero sibling skill names in `description` or prose.
6. Secret detection never echoes matched secrets.
7. Structural lint passes never substitute for behavioral evals.
8. `tests/evals/` scenarios are committed prior to skill prose.
9. No meta-irony (no numeric proxy pass/fail quotas in skill prose).
10. Shared safety gates enforce source-location check, target language preservation, and non-interactive stop.

### Design Rationale and Constraints

- **role / path**: `purpose` (`docs/handbook/purpose-and-domain.md`), `architecture` (`docs/handbook/architecture.md`), `verification` (`docs/handbook/verification.md`)
- **Rationale & constraints**: Single-file PEP 723 packaging keeps standalone installs zero-config while internal `Input Shell -> Pure Core -> Output Shell` layering keeps every rule unit- and property-testable. `.github/CODEOWNERS` (`* @Sangwon91`) and least-privilege CI protect `main` as an automated `skm` distribution source.

### Conflicts and Unknowns

- **Current reality vs adopted targets**: Implementation targets do not exist at plan start; each task verifies creation of its target files from scratch.
- **Axis 6 status**: Settled (no unresolved blocker). Standard branch governs Tasks 1-5; exploratory exception governs prose refinement and behavioral evaluation in Tasks 6-7 after Task 1 freezes `tests/evals/`.

---

## File Structure

| File | Responsibility | Created in |
| --- | --- | --- |
| `tests/evals/scenarios.json` | 13 pre-frozen self-evaluation scenarios (10 behavioral + 3 near-miss) | Task 1 |
| `tests/evals/README.md` | Pre-freeze protocol, JSON schema, and blind grading instructions | Task 1 |
| `tests/test_eval_scenarios.py` | Schema and coverage assertions for `tests/evals/scenarios.json` | Task 1 |
| `skills/skills-engineering/scripts/validate_skill.py` | Single-file PEP 723 static structural validator (`E001`-`E007`, `W001`-`W005`, suppressions, text/json CLI) | Tasks 2-4 |
| `tests/test_validate_skill.py` | Pure-core unit tests, `hypothesis` property tests, `tmp_path` filesystem integration tests, and subprocess CLI tests | Tasks 2-4 |
| `LICENSE`, `skills/skills-engineering/LICENSE` | Byte-identical `Apache-2.0` license notices | Task 5 |
| `.github/CODEOWNERS` | Owner review gate (`* @Sangwon91`) | Task 5 |
| `.github/workflows/ci.yml` | Least-privilege CI (`test`, `self-validate`, `public-hygiene`) | Task 5 |
| `tests/test_public_hygiene.py` | Verifies license byte parity and zero tracked secrets | Task 5 |
| `skills/skills-engineering/SKILL.md` | Thin English canonical router, operating philosophy, 4-row dispatch table, shared safety gates | Task 6 |
| `skills/skills-engineering/references/create.md` | 4-way triage, `.cursorrules` migration, new-skill drafting | Task 6 |
| `skills/skills-engineering/references/evolve.md` | Concrete failure diagnosis, narrowest repair, `audit` escalation | Task 6 |
| `skills/skills-engineering/references/audit-refactor.md` | 6-axis rubric, safety stops, 3-tier refactoring | Task 6 |
| `skills/skills-engineering/references/prose-standards.md` | Positive criteria + over-application limits, closed exceptions, loophole closing, 4 questions | Task 6 |
| `skills/skills-engineering/references/eval-guide.md` | Pre-freezing, 3 tiers, `none`/`base`/`new`, near-miss, delegation + minimal direct procedure | Task 6 |
| `README.md` | Public English guide (EN/KO blog links, install, validator vs repo checker boundary, external eval tools) | Task 6 |
| `docs/evals/2026-12-14-dogfood-report.md` | Self-audit and behavioral evaluation report for `skills-engineering` | Task 7 |
| `docs/handbook/*.md` | Synced from adopted targets to current reality via `arch-handbook(sync)` | Task 7 |

---

### Task 1: Pre-Freeze Self-Evaluation Scenarios (`tests/evals/`)

**Files:**
- Create: `tests/test_eval_scenarios.py`
- Create: `tests/evals/scenarios.json`
- Create: `tests/evals/README.md`

**Interfaces:**
- Consumes: Spec Section 5.3 scenario matrix (13 IDs: `SE-CREATE-01..04`, `SE-EVOLVE-01..02`, `SE-AUDIT-01..02`, `SE-EVAL-01`, `SE-KO-01`, `SE-NM-01..03`).
- Produces: Frozen JSON file `tests/evals/scenarios.json` with top-level keys `schema_version` (`1`), `skill_name` (`"skills-engineering"`), `scenarios` (list of 13 objects with keys `id`, `mode`, `language`, `should_trigger`, `title`, `prompt`, `fixtures`, `expected_behaviors`, `forbidden_behaviors`, `grading_notes`).

- [ ] **Step 1: Verify `tests/` does not yet exist and write the failing schema/coverage test**

Create `tests/test_eval_scenarios.py`:

```python
"""Pin schema integrity and required behavioral/near-miss coverage for pre-frozen eval scenarios."""

from __future__ import annotations

import json
from pathlib import Path

SCENARIOS_PATH = Path(__file__).resolve().parent / "evals" / "scenarios.json"
REQUIRED_KEYS = {
    "id",
    "mode",
    "language",
    "should_trigger",
    "title",
    "prompt",
    "fixtures",
    "expected_behaviors",
    "forbidden_behaviors",
    "grading_notes",
}
VALID_MODES = {"create", "evolve", "audit", "eval", "near-miss"}
VALID_LANGUAGES = {"en", "ko"}
EXPECTED_IDS = {
    "SE-CREATE-01",
    "SE-CREATE-02",
    "SE-CREATE-03",
    "SE-CREATE-04",
    "SE-EVOLVE-01",
    "SE-EVOLVE-02",
    "SE-AUDIT-01",
    "SE-AUDIT-02",
    "SE-EVAL-01",
    "SE-KO-01",
    "SE-NM-01",
    "SE-NM-02",
    "SE-NM-03",
}


def load_scenarios() -> dict:
    """Load the pre-frozen scenarios JSON document from disk."""
    return json.loads(SCENARIOS_PATH.read_text(encoding="utf-8"))


def test_scenarios_file_exists_and_matches_schema_header() -> None:
    """Verify the scenario suite exists with schema_version 1 and target skill name."""
    assert SCENARIOS_PATH.is_file(), f"Missing {SCENARIOS_PATH}"
    data = load_scenarios()
    assert data["schema_version"] == 1
    assert data["skill_name"] == "skills-engineering"
    assert isinstance(data["scenarios"], list)
    assert len(data["scenarios"]) == 13


def test_each_scenario_has_valid_fields_and_unique_ids() -> None:
    """Verify every scenario carries complete non-empty fields and valid enum values."""
    scenarios = load_scenarios()["scenarios"]
    ids = [entry["id"] for entry in scenarios]
    assert len(ids) == len(set(ids)), "Duplicate scenario IDs found"
    assert set(ids) == EXPECTED_IDS

    for entry in scenarios:
        assert set(entry.keys()) == REQUIRED_KEYS
        assert entry["mode"] in VALID_MODES
        assert entry["language"] in VALID_LANGUAGES
        assert isinstance(entry["should_trigger"], bool)
        assert isinstance(entry["title"], str) and entry["title"].strip()
        assert isinstance(entry["prompt"], str) and entry["prompt"].strip()
        assert isinstance(entry["fixtures"], dict)
        assert isinstance(entry["expected_behaviors"], list) and len(entry["expected_behaviors"]) >= 2
        assert isinstance(entry["forbidden_behaviors"], list) and len(entry["forbidden_behaviors"]) >= 1
        assert isinstance(entry["grading_notes"], str) and entry["grading_notes"].strip()
        if entry["mode"] == "near-miss":
            assert entry["should_trigger"] is False
        else:
            assert entry["should_trigger"] is True


def test_required_coverage_families_are_present() -> None:
    """Ensure create, no-skill triage, evolve, audit, eval, Korean, and >=3 near-miss probes exist."""
    scenarios = load_scenarios()["scenarios"]
    modes = {entry["mode"] for entry in scenarios}
    assert modes == VALID_MODES
    assert sum(1 for entry in scenarios if entry["mode"] == "near-miss") >= 3
    assert any(entry["language"] == "ko" and entry["should_trigger"] for entry in scenarios)
    assert any(entry["language"] == "ko" and not entry["should_trigger"] for entry in scenarios)
```

- [ ] **Step 2: Run the test to confirm it fails before `scenarios.json` exists**

Run: `uv run --with pytest pytest tests/test_eval_scenarios.py -v`
Expected: FAIL (`AssertionError: Missing .../tests/evals/scenarios.json` / `FileNotFoundError`).

- [ ] **Step 3: Write `tests/evals/scenarios.json` and `tests/evals/README.md`**

Create `tests/evals/scenarios.json` containing all 13 scenarios from Spec Section 5.3 with realistic prompts, optional fixture context (`fixtures.existing_files` describing virtual skill files where relevant, e.g., a symlinked path in `SE-EVOLVE-01`, a tangled legacy skill in `SE-EVOLVE-02`/`SE-AUDIT-01`, an unowned installed skill in `SE-AUDIT-02`, and a Korean skill in `SE-KO-01`), concrete observable `expected_behaviors`, explicit `forbidden_behaviors`, and blind `grading_notes`.

Create `tests/evals/README.md` documenting:
- The pre-freeze invariant (why `scenarios.json` is committed before `SKILL.md` and `references/*.md`, and why grading criteria are never silently edited alongside prose changes).
- The JSON schema fields.
- How to run blind `none`/`base`/`new` and near-miss evaluations (either with an external harness or via the minimal direct procedure).

- [ ] **Step 4: Run `pytest` on `tests/test_eval_scenarios.py` to verify all tests pass**

Run: `uv run --with pytest pytest tests/test_eval_scenarios.py -v`
Expected: `3 passed`.

- [ ] **Step 5: Commit the pre-frozen scenarios before touching any skill prose**

```bash
git add tests/evals/scenarios.json tests/evals/README.md tests/test_eval_scenarios.py
git commit -m "test: pre-freeze 13 self-evaluation scenarios before skill authoring"
```

---

### Task 2: Validator Core Types, Bounded Snapshot Loader & Frontmatter Rules (`E001`–`E004`, `W003`)

**Files:**
- Create: `skills/skills-engineering/scripts/validate_skill.py`
- Create: `tests/test_validate_skill.py`

**Interfaces:**
- Consumes: Agent Skills spec constraints (`name` regex `^[a-z0-9]+(-[a-z0-9]+)*$`, `<= 64` chars; `description <= 1,024` chars; `TEXT_LIMIT = 2 * 1024 * 1024`).
- Produces:
  - `ErrorRuleId(Enum)` (`E001`..`E007`), `WarningRuleId(Enum)` (`W001`..`W005`)
  - `RelativePath` (frozen dataclass validating posix relative path without `..` or leading `/`)
  - `LineNumber` (frozen dataclass validating `value >= 1`)
  - `ErrorFinding(rule_id: ErrorRuleId, path: RelativePath, line: LineNumber | None, message: str)`
  - `WarningFinding(rule_id: WarningRuleId, path: RelativePath, line: LineNumber | None, message: str)`
  - `SuppressedFinding(rule_id: WarningRuleId, path: RelativePath, line: LineNumber, reason: str)`
  - `ValidationReport(errors: tuple[ErrorFinding, ...], warnings: tuple[WarningFinding, ...], suppressed: tuple[SuppressedFinding, ...])`
  - `SymlinkIssue(path: RelativePath, target_display: str, escapes_root: bool, broken_target: bool)`
  - `SkillSnapshot(folder_name: str, text_files: dict[str, str], unreadable_files: tuple[str, ...], existing_paths: frozenset[str], existing_dirs: frozenset[str], symlink_issues: tuple[SymlinkIssue, ...])`
  - `load_skill_snapshot(skill_dir: Path) -> SkillSnapshot`
  - `validate_snapshot(snapshot: SkillSnapshot) -> ValidationReport`

- [ ] **Step 1: Write failing unit tests for domain types, snapshot loading, and `E001`-`E004` + `W003`**

Create `tests/test_validate_skill.py` importing `validate_skill` via `importlib.util.spec_from_file_location` from `skills/skills-engineering/scripts/validate_skill.py` (keeps the skill folder free of `__init__.py` or test dependencies):

```python
"""Unit, property, integration, and CLI tests for validate_skill.py."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import pytest

SCRIPT_PATH = (
    Path(__file__).resolve().parent.parent
    / "skills"
    / "skills-engineering"
    / "scripts"
    / "validate_skill.py"
)


def load_module():
    """Import validate_skill.py directly from its bundled skill path."""
    spec = importlib.util.spec_from_file_location("validate_skill", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["validate_skill"] = module
    spec.loader.exec_module(module)
    return module


def make_snapshot(module, folder_name: str, files: dict[str, str], **kwargs):
    """Build a minimal pure-core SkillSnapshot from an in-memory file map."""
    existing_paths = frozenset(files.keys())
    dirs: set[str] = set()
    for rel in files:
        parts = rel.split("/")[:-1]
        for idx in range(len(parts)):
            dirs.add("/".join(parts[: idx + 1]))
    return module.SkillSnapshot(
        folder_name=folder_name,
        text_files=dict(files),
        unreadable_files=tuple(kwargs.get("unreadable_files", ())),
        existing_paths=existing_paths | frozenset(kwargs.get("extra_paths", ())),
        existing_dirs=frozenset(dirs) | frozenset(kwargs.get("extra_dirs", ())),
        symlink_issues=tuple(kwargs.get("symlink_issues", ())),
    )


def test_valid_minimal_skill_has_zero_findings() -> None:
    """A minimal valid SKILL.md passes with zero errors and zero warnings."""
    m = load_module()
    snap = make_snapshot(
        m,
        "demo-skill",
        {
            "SKILL.md": (
                "---\n"
                "name: demo-skill\n"
                'description: "Use when testing minimal valid skills."\n'
                "---\n\n"
                "# Demo Skill\n\nFollow the project guide.\n"
            )
        },
    )
    report = m.validate_snapshot(snap)
    assert report.errors == ()
    assert report.warnings == ()
    assert report.suppressed == ()


def test_e001_when_skill_md_missing_or_unreadable() -> None:
    """Missing or unreadable SKILL.md triggers E001."""
    m = load_module()
    missing = m.validate_snapshot(make_snapshot(m, "demo-skill", {}))
    assert [f.rule_id for f in missing.errors] == [m.ErrorRuleId.E001]

    unreadable = m.validate_snapshot(
        make_snapshot(m, "demo-skill", {}, unreadable_files=("SKILL.md",))
    )
    assert [f.rule_id for f in unreadable.errors] == [m.ErrorRuleId.E001]


def test_e002_missing_unclosed_invalid_yaml_or_duplicate_keys() -> None:
    """Malformed frontmatter or duplicate YAML keys trigger E002."""
    m = load_module()
    cases = [
        "# No frontmatter\n",
        "---\nname: demo-skill\n",
        "---\nname: [unclosed\n---\n",
        "---\n- not-a-mapping\n---\n",
        "---\nname: demo-skill\nname: demo-skill\ndescription: ok\n---\n",
    ]
    for content in cases:
        report = m.validate_snapshot(make_snapshot(m, "demo-skill", {"SKILL.md": content}))
        assert any(f.rule_id == m.ErrorRuleId.E002 for f in report.errors), content


def test_e003_name_spec_and_folder_mismatch() -> None:
    """Invalid skill names, >64 chars, or folder name mismatches trigger E003."""
    m = load_module()
    cases = [
        ("demo-skill", "---\ndescription: ok\n---\n"),
        ("demo-skill", "---\nname: Demo_Skill\ndescription: ok\n---\n"),
        ("demo-skill", "---\nname: other-skill\ndescription: ok\n---\n"),
        ("a" * 65, f"---\nname: {'a' * 65}\ndescription: ok\n---\n"),
        ("demo-skill", "---\nname: 123\ndescription: ok\n---\n"),
    ]
    for folder, content in cases:
        report = m.validate_snapshot(make_snapshot(m, folder, {"SKILL.md": content}))
        assert any(f.rule_id == m.ErrorRuleId.E003 for f in report.errors), (folder, content)


def test_e004_description_missing_blank_or_over_1024_chars() -> None:
    """Missing, blank, non-string, or >1024-char descriptions trigger E004."""
    m = load_module()
    cases = [
        "---\nname: demo-skill\n---\n",
        '---\nname: demo-skill\ndescription: "   "\n---\n',
        "---\nname: demo-skill\ndescription: true\n---\n",
        f"---\nname: demo-skill\ndescription: {'x' * 1025}\n---\n",
    ]
    for content in cases:
        report = m.validate_snapshot(make_snapshot(m, "demo-skill", {"SKILL.md": content}))
        assert any(f.rule_id == m.ErrorRuleId.E004 for f in report.errors), content


def test_w003_block_scalar_or_multiline_description_warns() -> None:
    """Block scalar (| or >) or multi-line description emits W003 without error."""
    m = load_module()
    content = (
        "---\n"
        "name: demo-skill\n"
        "description: >\n"
        "  Use when validating block scalar descriptions.\n"
        "---\n\n# Demo\n"
    )
    report = m.validate_snapshot(make_snapshot(m, "demo-skill", {"SKILL.md": content}))
    assert report.errors == ()
    assert [f.rule_id for f in report.warnings] == [m.WarningRuleId.W003]
```

- [ ] **Step 2: Run tests to verify they fail before `validate_skill.py` exists**

Run: `uv run --with pytest --with pyyaml --with markdown-it-py pytest tests/test_validate_skill.py -v`
Expected: FAIL (`FileNotFoundError` for `validate_skill.py`).

- [ ] **Step 3: Implement PEP 723 header, immutable domain types, `load_skill_snapshot`, and frontmatter rules (`E001`-`E004`, `W003`) in `skills/skills-engineering/scripts/validate_skill.py`**

Implement in `skills/skills-engineering/scripts/validate_skill.py`:
- PEP 723 script header (`requires-python = ">=3.10"`, `pyyaml>=6.0`, `markdown-it-py>=3.0`).
- Validated leaf types (`ErrorRuleId`, `WarningRuleId`, `RelativePath`, `LineNumber`) and distinct immutable outcome types (`ErrorFinding`, `WarningFinding`, `SuppressedFinding`, `ValidationReport`).
- `SkillSnapshot` + `SymlinkIssue` + `load_skill_snapshot(skill_dir: Path)` using `os.walk(..., followlinks=False)`, `os.listdir` exact-case path collection, `os.path.realpath` symlink containment check, and bounded UTF-8 text reads (`TEXT_LIMIT = 2 * 1024 * 1024`, NUL-byte check in first 8,192 bytes).
- Frontmatter parser using `yaml.safe_load` + `yaml.parse(..., Loader=yaml.SafeLoader)` event traversal for exact line numbers, duplicate top-level key rejection (`E002`), `name`/`description` checks (`E003`, `E004`), and block-scalar/multi-line detection (`W003`).
- Complete module, type, and function docstrings per `code-implement`.

- [ ] **Step 4: Run tests to verify Task 2 passes**

Run: `uv run --with pytest --with pyyaml --with markdown-it-py pytest tests/test_validate_skill.py -v`
Expected: `6 passed`.

- [ ] **Step 5: Commit Task 2**

```bash
git add skills/skills-engineering/scripts/validate_skill.py tests/test_validate_skill.py
git commit -m "feat(validator): add core domain types, bounded loader, and frontmatter rules"
```

---

### Task 3: Link, Path/Symlink, Secret, 1-Hop/Orphan, Tool Portability, Length & Suppression Rules + Property Tests (`E005`–`E007`, `W001`, `W002`, `W004`, `W005`)

**Files:**
- Modify: `skills/skills-engineering/scripts/validate_skill.py`
- Modify: `tests/test_validate_skill.py`

**Interfaces:**
- Consumes: `SkillSnapshot`, `ErrorRuleId`, `WarningRuleId`, `ErrorFinding`, `WarningFinding`, `SuppressedFinding`, `ValidationReport`, `validate_snapshot`, `load_skill_snapshot` from Task 2.
- Produces: Complete `validate_snapshot(snapshot: SkillSnapshot) -> ValidationReport` implementing all 12 rules (`E001`-`E007`, `W001`-`W005`), `parse_suppressions(lines: list[str]) -> dict[int, list[tuple[WarningRuleId, str]]]`, and `scan_secrets_in_text(path: RelativePath, text: str) -> list[ErrorFinding]`.

- [ ] **Step 1: Add failing unit, filesystem integration, and `hypothesis` property tests to `tests/test_validate_skill.py`**

Append tests covering:
- `E005`: Broken relative Markdown link, broken HTML `<a href>` / `<img src>`, and **case-mismatch link** (`references/Create.md` when actual file is `references/create.md`) tested both in pure core AND on real `tmp_path` filesystem (crucial for case-insensitive macOS APFS!). Verify URI schemes (`https://`), `#fragments`, template placeholders (`<path>`), and fenced/inline code spans do NOT trigger `E005`.
- `E006`: `../outside.md`, `/abs/path.md`, real `tmp_path` symlink escaping skill root, and real `tmp_path` dangling symlink.
- `E007`: Synthetic high-entropy tokens (`ghp_...`, `sk-ant-...`, `AKIA...`, PEM private key) trigger `E007`; low-entropy placeholders (`ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx`) do NOT trigger; assert matched token substring NEVER appears in any finding message.
- `W001`: 2-hop reference (`SKILL.md -> references/a.md -> references/b.md` without direct link from `SKILL.md` to `b.md`) warns `W001`; auxiliary cross-link between two files BOTH linked from `SKILL.md` produces zero `W001`.
- `W002`: Unreferenced `references/orphan.md` warns `W002`; `evals/foo.md`, `assets/bar.md`, `LICENSE`, `scripts/helper.py` do NOT warn; directory link `references/` marks descendants reachable; inline backtick `` `references/guide.md` `` marks `guide.md` reachable without triggering `E005` for non-existent backtick examples like `` `references/example-only.md` ``.
- `W004`: Inline code tool names (`` `Read` ``, `` `Bash` ``), `"Read tool"`, `TodoWrite`, `mcp__foo`, `~/.claude/`, `.claude/skills/`, `${CLAUDE_PLUGIN_ROOT}` warn `W004`; ordinary English ("Read the document and search for errors") does NOT warn; lines inside `## Prerequisites` / `## Environment` / `## 전제` sections do NOT warn.
- `W005`: `SKILL.md` body with 301 lines or 3,001 words warns `W005` and message states it is a progressive-disclosure review cue (not a hard pass/fail threshold); 300 lines with <= 3,000 words does NOT warn.
- Suppression contract: `<!-- validate-skill: ignore W004 reason="bad example illustration" -->` (inline or previous line) moves `W004` into `report.suppressed`; empty `reason=""` fails to suppress; attempting to suppress `E005` or `E007` leaves the error active.
- `hypothesis` property tests:
  1. Arbitrary UTF-8 `SKILL.md` strings passed into `validate_snapshot` never raise unhandled exceptions and always return a `ValidationReport`.
  2. Arbitrary generated synthetic `ghp_` tokens (length 36..50, >= 8 unique alphanumeric chars) always trigger `E007` and NEVER appear in any `ErrorFinding.message`.

- [ ] **Step 2: Run tests to confirm the new tests fail**

Run: `uv run --with pytest --with hypothesis --with pyyaml --with markdown-it-py pytest tests/test_validate_skill.py -v`
Expected: FAIL on all newly added `E005`-`E007`, `W001`/`W002`/`W004`/`W005`, suppression, and property tests.

- [ ] **Step 3: Implement rules `E005`-`E007`, `W001`, `W002`, `W004`, `W005` and suppression handling in `skills/skills-engineering/scripts/validate_skill.py`**

Implement:
- CommonMark parser (`MarkdownIt("commonmark").enable("table")`) with line-tracking wrappers for inline links, images, reference definitions, and HTML `<a href>`/`<img src>` (ignoring fenced/indented code blocks and inline code spans for `E005`/`E006`).
- Strict case-sensitive resolution against `snapshot.existing_paths` and `snapshot.existing_dirs`.
- Inline backtick path extraction solely for `W001`/`W002` reachability.
- Secret scanner (`SECRET_PATTERNS` + PEM header/body check + distinct-char placeholder filter `< 8`) emitting fixed-label messages with zero matched text.
- Reachability graph distinguishing direct `SKILL.md` targets (`W001` 2-hop vs allowed sibling cross-links) and unreachable `references/**/*.md` (`W002`).
- Context-scoped `W004` detector skipping `Prerequisites`/`Environment`/`전제` headings (H2/H3 until next heading of equal or higher level) and fenced code blocks only where appropriate — wait: bad examples inside code blocks or inline code spans outside Prerequisites SHOULD still be checked for `` `Read` `` / host paths unless suppressed with `<!-- validate-skill: ignore W004 reason="..." -->`, so handle code spans/lines cleanly and predictably.
- `W005` body line (> 300) and word (> 3,000) review signal.
- Line-level suppression comment parser (`<!-- validate-skill: ignore <W001..W005> reason="<non-empty>" -->`) applied strictly to warnings (`W*`), recording valid suppressions in `ValidationReport.suppressed`.

- [ ] **Step 4: Run full unit + property + integration test suite and verify pass**

Run: `uv run --with pytest --with hypothesis --with pyyaml --with markdown-it-py pytest tests/test_validate_skill.py -v`
Expected: All tests PASS.

- [ ] **Step 5: Commit Task 3**

```bash
git add skills/skills-engineering/scripts/validate_skill.py tests/test_validate_skill.py
git commit -m "feat(validator): add link, symlink, secret, graph, portability, length, and suppression rules"
```

---

### Task 4: Validator CLI Output Shell (`--format text|json`, `--fail-on-warn`, Exit Codes `0`/`1`/`2`, Read-Only Invariant)

**Files:**
- Modify: `skills/skills-engineering/scripts/validate_skill.py`
- Modify: `tests/test_validate_skill.py`

**Interfaces:**
- Consumes: `load_skill_snapshot`, `validate_snapshot`, `ValidationReport` from Tasks 2-3.
- Produces:
  - `render_text(report: ValidationReport, skill_dir: str) -> str`
  - `render_json(report: ValidationReport, skill_dir: str) -> str`
  - `compute_exit_code(report: ValidationReport, fail_on_warn: bool) -> int`
  - `main(argv: list[str] | None = None) -> int` and executable `if __name__ == "__main__": sys.exit(main())`
  - CLI surface: `validate_skill.py [--format text|json] [--fail-on-warn] <skill_dir>`

- [ ] **Step 1: Add failing CLI subprocess, JSON schema, stderr separation, and read-only invariant tests**

Append tests to `tests/test_validate_skill.py`:
- Valid skill dir -> exit `0`, text summary `errors=0 warnings=0 suppressed=0` on stdout, empty stderr.
- Skill dir with warning (`W003`) -> exit `0` by default; exit `1` with `--fail-on-warn`.
- Skill dir with error (`E003`) -> exit `1`; `--format json` parses as JSON with `schema_version == 1`, `errors[0]["rule_id"] == "E003"`, `warnings == []`, `suppressed == []`, empty stderr.
- Skill dir with synthetic secret -> exit `1`; secret substring absent from both `--format text` and `--format json` stdout and stderr.
- Missing directory or file path instead of directory -> exit `2`, error message on stderr, empty stdout.
- Read-only invariant: capture `(relative_paths, mtimes)` of both `<skill_dir>` and `SCRIPT_PATH.parent` before and after running the CLI via `uv run`; assert zero created/modified files.

- [ ] **Step 2: Run CLI tests to confirm they fail**

Run: `uv run --with pytest --with hypothesis --with pyyaml --with markdown-it-py pytest tests/test_validate_skill.py -k "cli or readonly" -v`
Expected: FAIL (`AttributeError` / non-matching exit code).

- [ ] **Step 3: Implement output shell (`render_text`, `render_json`, `compute_exit_code`, `main`) and missing-dependency exit `2` guard in `skills/skills-engineering/scripts/validate_skill.py`**

Implement:
- Graceful `ImportError` handler for `yaml` / `markdown_it` printing `uv run` instructions to `stderr` and returning exit code `2`.
- `argparse` CLI accepting required positional `skill_dir`, `--format {text,json}` (default `text`), `--fail-on-warn` (`action="store_true"`).
- `render_text` and `render_json` serializing `ValidationReport` cleanly (`stdout` only for results; `stderr` only for argument/path/tool errors).
- `chmod +x skills/skills-engineering/scripts/validate_skill.py`.

- [ ] **Step 4: Run full test suite + direct `uv run` smoke check**

Run: `uv run --with pytest --with hypothesis --with pyyaml --with markdown-it-py pytest tests/ -v`
Expected: All tests PASS.

- [ ] **Step 5: Commit Task 4**

```bash
git add skills/skills-engineering/scripts/validate_skill.py tests/test_validate_skill.py
git commit -m "feat(validator): add text/json CLI output shell, exit codes, and read-only tests"
```

---

### Task 5: Licenses, Governance (`CODEOWNERS`), and GitHub Actions CI

**Files:**
- Create: `LICENSE`
- Create: `skills/skills-engineering/LICENSE`
- Create: `.github/CODEOWNERS`
- Create: `.github/workflows/ci.yml`
- Create: `tests/test_public_hygiene.py`

**Interfaces:**
- Consumes: `skills/skills-engineering/scripts/validate_skill.py` (`SECRET_PATTERNS`, `secret_hits`), `tests/` pytest suite.
- Produces: Byte-identical `Apache-2.0` licenses, `* @Sangwon91` ownership gate, CI workflow with `permissions: contents: read` running `test`, `self-validate` (once `SKILL.md` exists), and `public-hygiene`.

- [ ] **Step 1: Write failing public hygiene test `tests/test_public_hygiene.py`**

```python
"""Pin repository license parity and secret hygiene across tracked files."""

from __future__ import annotations

from pathlib import Path
import subprocess

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_root_and_bundled_licenses_exist_and_match() -> None:
    """Root LICENSE and bundled skill LICENSE must exist and be byte-identical Apache-2.0."""
    root_lic = REPO_ROOT / "LICENSE"
    skill_lic = REPO_ROOT / "skills" / "skills-engineering" / "LICENSE"
    assert root_lic.is_file()
    assert skill_lic.is_file()
    root_bytes = root_lic.read_bytes()
    assert b"Apache License" in root_bytes and b"Version 2.0" in root_bytes
    assert root_bytes == skill_lic.read_bytes()


def test_codeowners_protects_all_paths() -> None:
    """CODEOWNERS must exist and assign @Sangwon91 for all paths."""
    codeowners = REPO_ROOT / ".github" / "CODEOWNERS"
    assert codeowners.is_file()
    lines = [
        line.strip()
        for line in codeowners.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert "* @Sangwon91" in lines


def test_tracked_files_contain_no_secrets() -> None:
    """No git-tracked repository file may match real secret patterns."""
    from tests.test_validate_skill import load_module

    m = load_module()
    tracked = subprocess.run(
        ["git", "-C", str(REPO_ROOT), "ls-files", "-z"],
        capture_output=True,
        check=True,
    ).stdout.split(b"\0")
    for raw_path in tracked:
        if not raw_path:
            continue
        rel = raw_path.decode("utf-8")
        path = REPO_ROOT / rel
        if not path.is_file() or path.stat().st_size > 2 * 1024 * 1024:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        findings = m.scan_secrets_in_text(m.RelativePath(rel), text)
        assert findings == [], f"Secret pattern hit in {rel}: {findings}"
```

*(Synthetic secret tokens in `tests/test_validate_skill.py` are built dynamically via string concatenation so every tracked file—including test files—passes secret scanning with zero exemptions.)*

- [ ] **Step 2: Run hygiene test to verify it fails before files exist**

Run: `uv run --with pytest --with hypothesis --with pyyaml --with markdown-it-py pytest tests/test_public_hygiene.py -v`
Expected: FAIL (`AssertionError: assert PosixPath('.../LICENSE').is_file()`).

- [ ] **Step 3: Create `LICENSE`, `skills/skills-engineering/LICENSE`, `.github/CODEOWNERS`, and `.github/workflows/ci.yml`**

- Write official Apache License 2.0 text identically to `LICENSE` and `skills/skills-engineering/LICENSE`.
- Write `.github/CODEOWNERS`:
  ```text
  # Require owner approval for all changes to this public repository.
  * @Sangwon91
  ```
- Write `.github/workflows/ci.yml` with `permissions: contents: read`, pinned `actions/checkout` and `astral-sh/setup-uv`, and two merge-blocking jobs:
  - `test`: runs `uv run --with pytest --with hypothesis --with pyyaml --with markdown-it-py pytest tests/` (covers unit, property, integration, eval-scenario schema, license parity, `CODEOWNERS`, and tracked-file secret hygiene).
  - `self-validate`: runs `uv run skills/skills-engineering/scripts/validate_skill.py --fail-on-warn skills/skills-engineering` (active unconditionally; Task 6 lands `SKILL.md` before any remote push).

- [ ] **Step 4: Run full pytest suite to verify Task 5 passes**

Run: `uv run --with pytest --with hypothesis --with pyyaml --with markdown-it-py pytest tests/ -v`
Expected: All tests PASS.

- [ ] **Step 5: Commit Task 5**

```bash
git add LICENSE skills/skills-engineering/LICENSE .github/CODEOWNERS .github/workflows/ci.yml tests/test_public_hygiene.py
git commit -m "chore: add Apache-2.0 licenses, CODEOWNERS, CI workflow, and hygiene tests"
```

---

### Task 6: Author `skills-engineering` Bundle (English Canonical) and Public `README.md`

**Files:**
- Create: `skills/skills-engineering/SKILL.md`
- Create: `skills/skills-engineering/references/create.md`
- Create: `skills/skills-engineering/references/evolve.md`
- Create: `skills/skills-engineering/references/audit-refactor.md`
- Create: `skills/skills-engineering/references/prose-standards.md`
- Create: `skills/skills-engineering/references/eval-guide.md`
- Create: `README.md`

**Interfaces:**
- Consumes: Pre-frozen `tests/evals/scenarios.json` (Task 1), `validate_skill.py` (Tasks 2-4), `writing-prose` standards, Spec Section 5.1.
- Produces: Complete self-contained English skill bundle passing `validate_skill.py --fail-on-warn` (exit `0`) and `verify-skill-repo.py` (exit `0`), plus public English `README.md`.

- [ ] **Step 1: Verify `tests/evals/scenarios.json` is already committed in git history**

Run: `git log -n 5 --stat -- tests/evals/scenarios.json`
Expected: Shows Task 1 commit containing `tests/evals/scenarios.json`.

- [ ] **Step 2: Author `skills/skills-engineering/SKILL.md` and the five 1-hop references**

Write crisp, non-bloated English prose following `writing-prose` and Spec Section 5.1:
- `SKILL.md`: single-line `description` covering create/triage/evolve/audit/eval head-on; Operating Philosophy (3 roles + environment separation, higher-level diagnosis + narrowest repair, positive criteria + over-application limits, tool neutrality + project delegation, closed exceptions for core invariants); 4-row Mode Dispatch Table linking all 5 `references/*.md` directly in 1 hop; Shared Safety Gates (source-of-truth location gate, target language preservation, non-interactive safety stop, pre-freeze before behavioral edits, structural check != behavioral verification, `uv run scripts/validate_skill.py <target_skill_dir>`).
- `references/create.md`: 4-way triage (one-off / project guide / extend existing routing skill / new shared skill), `.cursorrules` standing-rule migration check, role + environment drafting without forcing all 3 roles artificially, `none` vs `new` pre-freezing.
- `references/evolve.md`: concrete observed failure requirement, shared safety gates, triage check, higher-level diagnosis + narrowest repair, owner-approved escalation to `audit-refactor.md`, `base` vs `new` pre-freezing.
- `references/audit-refactor.md`: safety preconditions (report-only for unowned/non-interactive, keep published names by default, scan incoming references before rename/split/merge, keep surviving name & probe both triggers on merges, separate approval for editing existing `evals/`), 6-axis diagnostic rubric (zero-finding axes allowed, `file:line` required for findings, no numeric scores, 4-question hits marked removal candidate requiring `none` baseline, git/ADR check for incident rules), 3-tier change classification (same-file / load-path -> frozen regression / policy-scope -> owner approval).
- `references/prose-standards.md`: positive criteria + over-application limits, closed exception lists scoped strictly to core integrity invariants, loophole-closing phrasing + script/gate pairing, 4 questions scoped strictly to capability-uplift rules, anti-meta-irony checks. Any bad-example quote containing host tool names carries an explicit `<!-- validate-skill: ignore W004 reason="bad example illustration" -->` suppression comment.
- `references/eval-guide.md`: pre-freezing across all modes, 3 verification tiers, scenario sizing by behavior touched + near-miss probes on trigger edits, external harness delegation + explicit minimal direct verification procedure when no harness exists + `NOT RUN` with concrete reason when execution is impossible, mandatory report fields (tiers executed, tiers skipped + reasons, grader, blind status, structural != behavioral).

- [ ] **Step 3: Author root `README.md` (English canonical)**

Include:
- Repository overview and links to both the English and Korean blog posts (`https://dartwork.io/en/blog/agent-skills-mental-model` and `https://dartwork.io/ko/blog/agent-skills-mental-model`).
- Installation instructions (standalone skill copy/symlink, skill manager usage).
- Skill structure overview (4 entry modes + 5 1-hop references).
- `validate_skill.py` usage, exit codes, rule summary, and explicit role boundary vs repository contract checkers.
- External evaluation tool examples (kept here in `README.md`, never in skill prose).
- License (`Apache-2.0`).

- [ ] **Step 4: Run all static gates (`validate_skill.py --fail-on-warn`, `pytest`, and local `verify-skill-repo.py`)**

Run:
```bash
uv run skills/skills-engineering/scripts/validate_skill.py --fail-on-warn skills/skills-engineering
uv run --with pytest --with hypothesis --with pyyaml --with markdown-it-py pytest tests/ -v
python3 "${SKM_DATA_HOME:-${XDG_DATA_HOME:-$HOME/.local/share}}/skm/repos/_basics/scripts/verify-skill-repo.py" .
```
Expected:
- `validate_skill.py`: exit `0`, `errors=0 warnings=0` (any intentional bad-example suppression reported transparently in `suppressed=N`).
- `pytest`: all tests PASS.
- `verify-skill-repo.py`: exit `0`, 0 failures.

- [ ] **Step 5: Commit Task 6**

```bash
git add skills/skills-engineering/SKILL.md skills/skills-engineering/references/ README.md
git commit -m "feat(skill): author English canonical skills-engineering bundle and README"
```

---

### Task 7: Dogfooding Self-Audit, Behavioral Eval Report, Arch Review & Handbook Sync

**Files:**
- Create: `docs/evals/2026-12-14-dogfood-report.md`
- Modify (if dogfooding audit surfaces defects): `skills/skills-engineering/**`
- Modify: `docs/handbook/index.md`, `docs/handbook/purpose-and-domain.md`, `docs/handbook/architecture.md`, `docs/handbook/verification.md`

**Interfaces:**
- Consumes: Completed `skills/skills-engineering/` (Task 6), pre-frozen `tests/evals/scenarios.json` (Task 1), `arch-review(guard)`, `arch-review(review)`, `arch-handbook(sync)`.
- Produces: Recorded dogfooding audit & behavioral verification report, clean review gate results, and Handbook synced to current reality.

- [ ] **Step 1: Run a 6-axis self-audit of `skills/skills-engineering/` using its own `references/audit-refactor.md` rubric**

Record findings (with `file:line` citations, allowing zero-finding axes) across all six axes and check for any meta-irony, role leakage, or loophole phrasing. Apply any justified narrow repairs (without altering `tests/evals/scenarios.json`) and re-run `validate_skill.py --fail-on-warn`.

- [ ] **Step 2: Run behavioral verification against all 13 pre-frozen scenarios (`tests/evals/scenarios.json`)**

Follow `skills/skills-engineering/references/eval-guide.md`:
- Execute isolated `none` vs `new` comparisons across the 10 behavioral scenarios and trigger checks across the 3 near-miss probes (using clean subagent contexts so the grader can evaluate blind outputs without seeing condition labels).
- Record every mandatory report field in `docs/evals/2026-12-14-dogfood-report.md`: tiers executed, tiers skipped + reasons (if any), grader identity, blind status, per-scenario pass/fail evidence, and explicit separation of static lint results from behavioral outcomes.

- [ ] **Step 3: Run `arch-review(guard)` and `arch-review(review)` against the full diff and Handbook**

Verify every invariant in `docs/handbook/architecture.md` and every gate in `docs/handbook/verification.md`:
```bash
uv run --with pytest --with hypothesis --with pyyaml --with markdown-it-py pytest tests/ -v
uv run skills/skills-engineering/scripts/validate_skill.py --fail-on-warn skills/skills-engineering
python3 "${SKM_DATA_HOME:-${XDG_DATA_HOME:-$HOME/.local/share}}/skm/repos/_basics/scripts/verify-skill-repo.py" .
```
Expected: All three exit `0`.

- [ ] **Step 4: Run `arch-handbook(sync)` to update Handbook topics from adopted targets to current reality**

Update `docs/handbook/index.md`, `purpose-and-domain.md`, `architecture.md`, and `verification.md` so implemented files, active CI gates, and current reality match the actual repository state. Confirm `docs/handoff-brief.md` removal timing before public push (Stage 5).

- [ ] **Step 5: Commit Task 7**

```bash
git add docs/evals/2026-12-14-dogfood-report.md docs/handbook/
git commit -m "docs: record dogfooding eval report and sync handbook to current state"
```
