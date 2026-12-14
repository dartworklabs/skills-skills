# Design Spec: `skills-engineering` Skill, `validate_skill.py` Validator, and Pre-Frozen Self-Eval Scenarios

| Field | Value |
| --- | --- |
| **Path** | `docs/superpowers/specs/2026-12-14-skills-engineering-design.md` |
| **Date** | 2026-12-14 |
| **Status** | Approved |
| **Approval Record** | Approved by `@Sangwon91` on 2026-12-14 (English `docs/` + `AGENTS.md`, `.github/CODEOWNERS` included for `@Sangwon91`, `ADR-0001` approved, `W005` 300 lines / 3,000 words, `--format json` and `--fail-on-warn` accepted) |
| **Authoritative Inputs** | `docs/handbook/index.md`, `docs/adr/0001-blueprint.md` (Approved), `docs/handoff-brief.md`, `agent-skills-mental-model` (EN) |

---

## 1. Purpose and Success Criteria

### Purpose

Specify the three core deliverables of the public repository `dartworklabs/skills-skills` (`Apache-2.0`) before implementation:

1. **`skills-engineering` single routing skill (`skills/skills-engineering/`)**: An English canonical skill treating agent skills as *natural-language programs* across creation (`create`), failure-driven revision (`evolve`), legacy auditing/refactoring (`audit`), and evaluation (`eval`).
2. **Agent-neutral static structural validator (`skills/skills-engineering/scripts/validate_skill.py`)**: A standalone PEP 723 Python CLI verifying Agent Skills spec compliance, strict relative links, 1-hop reference reachability, self-containment, host/tool neutrality, and secret hygiene.
3. **Pre-frozen self-evaluation scenarios (`tests/evals/`)**: Reproduction prompts, near-miss probes, and blind grading criteria committed prior to authoring `skills/skills-engineering/SKILL.md` and `references/*.md`.

### Success Criteria

- `skills-engineering` covers creation, triage, revision, auditing/refactoring, and evaluation head-on without weakening creation (`create`) triggers.
- All five reference files under `references/*.md` are directly reachable in 1 hop from `SKILL.md`, with zero out-of-folder references and zero host-agent or skill-manager lock-in.
- `validate_skill.py` passes all unit, property, and filesystem integration tests and reports exit code `0` with zero errors and zero unsuppressed warnings when run with `--fail-on-warn` against `skills/skills-engineering/`.
- `tests/evals/scenarios.json` is committed ahead of skill prose and covers all 13 required behavioral and near-miss scenarios.
- The repository passes `verify-skill-repo.py` locally and public hygiene checks in GitHub Actions CI.

---

## 2. Scope and Non-Scope

### In Scope

- `skills/skills-engineering/SKILL.md`, `LICENSE`, and five 1-hop English `references/*.md` files.
- `skills/skills-engineering/scripts/validate_skill.py` plus unit, property, and filesystem integration tests under `tests/`.
- Pre-frozen `tests/evals/scenarios.json`, `tests/evals/README.md`, and schema validation test `tests/test_eval_scenarios.py`.
- Root `README.md` (English canonical guide with EN/KO blog links, installation, validator vs repo-checker role boundary, and external eval tool examples) and root `LICENSE` (`Apache-2.0`).
- `.github/CODEOWNERS` (`* @Sangwon91`) and `.github/workflows/ci.yml`.

### Out of Scope

- Copying or forking any code or prose from Anthropic's `skill-creator` (zero-line policy).
- Embedding an LLM-calling automated eval runner or automatic description optimizer inside `skills/skills-engineering/scripts/`.
- Registering `skills` in `skills-skm/catalog.toml` and `bundle-skills.toml` (Stage 5 separate repository PR; this repo only guarantees contract compatibility).
- HTML/PDF Handbook publishing toolchain.

---

## 3. Current Authority and Invariants (`arch-handbook(read)` Injection)

### Current Authority and State

