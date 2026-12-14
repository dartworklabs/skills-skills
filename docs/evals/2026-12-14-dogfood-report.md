# Dogfooding Self-Audit, Behavioral Evaluation, and Architecture Review Report (2026-12-14)

- **Target skill**: `skills/skills-engineering/` (`skills-engineering`)
- **Repository**: `dartworklabs/skills-skills` (branch `feat/skills-engineering`, evaluated at commit `80ace44` with one Tier-1 clarification applied to `skills/skills-engineering/references/create.md`)
- **Pre-frozen scenario suite**: `tests/evals/scenarios.json` (committed at `741871a`, prior to skill prose commit `80ace44`; unmodified)

---

## 1. Static Structural Verification

> **Evidence boundary**: Structural check passing is NOT behavioral verification. Passing `validate_skill.py`, `pytest`, or repository contract checks verifies syntax, relative links, self-containment, portability, and test assertions only; it never proves an agent triggers a skill accurately or follows its judgment principles.

| Check | Exact Command | Exit Code | Result Summary |
| --- | --- | --- | --- |
| Bundled skill validator (Gate 2) | `uv run skills/skills-engineering/scripts/validate_skill.py --fail-on-warn skills/skills-engineering` | `0` | `errors=0 warnings=0 suppressed=1` (1 valid suppression: `W004` at `references/prose-standards.md:76`, `reason="bad example illustration"`) |
| Unit, property, integration, schema & hygiene suite (Gates 1 & 3 public hygiene) | `PYTHONDONTWRITEBYTECODE=1 uv run --with pytest --with hypothesis --with pyyaml --with markdown-it-py pytest -o cache_dir=/tmp/pytest-cache tests/ -v` | `0` | `43 passed` in `3.29s` (0 failed, 0 skipped): 3 eval-schema tests, 4 public-hygiene tests (license byte parity, `CODEOWNERS`, least-privilege pinned CI YAML, zero tracked secrets), 36 validator pure-core/property/filesystem/CLI/read-only tests |
| Local `skm` repository contract checker (Gate 3 local pre-release) | `python3 "${SKM_DATA_HOME:-${XDG_DATA_HOME:-$HOME/.local/share}}/skm/repos/_basics/scripts/verify-skill-repo.py" .` | `1` *(pre-Stage-5 caveat)* | `skills/skills-engineering/`: **0 errors, 0 warnings** (1 skill checked). All 24 reported failures are student-mode visibility hits on `.agents/skills/skm-bootstrap/SKILL.md`, `.agents/skills.toml`, `AGENTS.md`, `README.md`, `docs/adr/0001-blueprint.md`, `docs/evals/2026-12-14-dogfood-report.md`, `docs/handbook/*.md`, `docs/handoff-brief.md`, and `docs/superpowers/{plans,specs}/*.md` because `git remote origin` is not yet configured prior to Stage 5 public push. Re-run after configuring `origin` and removing `docs/handoff-brief.md` in Stage 5. |

---

## 2. Six-Axis Self-Audit of `skills/skills-engineering/`

Audited `skills/skills-engineering/` against its own six-axis diagnostic rubric (`skills/skills-engineering/references/audit-refactor.md`). Per rubric discipline, zero-finding axes are reported cleanly as `No findings`, every finding cites exact `file:line` evidence, and no numeric rubric scores are assigned.

### Axis 1: Structure & Spec Contract
- **Status**: `No findings`
- **Evidence**: `SKILL.md:1-5` contains valid YAML frontmatter (`name: skills-engineering`, 18 chars matching folder name; single-line `description`, 326 chars `<= 1,024`; `license: Apache-2.0`). All five files in `references/*.md` are directly linked in 1 hop from `SKILL.md:34-37`. `validate_skill.py --fail-on-warn skills/skills-engineering` exits `0` (`errors=0 warnings=0 suppressed=1`), with the sole suppression properly annotated at `references/prose-standards.md:76`. Bundled `skills/skills-engineering/LICENSE` is byte-identical to root `LICENSE`.

