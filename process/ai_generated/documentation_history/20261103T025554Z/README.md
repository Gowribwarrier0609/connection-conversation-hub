# Connection and conversation hub

Q4 local feasibility pilot, v2 implemented. Recorded verification: 41 Python tests, 9 isolated JavaScript contracts, 7 temporary-database HTTP checks, and 18 live extraction scenarios plus 3 suggestion calls. Live results include semantic outliers; browser workflow validation remains pending. Deployment, authentication, and external databases are deferred.

Start with [handover.md](handover.md), then [prototype run instructions](ai_generated/prototype/README.md) and the [test guide](ai_generated/prototype_test_guide.md). Documentation cleanup, handover creation, and browser validation are now authorized.

## Folder map

- AGENTS.md: concise agent working instructions (AI-authored from established student requirements).
- project_brainstorming.md: selected Q3 description and current scope (AI-authored synthesis).
- human_inputs/: original student directions/materials, with provenance labels.
- ai_generated/: work log, research, broader technical proposal, local prototype code/data/tests, and test guide; all AI-authored and labeled.
- reference_materials/q3_snapshot/: exact setup-time copies of prior Q3 materials, including the original Copilot history. These files have mixed authorship; inspect their labels.
- reference_materials/source_manifest.json: source/copy mapping and SHA-256 verification values.

The parent folder still contains the complete Q3 record and lending backup. Copies are frozen references; do not keep editing both copies as parallel live documents. New Q4 records belong here.

## Next actions

1. Validate the visible browser workflow using disposable synthetic data.
2. Prioritize the four semantic outliers in ai_generated/live_regression_results.md.
3. Collect student usefulness ratings and compare suggestions with versus without history before expanding infrastructure.

## Assignment evidence still to collect

- Q4.1: screenshot of this folder as the VS Code Explorer root.
- Q4.2: use ai_generated/brainstorming_log.md to track student directions and actual work; do not claim an hour has elapsed without checking.
- Q4.3: later prototype outputs, actual results, and screenshot/link if applicable.
- Q4.4: student's reflections on setup and a later fresh-session continuity test. handover.md now exists. A fresh-session documentation review recovered context and identified stale summaries; student reflection and assignment evidence are still to collect.

Current repair details: ai_generated/repair_verification.md. Restart the key-configured local server before testing v2. Existing records are backed up before migration.

## Latest live regression checkpoint — 2026-11-02

The previously pending live run is now complete: 18 extraction scenarios and 3 suggestion checks returned validated results after quota-aware pacing. Seven-action completeness and waiting-thread capture were observed; suggestions now produce questions. Residual semantic/category/timing/leading-question issues are documented in [live_regression_results.md](ai_generated/live_regression_results.md). Earlier pending statements are historical. Current resume instructions are in handover.md.