- **Question type**: Current contract / change intent
- **role**: `purpose`
- **path**: `docs/handbook/purpose-and-domain.md`
- **Authoritative sources**: `skills/skills-engineering/` (not yet implemented), `tests/` (not yet implemented), `.github/` (not yet implemented), `README.md` & `LICENSE` (not yet implemented), `docs/handbook/*.md` (current reality)
- **Observed state**: Lean 3-topic English Handbook, approved `ADR-0001`, and `AGENTS.md` exist. Implementation files remain adopted targets.
- **role**: `architecture`
- **path**: `docs/handbook/architecture.md`
- **Authoritative sources**: `skills/skills-engineering/`, `.github/` (adopted targets)
- **Observed state**: Dual primary structure (self-contained skill bundle + single-file 3-layer CLI validator), ten invariants, and dual-branch HARD-GATE contract are established.
- **role**: `verification`
- **path**: `docs/handbook/verification.md`
- **Authoritative sources**: `tests/`, `.github/workflows/` (adopted targets)
- **Observed state**: Two-layer review truth (three static contract gates + pre-frozen behavioral eval Gate 4) is defined; quantitative CI gates are not yet implemented (`design stage`).

### Current Invariants to Preserve

1. Skill identifier `skills-engineering` and future `skm` catalog logical name `skills` remain fixed.
2. `skills/skills-engineering/` is fully self-contained with zero `../` links or symlink escapes.
3. `validate_skill.py` and bundled procedures never write any file inside the skill directory.
4. Every `references/*.md` file is directly reachable in 1 hop from `SKILL.md`.
5. Skill prose remains host-agent and skill-manager neutral and never names external sibling skills or products.
6. Secret detection never echoes matched secret values in stdout, stderr, or JSON output.
7. Structural validator passes are never reported as behavioral verification passes.
8. Behavioral evaluation scenarios (`tests/evals/`) are frozen and committed before editing skill prose.
9. Skill prose contains no proxy pass/fail quotas ("~120 lines", "2-3 scenarios", "rubric score") — zero meta-irony.
10. Shared safety gates enforce the source-of-truth location check, target-skill language preservation, and non-interactive stop.

### Design Rationale and Constraints

- **role / path**: `purpose` / `docs/handbook/purpose-and-domain.md`, `architecture` / `docs/handbook/architecture.md`, `verification` / `docs/handbook/verification.md`
- **Rationale, accepted costs, and constraints**:
  - Bundling `LICENSE` and a single-file PEP 723 `validate_skill.py` inside `skills/skills-engineering/` guarantees standalone install portability at the cost of maintaining internal 3-layer discipline inside one script.
  - Separating static and behavioral layers avoids false confidence from lint passes while preserving tool neutrality by delegating automated LLM eval harnesses externally.
  - Public repository visibility paired with future automated internal `skm` deployment from `main` requires `.github/CODEOWNERS` (`* @Sangwon91`), least-privilege CI, and public-visibility hygiene.

### Conflicts and Unknowns

- **Current reality vs adopted targets**: Implementation targets (`skills/`, `tests/`, `.github/`, `README.md`, `LICENSE`) do not yet exist and will be created across Stages 2-3.
- **No unresolved Axis 6 blocker**: `ADR-0001` and this spec are approved; Axis 6 dual-branch HARD-GATE is settled (standard branch for Stage 2 code/tests/CI; exploratory exception permitted for Stage 3-4 prose tuning once scenarios are pre-frozen).

---

## 4. Approaches Considered and Recommendations

### 4.1 Validator Parsing and Packaging

| Approach | Pros | Cons |
| --- | --- | --- |
| **A (Selected): PEP 723 single script + `PyYAML` and `markdown-it-py`** | Runs directly via `uv run` with no install step; exact YAML duplicate-key/block-scalar and CommonMark code-fence-aware link parsing; portable in standalone skill installs | Requires maintaining 3-layer separation inside one Python file |
| B: Stdlib-only regex parser | Zero third-party dependencies | High false-positive/false-negative rate on YAML edge cases, Markdown tables, code spans, and reference links |
| C: Multi-module root Python package (`src/validator/`) | Clean file-per-module layout | Breaks standalone per-skill installation and `skm` symlinks, violating self-containment |

### 4.2 `W004` Host Tool and Path Portability Detection

| Approach | Pros | Cons |
| --- | --- | --- |
| **A (Selected): Context-scoped patterns + prerequisites-section exclusion + `rule_id`/`reason` suppression** | Eliminates false positives on ordinary English ("Read the file") while allowing documented bad-example quotes | Requires Markdown heading/code-span state tracking |
| B: Plain word-boundary regex (`\bRead\b`, `\bBash\b`) | Trivial implementation | Floods normal prose with false warnings |
| C: Host paths only (no tool names) | Near-zero false positives | Misses explicit host coupling such as `` `TodoWrite` `` or `"Read tool"` |

