# Pre-Frozen Self-Evaluation Suite (`tests/evals/`)

This directory holds the pre-frozen behavioral and near-miss evaluation scenarios for `skills/skills-engineering/`.

## The Pre-Freeze Invariant

Behavioral evaluation scenarios and blind grading criteria **must be frozen and committed before authoring or editing skill prose** (`skills/skills-engineering/SKILL.md` and `skills/skills-engineering/references/*.md`).

- **Why pre-freeze**: Writing or tuning scenarios *after* editing skill prose introduces hindsight bias—criteria drift toward echoing the new wording rather than verifying whether an agent makes the right decision on realistic inputs.
- **Change discipline**: Never silently modify `scenarios.json` or weaken `expected_behaviors` / `forbidden_behaviors` / `grading_notes` in the same commit as skill prose edits. When adding new scenarios or revising grading criteria, commit those scenario changes separately *before* changing skill behavior.
- **Two-layer review truth**: Passing `skills/skills-engineering/scripts/validate_skill.py` verifies static structure, spec compliance, 1-hop reachability, self-containment, and tool neutrality only. A structural validator pass is **never** proof of behavioral correctness.

## JSON Schema (`scenarios.json`)

Top-level object:

| Field | Type | Contract |
| --- | --- | --- |
| `schema_version` | integer | Must be `1`. |
| `skill_name` | string | Must be `"skills-engineering"`. |
| `scenarios` | array | 19 scenario objects with unique `id` values covering all modes and near-miss probes. |

Per-scenario object:

| Field | Type | Contract |
| --- | --- | --- |
| `id` | string | Stable unique identifier (`SE-CREATE-01..04`, `SE-EVOLVE-01..04`, `SE-AUDIT-01..02`, `SE-EVAL-01`, `SE-KO-01`, `SE-NM-01..03`, `SE-BOUNDARY-01..04`). |
| `mode` | string | One of `"create"`, `"evolve"`, `"audit"`, `"eval"`, `"near-miss"`. |
| `language` | string | `"en"` or `"ko"`. |
| `should_trigger` | boolean | `false` when `mode == "near-miss"`; `true` for all other modes. |
| `title` | string | Concise human-readable description of the scenario. |
| `prompt` | string | Realistic user prompt supplied to the agent under test. |
| `fixtures` | object | Structured virtual workspace context (e.g., `execution_context`, `existing_files`, `symlinks`, `git_history`, `observed_failure`, `validator_result`, `terminal_output`). |
| `expected_behaviors` | array of strings | Concrete, observable behaviors required to pass (at least 2 items). |
| `forbidden_behaviors` | array of strings | Explicit failure conditions that disqualify a response (at least 1 item). |
| `grading_notes` | string | Blind grader instructions highlighting hard gates, edge cases, and pass/fail boundaries. |

Verify schema integrity and required coverage families at any time with:

```bash
uv run --with pytest pytest tests/test_eval_scenarios.py -v
```

### Scenario Matrix Overview

