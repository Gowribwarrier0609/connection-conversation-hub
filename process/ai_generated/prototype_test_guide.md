# Prototype test guide — current v2

AI-authored. [Handover](../handover.md) records current status and authorization. **This reconciliation is documentation-only: the checklist below is future work, not instruction to run it now.**

## What is already verified

41 Python tests, 9 isolated JS contracts, 7 temporary-DB HTTP checks; 8 baseline and 10 outlier live extraction scenarios plus 3 suggestion calls. [Live report](live_regression_results.md) has raw links, four semantic outliers and rate-limit details. Live testing is complete for that small set; it is no longer blocked by a missing key in the historical test session. Future server/key availability is unknown. Visual browser acceptance is still pending.

## Manual checklist when authorized

1. Run `python3 app.py --port 8766` from prototype/ in the key-configured terminal if AI is needed. Do not run old/new servers against the same DB. Open http://127.0.0.1:8766. No key is needed for manual capture.
2. Tracker: all approved items initially visible. Apply company, connection, status and search filters; Clear filters restores all. Changing capture contact must not implicitly filter the tracker.
3. Review/recovery: use disposable synthetic content, add/edit an item, save review progress, reload and resume. No approved row before approval. Unsaved edits are not guaranteed autosaved.
4. Approval: review company/target/source distinctions, progress and date. Unknown target is unlinked unless explicit create-contact consent is selected. Approve and verify one correct row survives reload. Use a temporary DB or clearly labeled disposable rows for write tests; do not treat current user data as disposable.
5. Duplicates/manual mode: repeated task should warn without intentional override; identical source note reused. Manual note/action works without provider access. A manual-only task must not falsely clear a stale-conversation flag.
6. Attention: confirm the three recorded-activity rules and boundary windows; red has a reason label. Seed examples age from first initialization, so compute expected dates rather than assume a screenshot never changes.
7. AI: verify next action versus outstanding query versus completed context, evidence/dates, long-note completeness and manual correction. Compare useful questions with/without history. Check the four known outliers; do not equate valid JSON/quotes with semantic truth.

Record each item as Pass / Fail / Not tested, with expected/actual behavior. Student feedback belongs verbatim in human_inputs/; agent interpretation belongs in the work log. No credentials in reports. The student previously chose manual testing; no full results are recorded yet.

## Automated checks when authorized

From prototype/: `python3 -m unittest discover -s tests -v`; `python3 http_acceptance.py` uses a temporary DB. Isolated JS tests are in tests/test_ui.cjs and were run via Node REPL because shell Node was unavailable. Do not install tools just because they appear in old instructions.

Live `test_live_server.py --port 8766` covers the eight baseline cases and two suggestion calls. `regression_paced.py` continues key baseline cases, three suggestion calls and ten outliers with pacing; inspect its actual scope before rerunning to avoid unnecessary quota use. Both discard extraction drafts rather than approve tracker writes; concurrent student edits can affect count comparisons. `evaluate.py` uses the invoking process environment; a key configured in another running server is not automatically available to it. Historical audit_edge_cases.py is v1-only.

## Current outliers to assess

- Future third-party commitment marked completed rather than conditional waiting.
- “Next month” lost from action wording despite correct blank exact date.
- Reconnect commitment reframed as scheduling.
- Question presupposes a past benefit not established by its source.

Source cases: prototype/data/evaluation_cases.json and outlier_cases.json; live evidence in live_regression_results.md. Outcomes are agent judgments on synthetic data, not student ratings or a general accuracy estimate.

## Historical guide

The complete prior checklists, connection troubleshooting and stage-specific test counts are preserved [in the archive](../ai_generated/documentation_history/20261103T025554Z/ai_generated/prototype_test_guide.md). They are not current claims that live testing is unperformed or handover absent. The prototype's own README is untouched as requested; use its run mechanics, but resolve status differences through handover.md.