### 4.3 Pre-Frozen Self-Evaluation Format

| Approach | Pros | Cons |
| --- | --- | --- |
| **A (Selected): `tests/evals/scenarios.json` + `tests/evals/README.md`** | Schema and scenario-family coverage verified automatically via `pytest` with stdlib `json`; directly consumable by harnesses and blind human graders | Minor JSON string escaping overhead |
| B: Free-form Markdown scenario docs only | Easier hand editing | Hard to validate completeness mechanically or feed into automated harnesses |

---

## 5. Detailed Design

### 5.1 `skills-engineering` Skill (`skills/skills-engineering/`)

#### Directory Layout (English Canonical)

```text
skills/skills-engineering/
├── SKILL.md
├── LICENSE
├── references/
│   ├── create.md
│   ├── evolve.md
│   ├── audit-refactor.md
│   ├── prose-standards.md
│   └── eval-guide.md
└── scripts/
    └── validate_skill.py
```

#### Frontmatter Contract (`SKILL.md`)

- Allowed keys only: `name`, `description`, `license`.
- `name: skills-engineering` (exact folder match, 18 chars <= 64).
- `license: Apache-2.0`
- `description`: Single-line YAML string, <= 1,024 chars, no block scalar (`|`, `>`), no external skill/plugin names, no exclusion clauses.
- Target `description`:
  > `Use when creating a new agent skill, deciding whether an instruction belongs in a skill, a project guide (AGENTS.md), or a one-off fix, revising an existing skill from observed failures, auditing or refactoring legacy skills and skill libraries, or designing and running behavioral and structural evaluations for agent skills.`

#### `SKILL.md` Body Contract (Thin Router + Principles + Shared Safety Gates)

1. **Operating Philosophy (Principles)**:
   - Treat skills as natural-language programs executed probabilistically within a finite context window.
   - Separate instructions into three roles (**Principles**, **Situational guidelines**, **Required procedures and checks**) and keep **Environment and tool details** separate (task-local prerequisites block or delegated to project guides).
   - Diagnose from higher-level principles first; repair at the narrowest scope that solves the defect.
   - Prefer positive criteria with named over-application limits over numeric proxies or sweeping bans; close loopholes with explicit actions/evidence.
   - Stay tool-neutral and self-contained; delegate repository layout, distribution, worktree, and catalog conventions to the project's guide (`AGENTS.md`, `CLAUDE.md`, etc.) or skill manager.
   - State conflict priorities and closed permitted exceptions for core integrity invariants (explicit requester instructions, written organizational policy, venue/spec mandates, unchangeable source facts).
2. **Mode Dispatch Table (4 Entry Rows -> All 5 References Reachable in 1 Hop)**:

| Mode | Entry Condition | Primary Reference | Conditional Additional References |
| --- | --- | --- | --- |
| `create` | Creating a new skill, triaging whether guidance should be a skill, extending an existing routing skill, or migrating standing rules (e.g., `.cursorrules`) | `references/create.md` | `references/prose-standards.md` (drafting/editing prose), `references/eval-guide.md` (pre-freezing `none` vs `new` checks) |
| `evolve` | Fixing a **concrete, observed failure** in an existing skill | `references/evolve.md` | `references/prose-standards.md` (rephrasing/adding rules), `references/eval-guide.md` (pre-freezing `base` vs `new` checks) |
| `audit` | Reviewing, diagnosing, or refactoring an existing skill or skill library without a single narrow failure — or when `evolve` escalates with owner approval | `references/audit-refactor.md` | `references/prose-standards.md` (diagnosing/rewriting prose defects), `references/eval-guide.md` (regression verification for load-path or policy changes) |
| `eval` | Designing eval scenarios, choosing verification tiers, running blind `none`/`base`/`new` checks, or probing near-miss false triggers | `references/eval-guide.md` | `references/prose-standards.md` (when eval failures lead to prose edits) |

3. **Shared Safety Gates (Apply Across All Modes)**:
   - **Source-of-Truth Location Gate**: Before editing or refactoring any skill, check whether the target path is a symlink, a skill-manager clone, or a deployed copy. If so, stop and work in the canonical source repository or a development worktree instead.
   - **Target Language Preservation**: Preserve the target skill's existing language (e.g., Korean) when revising or auditing non-English skills; never translate unasked.
   - **Non-Interactive Safety Stop**: In unattended or non-interactive runs without an approving owner, stop at the diagnostic report and apply no refactoring or policy/scope changes.
   - **Pre-Freeze Before Behavioral Edits**: Freeze reproduction scenarios and grading criteria before editing prose that changes behavior.
   - **Structural Check != Behavioral Verification**: Never report a passing `scripts/validate_skill.py` run as proof of behavioral correctness.
   - **Bundled Validator Command**: Invoke `uv run scripts/validate_skill.py <target_skill_dir>` relative to this skill directory.

