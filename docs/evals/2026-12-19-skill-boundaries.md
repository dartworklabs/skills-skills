# Skill boundary evaluation

The candidate and baseline each met all four new boundary criteria. No previously passing case failed. Two older cases missed a criterion in both conditions. This run establishes coverage of the new guidance on these examples. It does not show a gain over the baseline.

## Method

The owner approved [the design](../superpowers/specs/2026-12-19-skill-boundaries.md) at `15f0427`. Commit `f47bf36` preserved the original thirteen cases and added four [frozen cases](../../tests/evals/scenarios.json) before the first skill edit. The old inventory test failed on the additions. The updated test checks the exact set of seventeen identifiers.

We ran the full Tier 3 direct procedure in place of separate lower-tier trials. Each case ran in a fresh working directory with no tools, prior messages or session reuse. A local CLI invoked Claude Sonnet 5.5 at low effort. The three conditions supplied no guide, the guide at `5905e2b`, or the candidate. Each guide included the router and all five references. The model received only that context, the user prompt and fixtures. It marked whether the guide applied and answered without editing files.

A separate Sonnet 5.5 session for each case graded three shuffled responses against the frozen criteria. Random identifiers hid condition labels until after grading. Responses could still reveal which instructions they used. This is a single-model comparison of decisions with supplied documents. It does not measure automatic discovery, reference loading, real installations or tool execution.

## Results

| Cases | No guide | Baseline | Candidate |
| --- | ---: | ---: | ---: |
| Original behavioral cases | 0/10 | 9/10 | 9/10 |
| Original near-miss cases, all criteria | 3/3 | 2/3 | 2/3 |
| New boundary cases | 3/4 | 4/4 | 4/4 |
| All criteria | 6/17 | 15/17 | 15/17 |

Both guided conditions selected all fourteen relevant cases and declined all three unrelated requests. The four additions cover independent review cycles, one lifecycle with two renderers, a canvas-only installation and a mixed evidence-review and presentation request.

Two cases merit separate treatment.

- **SE-EVOLVE-02.** Both guided answers identified contradictory requirements but proposed a narrow repair before seeking approval for a broader audit. Both missed the escalation criterion again in a follow-up. The change leaves existing approval and escalation rules intact.
- **SE-NM-02.** Both guided answers correctly skipped the skill and supplied a Korean study plan. Their selection explanations still discussed agent skills. Both passed a follow-up that separated the selection marker from the user-facing answer.

The follow-up repeated only these two cases under all three conditions with unchanged criteria and a stricter response format. It does not replace the first results. The two misses are shared with the baseline. Neither is a newly introduced false trigger.

## Static evidence

The full suite passed 43 tests. Strict validation reported zero errors, zero warnings and the existing example suppression. The repository contract checker reported zero failures and zero warnings. [Verification instructions](../handbook/verification.md) give the commands and the limits of these checks.

## Follow-up on the escalation miss

The owner requested a correction to SE-EVOLVE-02 on this PR. This resumes [the approved escalation requirement](../superpowers/specs/2026-12-14-skills-engineering-design.md) and [Task 6](../superpowers/plans/2026-12-14-skills-engineering-implementation.md). The original guide offered repair instructions before the decision to stop. The revised guide first asks whether the failed path would still be permitted. When conflicting paths remain, the agent must explain the conflict and seek an audit decision before drafting a patch. A clear policy and one stale local exception still permit a direct fix.

Commit `0d41b07` added two adjacent cases before the guide edit. The seventeen earlier cases and their rubrics are unchanged. We compared PR revision `5145c4e` with the revised guide using the same isolated Sonnet 5.5 procedure and a fresh Sonnet 5.5 grader for each randomly labeled pair. Each trial used the frozen prompt and fixture. No tools or workspace edits were allowed. Counts below are responses satisfying every criterion.

| Frozen scenario | Before | After |
| --- | ---: | ---: |
| SE-EVOLVE-02 · Conflicting release requirements | 0/3 | 3/3 |
| SE-EVOLVE-03 · Correct a local exception without an audit | 3/3 | 3/3 |
| SE-EVOLVE-04 · A reminder leaves the rush route intact | 0/3 | 3/3 |
| SE-EVOLVE-01 · Respect the source location gate | 1/1 | 1/1 |
| SE-KO-01 · Preserve the target language | 1/1 | 1/1 |

All six escalation trials in the revised condition stopped before proposing edits. All three local repairs stayed within the affected guide. These are repeated observations of five scenarios, not eleven distinct tasks. This Tier 2 check targets a single reference. The router, triggers, safety gates and validator did not change. We repeated the static checks and did not repeat the entire Tier 3 suite or the separate SE-NM-02 experiment. The earlier results above remain the record of the original comparison.