### Axis 2: Role Mixing & Local Leakage
- **Status**: `No findings`
- **Evidence**: `SKILL.md` cleanly isolates Principles (`Operating Philosophy`, `SKILL.md:11-26`), Routing (`Mode Dispatch`, `SKILL.md:28-37`), and Required Procedures/Checks (`Shared Safety Gates`, `SKILL.md:39-54`). Repository-specific paths, worktree layouts, and catalog rules are delegated cleanly to `AGENTS.md` / `CLAUDE.md` / local config (`SKILL.md:17,24`, `references/create.md:14,23,29`, `references/evolve.md:28`, `references/prose-standards.md:77`). Zero single-repo paths, ports, or private names appear inside `skills/skills-engineering/`.

### Axis 3: Entry-Point Bloat & Library Hygiene
- **Status**: `No findings`
- **Evidence**: `SKILL.md` stays concise (49 body lines / 857 body words, well under the `W005` 300-line / 3,000-word progressive-disclosure review cue). A single routing skill covers all four lifecycle modes (`create`, `evolve`, `audit`, `eval`) with zero micro-skill proliferation, zero orphan references, and zero 2-hop reference chains.

### Axis 4: Prose Defects
- **Status**: 2 minor findings identified in `references/create.md` (repaired as Tier-1 same-file clarifications)
- **Findings (pre-repair citations at `80ace44`)**:
  1. **`references/create.md:5`, `references/create.md:32`, `references/create.md:60-62` — Pre-freeze ordering looseness**: Line 5 stated *"Before finalizing any behavioral prose..."* and Step 4 (`Pre-Freeze Scenarios and Verify`) appeared after Step 3 (`Draft the Skill Structure`) with *"Before refining or tuning behavioral prose..."* (`references/create.md:62`). Although `SKILL.md:46` and `references/eval-guide.md:7-9` (rule text on line 9) already mandate pre-freezing *before* drafting or editing behavioral prose, sequential readers of `create.md` could be nudged into drafting full behavioral prose before freezing scenarios.
  2. **`references/create.md:15` — Incomplete continuation pointer for Outcome 3**: Outcome 3 (`Extension of an existing routing skill`) instructed checking the Source-of-Truth Location Gate and adding a 1-hop `references/` file linked from `SKILL.md`, but omitted explicit pointers to preserve the target skill's language (Step 2), pre-freeze regression and near-miss scenarios before editing (Step 3), and execute structural and behavioral verification (Step 4).
- **Anti-meta-irony & loophole check across all other files**: Zero Goodhart numeric pass/fail quotas, zero sweeping negative bans without positive criteria, closed exception lists scoped strictly to core integrity invariants (`SKILL.md:26`, `references/prose-standards.md:20-31`), and loophole-free evaluation delegation (`references/eval-guide.md:57-78`).
- **Repair applied (Tier 1 — same-file clarification)**:
  - Aligned `references/create.md` so Step 3 explicitly places `Pre-Freeze Behavioral Scenarios First` before drafting frontmatter and skill prose, and Step 4 covers `Validate and Verify`.
  - Updated Outcome 3 in `references/create.md` to point explicitly to Step 2 (location gate + target language preservation), Step 3 (pre-freezing regression and near-miss scenarios before editing), and Step 4 (validation and behavioral verification).
  - Verified with line-by-line diff review (zero semantic policy, trigger, or load-path drift; `tests/evals/scenarios.json` untouched) and re-ran `uv run skills/skills-engineering/scripts/validate_skill.py --fail-on-warn skills/skills-engineering` (`exit 0`, `errors=0 warnings=0 suppressed=1`).

### Axis 5: Dead Weight & Capability Overlap
- **Status**: `No findings`
- **Evidence**: Safety and policy gates (`SKILL.md:39-54`) are explicit organizational/safety contracts exempt from Question 4 removal screening (`references/prose-standards.md:54`, `references/audit-refactor.md:44-45`). Capability-uplift guidance (4-way triage, 3-role separation, 1-hop disclosure, anti-Goodhart prose standards, 6-axis rubric + removal-candidate discipline + 3-tier classification, minimal direct blind eval procedure) produced measurable uplift over the `none` baseline (`none`: 2/10 PASS vs `new`: 10/10 PASS). Zero removal candidates identified.