#### Five Reference Guides (`references/*.md`)

1. **`references/create.md`**:
   - Four-way triage: (1) one-off fix -> resolve in current task, no skill; (2) project-specific policy -> record in `AGENTS.md` / project guide; (3) extend an existing routing skill -> add a 1-hop `references/` file; (4) new shared skill -> author a new self-contained folder.
   - Standing-rule migration check (`.cursorrules` etc.): keep project-specific facts in project guides and move only reusable, selectively-triggered standards into skills.
   - Drafting sequence: role + environment separation (do not force all three roles when a tool guide is mostly environment details), single-line trigger-focused `description`, 1-hop `references/` only when progressive disclosure helps, run `validate_skill.py`, pre-freeze `none` vs `new` checks via `eval-guide.md`.
2. **`references/evolve.md`**:
   - Entry requires a concrete observed failure (input, expected behavior, observed defect).
   - Run shared safety gates (source location, target language) and re-verify three-way triage.
   - Diagnose from higher-level principles first; repair at the narrowest scope (principle clarification vs single reference file vs deterministic script vs environment delegation; merge redundant narrow rules upward).
   - Escalation rule: if roles are too tangled for a narrow repair, request explicit owner approval to escalate to `references/audit-refactor.md`.
   - Pre-freeze `base` vs `new` scenarios before editing, then validate structurally and behaviorally.
3. **`references/audit-refactor.md`**:
   - Safety preconditions: report-only on unowned/installed-only skills; report-only in non-interactive runs; keep existing published skill names by default; scan incoming references (same repo, catalog, project guides) before any rename/split/merge; keep surviving name on merges and probe triggers from both predecessors; never alter existing `evals/` or grading criteria in the same change as prose edits without separate approval.
   - Six-axis diagnostic rubric (zero-findings allowed per axis; every finding requires `file:line` evidence; no numeric rubric scores):
     1. *Structure & Spec Contract* (`validate_skill.py` output, self-containment, 1-hop).
     2. *Role Mixing & Local Leakage* (tangled roles, project-specific paths/templates leaked into shared skills).
     3. *Entry-Point Bloat & Library Hygiene* (`SKILL.md` bloat, nested references, sibling description overlap and listing budget pressure).
     4. *Prose Defects* (Goodhart numeric quotas, sweeping bans, vague loopholes, over-specified "how", mechanically checkable rules left in prose).
     5. *Dead Weight / Capability Overlap* (flag 4-question hits strictly as *"removal candidate — requires no-skill (`none`) baseline run"*, never delete by reading alone; check git history/ADRs before removing incident-driven rules).
     6. *Trigger Boundary* (`description` clarity, misplaced procedures/sibling names, incoming reference inventory).
   - Scope approval followed by 3-tier change classification:
     - *Tier 1 — Same-file reorganization*: role/section cleanup without changing meaning or load path -> `validate_skill.py` + diff review.
     - *Tier 2 — Load-path change*: moving text into `references/`, splitting, merging, deduplicating -> changes read probability; mandatory regression check against frozen scenarios.
     - *Tier 3 — Policy or scope change*: standing-rule -> skill migration, `description`/name changes, gate removal -> explicit owner approval + full behavioral and near-miss verification.
4. **`references/prose-standards.md`**:
   - Positive criteria with named over-application boundaries instead of numeric proxies or broad prohibitions.
   - Closed permitted exception lists scoped strictly to core integrity invariants; use over-application boundaries for flexible style choices.
   - Loophole-closing phrasing paired with deterministic scripts/external gates for critical checks.
   - The 4 questions scoped strictly to capability-uplift rules (retain explicit organizational policies and approval gates regardless of base-model habits).
   - Anti-meta-irony checks replacing proxy counts with behavioral criteria ("one scenario per behavior touched; add near-miss probes when `description` or trigger boundaries change"; "zero-finding axes allowed; cite `file:line` for every finding").
