# Repair implementation and verification — AI-authored

## Current status — 2026-11-02

AI-authored status reconciliation: the local v2 prototype is implemented; deployment, authentication, and external databases remain deferred. Recorded checks: 41 Python tests, 9 isolated JavaScript contracts, 7 temporary-DB HTTP checks, and 18 live extraction scenarios plus 3 suggestion calls. Successful responses do not imply perfect semantic quality. See [live regression results](live_regression_results.md) for four remaining semantic outliers. Browser workflow validation and student usefulness ratings remain pending. Documentation cleanup, handover creation, and browser validation are now authorized. Historical sections below preserve the sequence of earlier decisions; their pending/no-key statements are superseded by this status.


2026-11-02 (America/New_York). Implements the approved combined recommendation. This is a repair report, not the final handover. Historical audit results remain intact.

## Implemented

| Finding | Repair | Verification |
| --- | --- | --- |
| Action tracker missing | Table with company, target connection, status, date, source/evidence; all approved items shown by default. | HTTP approval-to-state check, backend association tests, isolated JS rendering/filter checks. |
| Dropdown restricts browsing | Separate optional company/connection/status/search filters and Clear filters; capture contact does not filter tracker. Company summary buttons explicitly filter the action table. | Nine JS contract checks include filters and contact independence. |
| Wrong source/target association | Action has explicit company and target connection/name distinct from conversation contact. Unknown people remain unlinked unless user explicitly checks create-contact on approval. | Target/source persistence, mismatched-company rejection, explicit creation tests. |
| Missed already-asked query | Extraction categories distinguish next action, waiting thread, completed context; review allows To do/Waiting for response/Done. Completed context is initially unchecked. | Schema/review/storage tests; live categorization still needs regression run. |
| Silent five-item cap | Removed cap of five for extraction; up to 40 items with explicit completeness metadata, visible warnings at safety limit, and rejection of token-truncated responses. | Seven-item validation and truncation regressions; actual live recall pending. |
| No manual correction/outage capture | Add missed/manual items during review; save notes without AI; separate manual-action creation. | Backend and real HTTP checks without a key. |
| Pending draft lost on reload | Saved pending drafts exposed in state, restored on load; Save review progress and Save & close review; unsaved-edit navigation warning. | State/HTTP recovery tests; actual browser navigation still unverified. |
| Duplicate notes/actions | Reuse same contact/date/text note; block matching action+company+target across drafts unless explicit intentional-duplicate approval. | Repeat/different-draft and note-reuse tests. |
| Unsupported dates | Clear AI dates not supported by literal/recognized date phrasing and conversation-date anchor; surface review warning. User can enter a confirmed date. | Explicit, relative, vague and fabricated date probes. This is conservative, not general natural-language date understanding. |
| Suggestions are summaries | Distinct question+rationale+source schema, explicit task instructions; fact summaries fail validation instead of masquerading as suggestions. | Non-question rejection and corrective-retry tests; live usefulness pending. |
| Provider HTTP400 errors | Classify only safe error codes internally. One fallback to validated JSON-object mode for diagnosed schema-generation errors; one corrective attempt for invalid content. No repeated retries for bad credentials/model, no paid/model switch, no raw provider data leaked. | Transport-fixture tests for recovery, bounded retry, redaction and invalid model. Exact cause of historical provider400 remains unestablished; do not claim it was conclusively diagnosed. |
| Stale result/sample contact mismatch | Request identity suppresses stale suggestions after contact/history change; synthetic example uses the selected contact. | JS contract tests. |
| Manual tasks could falsely clear networking flags | Explicit manual-only source notes do not count as actual conversations or feed history retrieval. | Added rule/retrieval regression. |

## Preserving existing data

On first startup against a populated v1 database, the app makes a SQLite backup in prototype/data/backups/ before additive migration. Existing action IDs/text/dates/evidence/progress are retained. Old actions inherit source company/contact as migration defaults and are visibly labeled Legacy item; this is not a fresh AI inference that those targets are correct. Existing original draft source/evidence remains available. No existing notes/actions are deleted.

A backup **copy** of the current workspace was migrated for verification: 5 companies, 3 contacts, 5 notes, 9 drafts, 2 actions remained unchanged in count; existing action content remained identical. See migration_verification.json. The actual user's database is not migrated by this test; migration happens when the user restarts v2. Do not run the old and new server against the same DB while testing new writes. Stop the old process first.

## Observed checks

- 41 Python tests pass, including actual v1-shaped migration and new repair regressions. Provider fixtures are labeled tests, not live AI evidence.
- 9 isolated JavaScript DOM contract checks pass using the available Node REPL runtime. The user's shell has no Node installation; no Node dependency is needed to run the app. These are not browser rendering tests.
- 7 actual HTTP acceptance checks pass against a temporary database, with no credentials and no changes to user records.
- JavaScript parses successfully. Browser visual/click validation is still not claimed; prior Chrome control was not approved.

## Live AI validation still pending

The keyed server on 8766 was unavailable when checked during this implementation. An asynchronous request asked the student to restart in their existing key-configured terminal. No key was read/copied and no model outputs were fabricated. New schemas, waiting-thread recall, seven-action completeness, and suggestion quality must be evaluated after restart. The historical baseline showed the defects; deterministic tests alone do not prove live model remediation.

The updated test_live_server.py requires v2 and now runs eight synthetic extraction cases (including waiting-thread and seven-action analogues) plus with/without-history suggestions; it discards created drafts and does not approve actions. The actual student-provided Mark/query note remains a human input, separate from new synthetic analogues. The old audit_edge_cases.py runner is labeled historical and refuses to rerun against v2.

## User retest sequence

1. In the same key-configured terminal, stop the existing app with Control-C and run `python3 app.py --port 8766` from prototype/.
2. Reload the browser. All previously approved action rows should appear in Action tracker. Legacy labels identify inherited tags. Apply company/connection/status filters and Clear filters; switching capture contact should not filter rows.
3. Load a contact-specific synthetic example. Review the next-action/waiting items, correct target/company/status/date, then approve. Confirm rows appear in the table after reload.
4. Add a manual item or save a note without AI. Save review progress, reload, and resume it. Check duplicate warning and explicit new-contact consent.
5. Run live extraction/recommendation regression through the updated guide; report actual failures rather than treating the repair report as proof of live accuracy.

## Remaining deliberate limits

Local single-user app; no auth/deployment/external DB or outbound messages. No PDF parsing or general contact-management CRUD. Saved legacy targets may need manual checking; the UI does not yet offer full editing of every old record. Duplicate detection is normalized exact text/company/target, not semantic deduplication. Saved review progress survives reload; edits not yet saved can only trigger a navigation warning. Semantically poor questions may still end in a question mark; only live review can establish relevance. Date checks intentionally abstain on unrecognized phrasing. No new semester-suitability/efficacy claims and no final handover.

## Latest live regression checkpoint — 2026-11-02

The previously pending live run is now complete: 18 extraction scenarios and 3 suggestion checks returned validated results after quota-aware pacing. Seven-action completeness and waiting-thread capture were observed; suggestions now produce questions. Residual semantic/category/timing/leading-question issues are documented in [live_regression_results.md](live_regression_results.md) (under ai_generated/ for the project README). Earlier pending statements are historical. No final handover begun.