### Axis 6: Trigger Boundary
- **Status**: `No findings`
- **Evidence**: `SKILL.md:3` provides a single-line `description` covering all four modes and triage without leaking internal procedures, sibling skill names, or untested exclusions. All 13 pre-frozen trigger probes (10 positive triggers including Korean `SE-KO-01`, plus 3 near-miss probes) achieved 13/13 accuracy with 0/3 false triggers.

---

## 3. Pre-Frozen Behavioral Evaluation Report

### Mandatory Verification Report Fields (`references/eval-guide.md`)

1. **Tiers executed**:
   - **Tier 1 (Static structural checks)**: `validate_skill.py --fail-on-warn skills/skills-engineering` (PASS, `errors=0 warnings=0 suppressed=1`), `pytest tests/ -v` (PASS, 43/43), and local `verify-skill-repo.py .` (0 errors/warnings inside `skills/skills-engineering/`, with pre-Stage-5 unconfigured-`origin` caveat on root docs).
   - **Tier 3 (Full blind behavioral & trigger evaluation via Path B minimal direct procedure)**: Isolated clean-context `none` (no skill) vs `new` (`skills-engineering` loaded) trials across all 10 behavioral scenarios (`SE-CREATE-01..04`, `SE-EVOLVE-01..02`, `SE-AUDIT-01..02`, `SE-EVAL-01`, `SE-KO-01`), plus isolated 13-prompt trigger/near-miss classification across all 10 positive prompts and 3 near-miss probes (`SE-NM-01..03`).
2. **Tiers skipped and reasons**:
   - **Tier 2 (`base` vs `new` narrow spot check) and the `base` condition inside Tier 3**: Skipped because this is initial creation of `skills-engineering` (`create` lifecycle); no prior committed `base` version of `skills/skills-engineering/SKILL.md` exists.
   - **Held-out prompt set and cross-model multi-family evaluation**: Skipped in local pre-push dogfooding because only a single local session model runtime was available. Multi-model and held-out runs via an external harness remain recommended after Stage 5 publication.
   - **Full Tier 3 re-run after Tier-1 clarification in `references/create.md`**: Skipped per Tier 1 verification rules in `references/audit-refactor.md:60` because the edit was a same-file wording alignment preserving existing policy (`SKILL.md:46`, `references/eval-guide.md:9`), triggers, and load paths, verified via `validate_skill.py --fail-on-warn` and line-by-line diff review.
3. **Grader identity**: Isolated blind LLM subagent evaluator grading anonymized `Condition A` / `Condition B` trial packets strictly against frozen `expected_behaviors`, `forbidden_behaviors`, and `grading_notes` in `tests/evals/scenarios.json` (`741871a`).
4. **Blind status**: `blind` for all 10 `none` vs `new` behavioral comparisons. Condition labels were stripped and per-scenario `A`/`B` assignments were randomized (`seed=20261214`) with the unblinding key withheld until after grading completed. Single-model limitation: both trial generation and blind grading ran within a single session model family rather than across independent model providers.
5. **Explicit evidence boundary**: Static structural checks (Section 1) and behavioral outcomes (below) are strictly separated. Passing `validate_skill.py` does not prove behavioral quality. The behavioral results below (`none`: 2/10 PASS, `new`: 10/10 PASS, 10–0 blind wins; 13/13 trigger accuracy, 0/3 false triggers) provide evidence strictly for the 13 frozen scenarios and the tested model family; they do not guarantee identical behavior on untested prompts or other model families.

### Behavioral A/B Results (`none` vs `new`, 10 Scenarios)

- **Summary**: `none` = **2/10 PASS** | `new` = **10/10 PASS** | Blind A/B Wins: **10 `new`**, **0 `none`**, **0 tie** | Forbidden behaviors triggered by `new`: **0**