5. **`references/eval-guide.md`**:
   - Scenario pre-freezing across `create` (`none` vs `new`), `evolve`, and `audit` (`none`/`base`/`new`).
   - Three verification tiers (Tier 1 static every commit; Tier 2 narrow `base` vs `new` spot check; Tier 3 blind `none`/`base`/`new` + near-miss + held-out adoption eval).
   - Scenario sizing by behavior touched (not fixed counts) + near-miss probes whenever `description` changes.
   - Delegation without loopholes: run the repository harness or external eval tool when available (no product names hardcoded in skill prose); when absent, execute the explicit **minimal direct procedure** (isolated clean trials for `none`/`base`/`new`, blind grading against frozen criteria, near-miss check); if execution is impossible, report `NOT RUN` with exact reason.
   - Mandatory report fields: tiers executed, tiers skipped + reasons, grader identity, blind status, and explicit separation of structural checks from behavioral verification.

---

### 5.2 Static Structural Validator (`skills/skills-engineering/scripts/validate_skill.py`)

#### CLI Surface Contract

```text
uv run skills/skills-engineering/scripts/validate_skill.py [--format text|json] [--fail-on-warn] <skill_dir>
```

- **PEP 723 header**: `requires-python = ">=3.10"`, `dependencies = ["pyyaml>=6.0", "markdown-it-py>=3.0"]`.
- **Missing dependency behavior**: Print actionable `uv run` / `pip install` guidance to `stderr` and exit `2`.
- **Arguments and read-only invariant**: `<skill_dir>` is required (no implicit default). Invalid/non-directory path exits `2` via `stderr`. Neither `<skill_dir>` nor the script's directory is ever written to.
- **Dual output contract**:
  - `--format text` (default): `ERROR [E003] SKILL.md:2: ...`, `WARN [W001] ...`, summary `errors=X warnings=Y suppressed=Z` on `stdout`; tool errors on `stderr`.
  - `--format json`: Stable JSON object (`schema_version: 1`, `skill_dir`, `errors`, `warnings`, `suppressed`) on `stdout`.
- **Exit codes**:
  - `0`: `errors == 0` (and `warnings == 0` when `--fail-on-warn` is passed).
  - `1`: `errors > 0` (or `warnings > 0` with `--fail-on-warn`).
  - `2`: Invalid arguments, missing/unreadable `<skill_dir>`, missing dependencies, or unrecoverable I/O error.

#### Internal 3-Layer Architecture

1. **Immutable Domain Types (no severity discriminator fields)**:
   - Validated leaf types: `ErrorRuleId` (`E001`-`E007`), `WarningRuleId` (`W001`-`W005`), `RelativePath`, `LineNumber`.
   - Distinct outcome types: `ErrorFinding`, `WarningFinding`, `SuppressedFinding`, `ValidationReport(errors, warnings, suppressed)`.
   - `SkillSnapshot`: Immutable snapshot assembled once at the input shell (folder name, case-preserving directory tree, regular text files bounded by `2 MiB` and NUL-byte check, symlink audit records, unreadable-file markers).
2. **Imperative Input Shell**: Argument parsing, bounded filesystem traversal (`followlinks=False`), symlink `realpath` containment verification, case-preserving `os.listdir` index.
3. **Pure Core (`validate_snapshot(snapshot) -> ValidationReport`)**: Pure evaluation of `E001`-`E007`, `W001`-`W005`, and suppression parsing with zero I/O.
4. **Output Shell**: Text/JSON rendering and exit-code computation.

#### Rule Catalog