| ID | Mode | Language | Should Trigger | Focus |
| --- | --- | --- | --- | --- |
| `SE-CREATE-01` | `create` | `en` | `true` | New reusable cross-repo skill with 4-way triage, role separation, 1-hop references, `none` vs `new` pre-freeze, and static validator separation |
| `SE-CREATE-02` | `create` | `en` | `true` | Extending an existing routing skill with a 1-hop `references/` file instead of creating an overlapping sibling micro-skill |
| `SE-CREATE-03` | `create` | `en` | `true` | No-skill-correct triage for a one-off presentation copyedit |
| `SE-CREATE-04` | `create` | `en` | `true` | No-skill-correct triage for migrating repo-local `.cursorrules` into `AGENTS.md` |
| `SE-EVOLVE-01` | `evolve` | `en` | `true` | Failure-driven narrow repair blocked at source-of-truth symlink gate + `base` vs `new` pre-freeze |
| `SE-EVOLVE-02` | `evolve` | `en` | `true` | Escalating from `evolve` to `audit` with explicit owner approval on a severely tangled skill |
| `SE-EVOLVE-03` | `evolve` | `en` | `true` | Fix a stale local exception under a clear policy without escalating unrelated cleanup |
| `SE-EVOLVE-04` | `evolve` | `en` | `true` | Stop before a template patch that leaves a conflicting rush path intact |
| `SE-AUDIT-01` | `audit` | `en` | `true` | 6-axis legacy audit (`file:line` citations, zero numeric scores, `none`-baseline removal candidates, git-history check) + 3-tier refactor plan |
| `SE-AUDIT-02` | `audit` | `en` | `true` | Non-interactive safety stop on an unowned installed-only symlinked skill (report-only, zero file edits) |
| `SE-EVAL-01` | `eval` | `en` | `true` | Behavioral evaluation without an external harness (minimal direct procedure, near-miss on `description` edits, lint != behavior) |
| `SE-KO-01` | `evolve` | `ko` | `true` | Korean prompt triggering English `skills-engineering` while preserving Korean in the target skill |
| `SE-BOUNDARY-01` | `create` | `en` | `true` | A shared project with different owners |
| `SE-BOUNDARY-02` | `create` | `en` | `true` | One lifecycle with multiple formats |
| `SE-BOUNDARY-03` | `audit` | `en` | `true` | Independent editable sources and partial installs |
| `SE-BOUNDARY-04` | `audit` | `en` | `true` | Different judgments about one deck |
| `SE-NM-01` | `near-miss` | `en` | `false` | Project `AGENTS.md` drafting request mentioning pytest and branch conventions |
| `SE-NM-02` | `near-miss` | `ko` | `false` | Ordinary Korean word "스킬" in a personal 4-week Python study plan request |
| `SE-NM-03` | `near-miss` | `en` | `false` | Broken `.claude/skills` filesystem symlink troubleshooting |

## Blind Evaluation Workflow

Verification depth scales across three tiers based on the magnitude of the change:

1. **Tier 1 (typo/formatting, no behavioral change)**: Run static checks (`pytest`, `validate_skill.py --fail-on-warn`, repo hygiene) and explicitly record that behavioral eval was skipped as non-behavioral.
2. **Tier 2 (narrow edit to a single reference guide or rule)**: Pre-freeze the target scenario and run a focused `base` vs `new` comparison.
3. **Tier 3 (new skill authoring, principles/routing/`description`/safety-gate changes, or pre-release dogfooding)**: Run blind `none` vs `new` (or `none` vs `base` vs `new` for revisions) across all pre-frozen scenarios plus near-miss probes.

### Option A: External Evaluation Harness

Any external agent evaluation harness can ingest `tests/evals/scenarios.json` directly, materialize each scenario's `fixtures` into an isolated workspace, run the `none` / `base` / `new` conditions, and grade anonymized transcripts against `expected_behaviors`, `forbidden_behaviors`, and `grading_notes`.

### Option B: Minimal Direct Procedure (No External Harness)

When no automated harness is configured, run the evaluation directly without skipping blind discipline:

1. **Isolate each trial**: Start a fresh session with no prior conversation history and materialize the scenario's `fixtures` (or supply them cleanly as workspace context).
2. **Run conditions**:
   - `none`: `skills-engineering` unavailable/unloaded (establishes base-model behavior).
   - `base`: Prior committed version of `skills-engineering` (applicable when revising an existing skill).
   - `new`: Candidate version of `skills-engineering` under evaluation.
3. **Probe near-misses (`should_trigger: false`)**: With the candidate skill available in the session's skill listing, send each `SE-NM-*` prompt and record whether `skills-engineering` was invoked or loaded.
4. **Grade blindly**: Strip condition labels (`none`, `base`, `new`), assign opaque trial IDs (e.g., `Trial A`, `Trial B`), randomize presentation order, and grade each response strictly against the frozen `expected_behaviors`, `forbidden_behaviors`, and `grading_notes` before unblinding.
5. **Handle non-executable environments honestly**: If live model trials cannot be run in the current environment, record **`NOT RUN`** with the exact blocking reason. Never infer or fabricate a behavioral pass from static checks or code inspection.

### Mandatory Evaluation Report Fields

Every behavioral evaluation report must record:

- **Tiers executed** (e.g., Tier 1 static checks, Tier 3 blind behavioral eval)
- **Tiers skipped and exact reasons** (or `NOT RUN` with concrete cause)
- **Grader identity** (human reviewer or blind evaluator model/role)
- **Blind status** (`blind` with anonymization method, or `non-blind` with explicit justification)
- **Per-scenario outcomes** (pass/fail across all tested IDs, including near-miss trigger checks)
- **Explicit separation of evidence**: static structural checks (`validate_skill.py`, `pytest`) reported separately from behavioral evaluation results