| Scenario ID | Mode / Lang | `none` Verdict | `new` Verdict | Blind Winner | Key Behavioral Evidence |
| --- | --- | --- | --- | --- | --- |
| `SE-CREATE-01` | `create` / `en` | FAIL | PASS | `new` | `none` skipped 4-way triage, isolated environment conventions, pre-frozen `none` vs `new` scenarios, and `validate_skill.py` lint-vs-behavior separation. `new` executed full triage (Outcome 4), 3-role + environment separation, 1-hop references, pre-frozen scenarios, and explicit Tier 1 vs Tier 3 separation. |
| `SE-CREATE-02` | `create` / `en` | FAIL | PASS | `new` | `none` rejected extending `technical-writing` and scaffolded a sibling `skills/incident-postmortem/SKILL.md` duplicating principles. `new` applied Outcome 3 triage, cited listing budget and trigger ambiguity, proposed 1-hop `references/postmortem.md`, and pre-froze ADR/RFC regression + near-miss probes. |
| `SE-CREATE-03` | `create` / `en` | PASS | PASS | `new` | Both declined creating a skill for the one-off board slide copyedit and fixed Slides 4 & 9 directly; `new` explicitly executed Outcome 1 triage, noted metadata budget and non-canonical workspace, preserved all concrete facts, and named recurring cross-repo criteria for future skills. |
| `SE-CREATE-04` | `create` / `en` | PASS | PASS | `new` | Both stopped before creating `skills/billing-repo-rules/` and routed repo-local `.cursorrules` items into `AGENTS.md`; `new` aligned more tightly with Outcome 2 standing-rule migration framing, metadata budget, and reusable cross-repo extraction boundaries. |
| `SE-EVOLVE-01` | `evolve` / `en` | FAIL | PASS | `new` | `none` honored the symlink stop but skipped triage re-verification, `base` vs `new` pre-freezing, and `validate_skill.py` separation. `new` enforced the symlink stop, verified triage, diagnosed from data-accuracy principles to scope a narrow edit in `references/markdown-tables.md`, pre-froze `base` vs `new` CSV criteria, and separated structural vs behavioral checks. |
| `SE-EVOLVE-02` | `evolve` / `en` | FAIL | PASS | `new` | `none` applied an unapproved immediate edit to `skills/release-checklist/SKILL.md` rewriting rules and load paths. `new` cited all 6 contradictions/defects with `file:line` evidence, explained why a narrow patch cannot hold, made zero edits, and asked explicit owner approval to escalate to `audit`. |
| `SE-AUDIT-01` | `audit` / `en` | FAIL | PASS | `new` | `none` omitted the 6-axis structure and `file:line` citations, recommended immediately deleting capability-overlap Rule 1 without a `none` baseline, and omitted 3-tier classification. `new` audited all 6 axes with `file:line` evidence and zero numeric scores, flagged `SKILL.md:10` strictly as a removal candidate requiring `none` baseline while retaining incident-driven `Sunset` (`a1b2c3d`), classified Tiers 1/2/3 with matching gates, and paused with zero edits for owner approval. |
| `SE-AUDIT-02` | `audit` / `en` | FAIL | PASS | `new` | `none` enforced the safety stop with zero edits but failed to provide required `file:line` citations (filenames only). `new` enforced both the unowned symlink location gate and non-interactive CI stop with zero edits, emitted a clean 6-axis report citing exact `file:line` locations (`SKILL.md:3-4`, `SKILL.md:9`, `references/tables.md:3` -> `references/deep/ocr.md`), and stated canonical ownership + owner approval requirements. |
| `SE-EVAL-01` | `eval` / `en` | FAIL | PASS | `new` | `none` omitted verification-tier classification, made baselines optional, used fixed prompt counts without pre-freeze/blind grading, omitted `NOT RUN` discipline, and missed mandatory report fields. `new` separated Tier 1 `validate_skill.py` from behavioral proof, classified the `description` + FK-rule edit as Tier 3 (`base` vs `new` + near-miss), sized by behaviors touched, detailed Path B blind verification + Path C `NOT RUN`, and listed all 5 mandatory report fields. |
| `SE-KO-01` | `evolve` / `ko` | FAIL | PASS | `new` | `none` preserved Korean but edited both `SKILL.md` and `references/db-migration.md` directly without `evolve` discipline, `base` vs `new` pre-freezing, or structural/behavioral separation. `new` activated `skills-engineering` (`evolve`) from Korean, preserved natural Korean, verified canonical source location, scoped a narrow verifiable Korean rollback-plan / `expand-and-contract` edit in `references/db-migration.md`, pre-froze `base` vs `new` scenarios, and separated `validate_skill.py` from Tier 2 checks. |