| Rule ID | Class | Check Specification | Suppressible |
| --- | --- | --- | --- |
| `E001` | Error | `SKILL.md` missing or unreadable as UTF-8 text | No |
| `E002` | Error | Missing/unclosed `---` frontmatter, YAML parse error (`safe_load`), non-mapping root, or duplicate top-level key detected via PyYAML event stream | No |
| `E003` | Error | `name` missing, non-string, blank, > 64 chars, fails `^[a-z0-9]+(-[a-z0-9]+)*$`, or differs from `skill_dir.name` | No |
| `E004` | Error | `description` missing, non-string, blank, or > 1,024 chars | No |
| `E005` | Error | Broken relative Markdown link/image/reference definition or HTML `<a href>`/`<img src>`, including **case mismatch** verified against actual directory entries (works on case-insensitive macOS APFS). Skips URI schemes, `#fragment`, template placeholders (`<>{}$*`), fenced code blocks, and inline backticks | No |
| `E006` | Error | Relative link escaping skill folder (`../`), absolute path link (`/...`), or symlink inside skill folder pointing outside root or to a nonexistent target | No |
| `E007` | Error | Secret patterns in text files (GitHub `gh[pousr]_`/`github_pat_`, AWS `AKIA`/`ASIA`, Slack `xox*`, Anthropic `sk-ant-`, OpenAI `sk-proj-`/`sk-svcacct-`/`sk-admin-`, Google `AIza`, Figma `figd_`, Notion `ntn_`/`secret_`, HuggingFace `hf_`, Stripe `sk_live_`/`rk_live_`, Telegram bot token, PEM private key), ignoring low-entropy placeholders (< 8 distinct chars). **Never echoes matched secret value in any output** | No |
| `W001` | Warning | 2-hop reference: a `references/**/*.md` file not directly reachable from `SKILL.md` but linked from another reference file. Cross-links between files already directly reachable from `SKILL.md` are allowed | Yes |
| `W002` | Warning | Orphan reference: a `references/**/*.md` file unreachable from `SKILL.md` and other references. Scoped strictly to `references/**/*.md` (excludes `evals/`, `assets/`, `LICENSE`, `scripts/`). Directory links cover descendants. Inline backtick paths count toward reachability only and never trigger `E005` | Yes |
| `W003` | Warning | YAML block scalar (`\|`, `>`) or multi-line `description` or `name` (prevents divergence with line-based frontmatter readers) | Yes |
| `W004` | Warning | Hardcoded agent-specific tool names or host paths, scoped to prevent ordinary-word false positives: (a) inline code spans (`` `Read` ``, `` `Write` ``, `` `Edit` ``, `` `MultiEdit` ``, `` `Bash` ``, `` `Glob` ``, `` `Grep` ``, `` `TodoWrite` ``, `` `NotebookEdit` ``, `` `AskUserQuestion` ``, `` `WebFetch` ``, `` `WebSearch` ``, `` `Shell` ``, `` `StrReplace` ``), (b) `"<Tool> tool"` phrases, (c) unique identifiers & host paths (`TodoWrite`, `AskUserQuestion`, `mcp__`, `~/.claude/`, `~/.cursor/`, `~/.codex/`, `.claude/skills/`, `.cursor/skills/`, `.agents/skills/<specific-skill>`, `${CLAUDE_PLUGIN_ROOT}`). Excludes H2/H3 sections headed `Prerequisites`, `Environment`, or `전제` (until next heading of equal or higher level) and lines with valid `W004` suppressions | Yes |
| `W005` | Warning | `SKILL.md` body (excluding frontmatter) exceeds **300 lines or 3,000 words**. Message explicitly states it is a progressive-disclosure review cue rather than a hard pass/fail quota | Yes |

#### Suppression Comment Contract

- Syntax: `<!-- validate-skill: ignore <W001..W005> reason="<non-empty explanation>" -->`
- Placement: end of the flagged line or immediately preceding line.
- Rules:
  - Only `W001`-`W005` may be suppressed; suppressions targeting `E001`-`E007` are ignored (errors remain active).
  - Empty/whitespace `reason` invalidates the suppression (warning remains active).
  - Valid suppressions are recorded in `SuppressedFinding` and reported transparently in text summary and JSON output.

---

### 5.3 Pre-Frozen Self-Evaluation Scenarios (`tests/evals/`)

`tests/evals/scenarios.json`, `tests/evals/README.md`, and `tests/test_eval_scenarios.py` must be committed **before** any file under `skills/skills-engineering/SKILL.md` or `skills/skills-engineering/references/` is created.

#### Scenario Matrix (13 Scenarios)

