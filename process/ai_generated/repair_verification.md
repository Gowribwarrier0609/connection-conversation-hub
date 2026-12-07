# Repair verification — current evidence

AI-authored reconciliation of saved records; no new tests or code changes in this task. [Handover](../handover.md) is the resume source.

## Implemented repairs

All-items action tracker with independent filters; source-versus-target/company tags; reviewable waiting and completed-context categories; manually added items and independent note saving; pending-review recovery; exact duplicate checks; date/evidence validation; explicit completeness handling instead of a silent five-item cap; question/rationale output contract; bounded schema/content correction; contact-specific samples and stale-request suppression. Manual-only task entries do not count as conversations. Legacy tags are labeled inherited rather than presented as new identity inferences.

## Recorded verification

- 41 Python tests: persistence/approval, fixtures, migration, associations, recovery, dates and bounded provider-error behavior. Later work log records a 41-test rerun; neither is a fresh result from this documentation task.
- 9 JavaScript contracts: isolated mock DOM; not real browser rendering/click evidence.
- 7 real HTTP checks against temporary data: manual capture, note reuse, review recovery, tagged approval, repeat-approval rejection, progress changes and absent-key handling.
- 18 real extraction scenarios plus 3 real suggestion calls after pacing: seven-task completeness and waiting queries observed; suggestions are actual questions. Four semantic outliers remain; no historical HTTP400 recurred in this sample. Fallback was fixture-tested but not needed in the paced live outputs.

Exact evidence and outputs: [live report](live_regression_results.md), [live JSON summary](live_regression_summary.json), [HTTP evidence](http_repair_results.json), [migration copy test](migration_verification.json), [check summary](repair_check_summary.json). Successful response validation is not a perfect task/meaning score.

## Data migration

The recorded copy test preserved 5 companies, 3 contacts, 5 notes, 9 drafts and 2 actions, with identical original action content and an automatically created backup. Subsequent live runs used v2 and preserved two actions/five notes during testing. Current read-only inspection confirms v2 action columns and an actual backup file, not a rerun of migration. Historical “migration next startup” notes are no longer an accurate unconditional current status. On any still-v1 populated database, the app creates a backup before migration. Do not run competing versions on one DB.

## Unresolved

Pending third-party promise classification; vague timing loss; action-intention rewriting; leading question assumptions. Manual browser workflow and student usefulness ratings remain unverified. These fixes are implemented, not proof every semantic edge case is resolved. See [current guide](prototype_test_guide.md) and wait for student direction before further tests/repairs.

Original detailed repair matrix and historical pending statements: [exact archived version](../ai_generated/documentation_history/20261103T025554Z/ai_generated/repair_verification.md).