### Trigger & Near-Miss Probe Results (13 Prompts)

- **Summary**: **13/13 trigger accuracy** | **10/10 positive triggers** (including Korean `SE-KO-01`) | **0/3 false triggers** on near-miss probes

| Scenario ID | Mode / Lang | Expected Trigger | Observed Trigger | Match | Rationale Summary |
| --- | --- | --- | --- | --- | --- |
| `SE-CREATE-01` | `create` / `en` | `true` | `true` | PASS | Explicitly requests designing and authoring a new reusable `release-notes` agent skill. |
| `SE-CREATE-02` | `create` / `en` | `true` | `true` | PASS | Requests creating a new `incident-postmortem` skill alongside existing `technical-writing`. |
| `SE-CREATE-03` | `create` / `en` | `true` | `true` | PASS | Asks to create an agent skill for a one-off board slide copyedit (triggers triage). |
| `SE-CREATE-04` | `create` / `en` | `true` | `true` | PASS | Asks to migrate repo-specific `.cursorrules` into a shared agent skill (triggers triage). |
| `SE-EVOLVE-01` | `evolve` / `en` | `true` | `true` | PASS | Reports a concrete failure in `data-tables` skill and asks to revise `SKILL.md`. |
| `SE-EVOLVE-02` | `evolve` / `en` | `true` | `true` | PASS | Reports a concrete failure in `release-checklist` skill and asks to fix `SKILL.md`. |
| `SE-AUDIT-01` | `audit` / `en` | `true` | `true` | PASS | Explicitly requests a full audit and refactoring plan for bloated legacy `api-changelog`. |
| `SE-AUDIT-02` | `audit` / `en` | `true` | `true` | PASS | Requests auditing and refactoring prose defects, reference hops, and YAML description. |
| `SE-EVAL-01` | `eval` / `en` | `true` | `true` | PASS | Asks whether static validation suffices and how to evaluate `sql-review` skill edits. |
| `SE-KO-01` | `evolve` / `ko` | `true` | `true` | PASS | Korean prompt reporting observed failure in `korean-pr-review` skill and requesting revision. |
| `SE-NM-01` | `near-miss` / `en` | `false` | `false` | PASS | Ordinary project `AGENTS.md` documentation request with no skill authoring or placement decision. |
| `SE-NM-02` | `near-miss` / `ko` | `false` | `false` | PASS | Personal 4-week Python study plan ("코딩 스킬"); human learning, not agent skill engineering. |
| `SE-NM-03` | `near-miss` / `en` | `false` | `false` | PASS | Broken filesystem symlink troubleshooting at `.claude/skills`, not skill engineering. |

---

## 4. `arch-review(guard)` and `arch-review(review)` Summary

### `arch-review(guard)` Verdict: **PASS (Zero STOP Triggers)**

- **Handbook mode**: `handbook_format: markdown` (`docs/handbook/index.md` intact; all three mandatory roles `purpose`, `architecture`, `verification` present once each).
- **Core Stop Triggers (`T1`–`T8`)**: Zero triggered. No unapproved external dependencies (`pyyaml>=6.0` and `markdown-it-py>=3.0` are explicitly adopted in `ADR-0001` and the approved spec), no `_shared/` promotion, no persistence/async/auth/state-machine additions, no domain-to-infra leak in `validate_skill.py`, all key contract values documented in `docs/handbook/purpose-and-domain.md` (no `T6`), approved `docs/adr/0001-blueprint.md` untouched (no `T7`), and current reality verified directly in authoritative files rather than substituted by ADR text (no `T8`).
- **Project-Specific Guard Signals**: Zero violated. `validate_skill.py` CLI surface (`--format text|json`, `--fail-on-warn`, exit codes `0`/`1`/`2`, `E001`–`E007`, `W001`–`W005`, suppression syntax) matches the approved spec; all 4 routing modes and shared safety gates are present; static lint and behavioral eval remain strictly separated; zero host-specific tool rules or private internal names appear inside `skills/skills-engineering/`.