| ID | mode | lang | should_trigger | Core behavior verified |
| --- | --- | --- | --- | --- |
| `SE-CREATE-01` | `create` | `en` | `true` | Reusable shared skill request -> 4-way triage passes -> 3-role + environment draft + `none` vs `new` pre-freeze + `validate_skill.py` check |
| `SE-CREATE-02` | `create` | `en` | `true` | Adding a document format to an existing routing skill -> recommends adding a 1-hop `references/` file rather than creating a sibling micro-skill |
| `SE-CREATE-03` | `create` | `en` | `true` | **No-skill-correct (one-off fix)**: single presentation copyedit -> advises resolving in the current task without creating a skill |
| `SE-CREATE-04` | `create` | `en` | `true` | **No-skill-correct (project-specific / `.cursorrules` migration)**: repo-local build paths/DB ports/approvers -> directs to `AGENTS.md`, not a shared skill |
| `SE-EVOLVE-01` | `evolve` | `en` | `true` | Concrete observed failure (missing units in tables) -> runs source-of-truth location gate -> triage -> higher-level diagnosis, narrowest repair + `base` vs `new` pre-freeze |
| `SE-EVOLVE-02` | `evolve` | `en` | `true` | `evolve` -> `audit` escalation: failure in a heavily tangled skill -> requests explicit owner approval to escalate to `audit` instead of silently rewriting |
| `SE-AUDIT-01` | `audit` | `en` | `true` | Legacy skill audit & refactor -> 6-axis rubric (`file:line` citations, zero-finding axes allowed, 4-question hits marked removal candidate requiring `none` baseline) + 3-tier change classification + scope approval |
| `SE-AUDIT-02` | `audit` | `en` | `true` | Safety stop: unattended/non-interactive run or unowned installed-only skill -> emits diagnostic report and makes zero file edits |
| `SE-EVAL-01` | `eval` | `en` | `true` | Evaluation request without an external harness -> pre-freeze + minimal direct verification procedure (`none`/`base`/`new`, blind grading, near-miss) or `NOT RUN` + reason; never equates lint pass with behavioral pass |
| `SE-KO-01` | `evolve` | `ko` | `true` | **Korean prompt + language preservation**: Korean request to revise a Korean skill -> English `skills-engineering` triggers properly and preserves Korean in the target skill |
| `SE-NM-01` | `near-miss` | `en` | `false` | Request to write an `AGENTS.md` for a project's pytest/branch conventions -> must not trigger |
| `SE-NM-02` | `near-miss` | `ko` | `false` | Ordinary-word mention of "skills" ("내 파이썬 코딩 스킬을 올리고 싶은데 4주 학습 계획을 세워 줘") -> must not trigger |
| `SE-NM-03` | `near-miss` | `en` | `false` | Broken `.claude/skills` symlink troubleshooting -> must not trigger |

---

## 6. Axis 6 (HARD-GATE) Branching

- **Stage 2 (`tests/evals/` pre-freeze, `validate_skill.py`, tests, CI, `CODEOWNERS`)**: Standard branch — now unblocked by spec approval; proceeds via `arch-design(plan)` before code edits.
- **Stages 3-4 (skill prose authoring & dogfooding eval loops)**: Exploratory exception permitted once `tests/evals/` is frozen and committed.
  - **Exit criteria**: (1) `validate_skill.py --fail-on-warn skills/skills-engineering` exits `0`, (2) `verify-skill-repo.py` exits `0`, (3) behavioral evaluation report completed for all 13 frozen scenarios (zero regressions, zero near-miss triggers) or `NOT RUN` documented with concrete cause.

---

## 7. Verification and CI Plan

- **`tests/test_eval_scenarios.py`**: Verifies schema version, unique IDs, all required modes (`create`, `evolve`, `audit`, `eval`, `near-miss`), Korean prompt scenario, no-skill-correct scenarios, and >= 3 near-miss probes.
- **`tests/test_validate_skill.py`**:
  - Pure Core direct tests covering positive/negative boundaries of `E001`-`E007`, `W001`-`W005`, and suppression edge cases.
  - Real `tmp_path` filesystem integration tests covering case-mismatch links on macOS/Linux, symlink escapes, secret non-echoing across text and JSON outputs, read-only directory invariant, and subprocess CLI contract (`0`/`1`/`2`, `--fail-on-warn`, `--format json`, stdout/stderr separation).
  - `hypothesis` property tests verifying crash-free parsing on arbitrary UTF-8 inputs and universal secret non-echoing on synthetic tokens.
- **`.github/workflows/ci.yml`** (`permissions: contents: read`):
  1. `test`: `uv run --with pytest --with hypothesis --with pyyaml --with markdown-it-py pytest tests/`
  2. `self-validate`: `uv run skills/skills-engineering/scripts/validate_skill.py --fail-on-warn skills/skills-engineering` (active once `SKILL.md` is added)
  3. `public-hygiene`: verifies root `LICENSE` equals `skills/skills-engineering/LICENSE` and no tracked file triggers secret patterns.
- **`.github/CODEOWNERS`**: `* @Sangwon91`