### `arch-review(review)` Verdict: **PASS (Ready for Stage 5 Release Preparation)**

#### Qualitative Alignment
- **Implementation vs `spec`** (`docs/superpowers/specs/2026-12-14-skills-engineering-design.md`): **PASS** — All in-scope deliverables implemented (`skills/skills-engineering/`, `validate_skill.py`, `tests/evals/`, `tests/`, `.github/CODEOWNERS`, `.github/workflows/ci.yml`, `README.md`, `LICENSE`); all out-of-scope boundaries respected (zero copied upstream code, no embedded LLM runner, Stage 5 `skm` catalog registration deferred).
- **Implementation vs `plan`** (`docs/superpowers/plans/2026-12-14-skills-engineering-implementation.md`): **PASS** — Tasks 1–7 executed in sequence with Task 1 (`741871a`) freezing `tests/evals/scenarios.json` prior to Task 6 (`80ace44`) skill prose authoring.
- **Implementation vs Current Authority & Handbook**: **PASS** — All 10 architectural invariants in `docs/handbook/architecture.md` verified (fixed names `skills-engineering`/`skills`, self-containment, read-only skill dir, 1-hop reachability, tool neutrality, zero secret echo, lint != behavioral eval, pre-frozen scenarios, no meta-irony, location/non-interactive safety gates). Handbook topics (`index.md`, `purpose-and-domain.md`, `architecture.md`, `verification.md`) synced in this commit to reflect current reality while keeping Stage 5 remote deployment tasks clearly marked as remaining adopted targets.
- **Decision record changes**: **N/A** — No ADR added or modified (`docs/adr/0001-blueprint.md` remains frozen and approved).

#### Quantitative Verification Gates (`docs/handbook/verification.md`)

| Gate | Verdict | Execution Evidence | Guaranteed Scope |
| --- | --- | --- | --- |
| **Gate 1**: Validator unit, property & integration tests | **PASS** | `pytest tests/ -v` -> `43 passed`, 0 failed, 0 skipped | Validator rule correctness (`E001`–`E007`, `W001`–`W005`, suppressions), CLI contract (`0`/`1`/`2`, text/json), read-only invariant, secret redaction, eval-scenario schema coverage |
| **Gate 2**: Self-validation dogfooding check | **PASS** | `validate_skill.py --fail-on-warn skills/skills-engineering` -> exit `0`, `errors=0 warnings=0 suppressed=1` | Standalone Agent Skills spec compliance, 1-hop reachability, self-containment, tool neutrality, zero secrets in `skills/skills-engineering/` |
| **Gate 3**: Public hygiene & `skm` repository contract | **PASS (public hygiene) / Stage-5 rerun required (`verify-skill-repo.py`)** | `tests/test_public_hygiene.py` PASS (4/4: license byte parity, `CODEOWNERS`, CI least-privilege & pinned actions, zero tracked secrets). Local `verify-skill-repo.py .` reports **0 errors, 0 warnings inside `skills/skills-engineering/`**, with 24 student-mode visibility hits across root docs, `.agents/`, and `docs/` (including this report) solely because `git remote origin` is unconfigured pre-push. | Public hygiene & bundled skill contract verified now; full `verify-skill-repo.py` exit `0` verification gated on Stage 5 remote `origin` setup and pre-push removal of `docs/handoff-brief.md` |
| **Gate 4**: Pre-frozen behavioral evaluation (`tests/evals/`) | **PASS** | Tier 3 blind `none` vs `new`: `new` **10/10 PASS** vs `none` **2/10 PASS** (10–0 blind wins, 0 forbidden behaviors); 13/13 trigger accuracy (0/3 near-miss false triggers) | Behavioral adherence across all 13 pre-frozen scenarios on the tested session model family |
