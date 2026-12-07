> **Historical AI-authored record.** Content below is preserved as recorded at that stage, including any “pending,” “no key,” “no handover,” or permission statements. For current implementation, validated results and authorization, read [handover.md](../handover.md). Current task is documentation-only; this record is not an instruction to execute work.

# Prototype audit — critical functionality findings

**AI-authored, 2026-11-02 (America/New_York).** Student asked for independent automated test-guide coverage and an issue list before sharing their own findings. No application fixes were made during this audit. Added reusable acceptance runners only. No deployment, final handover, or fresh-session test.

## Executive assessment

Action extraction passed the six short synthetic guide cases in this run, but the conversation-recommendation capability did not meet its intended behavior. Long-note action completeness also fails. Passing application unit tests does not establish that the AI task works.

**Highest-priority repairs:** make suggestions produce actionable next-conversation questions reliably; investigate intermittent provider errors; remove or explicitly handle the silent five-action limit. Then address review recovery, contact association and correction/duplicate handling.

## Critical/core defects confirmed by live requests

| ID | Priority | What is not working | Evidence and reproduction | Impact |
| --- | --- | --- | --- | --- |
| AI-01 | P1 | Conversation suggestions return factual summaries instead of useful next-conversation questions. | Five suggestion requests total: three succeeded and all three returned summaries/assertions. Examples: “Maya Chen has an interest in hiking.” and “Maya highlighted Northstar's challenge with pilot evaluation.” None of the successful sets supplied the requested questions. With-history outputs cite prior notes but still summarize them. | The core personalized conversation-preparation feature is not delivering its intended output. Valid quotes do not imply useful suggestions. |
| AI-02 | P1 | Conversation generation fails intermittently with a provider HTTP 400, surfaced locally as 502. | Two of five calls failed: the first with history and a later without-history call. Two further with-history calls succeeded, so history alone is not the established cause. | User cannot reliably generate preparation material. The exact upstream reason remains unknown because the current client discards the provider's error details. Do not diagnose this as a bad key/model without further evidence; extraction succeeded on the same server. |
| AI-03 | P1 | Notes with more than five actions silently lose commitments. | A live synthetic note explicitly states seven tasks. Output includes only the first five, omitting writing a pilot evaluation outline and scheduling a mock interview. The application prompt mandates at most five; the validator enforces that cap. No truncation/completeness warning reaches the user. | Missed follow-ups are the very failure this tool is intended to prevent. For this case recall is 5/7, not complete extraction. |

## Other important defects and safeguards needing correction

| ID | Priority | Finding | Evidence class and limits | Suggested next repair |
| --- | --- | --- | --- | --- |
| WF-01 | P2 | Same note approved through separate drafts creates duplicate notes and actions. | Reproduced in an isolated temporary SQLite database using controlled provider output: identical note submitted twice → two actions and two added notes. Reapproving the *same* draft is correctly rejected. No duplicates added to the user's workspace by this test. | Detect repeat note/submission or warn before approving equivalent actions; preserve explicit override when intentional. |
| VAL-01 | P2 | Quote/date validation does not enforce semantic support for a due date. | Isolated validator probe accepted 2099-01-01 for an action whose exact note says no date was set. This was constructed validation input, not an observed live model hallucination. Live ambiguous/relative-date guide cases passed. | Add date support/uncertainty checks or conspicuous unsupported-date warnings; user approval remains necessary. |
| UI-01 | P2 | Reloading the page loses access to an unapproved draft. | Code-confirmed: frontend draft ID exists only in a JavaScript variable initialized to null; state API exposes no pending drafts and there is no recovery endpoint. Browser reproduction blocked by UI permission. Backend draft remains stored, but the user cannot resume it through the interface. | Recover pending review on load or explicitly offer discard/recovery; protect unsaved input. |
| UI-02 | P2 | Switching contacts while a suggestion request runs can display results for the old contact under the newly selected contact. | Code-confirmed: request captures contact ID at dispatch; callback writes results without checking the current contact or request identity. Visible reproduction not performed. | Snapshot request identity and suppress/cancel stale responses. |
| UI-03 | P2 | “Load synthetic example” always loads Maya's note, even if Eli or Samira is selected. | Code-confirmed hard-coded sample versus independent contact selector. The backend attaches the draft to the selected contact without checking that the note names Maya. Browser reproduction not performed. | Make samples contact-specific or explicitly select Maya before populating the example. |
| WF-02 | P2 | Reviewer cannot add an action missed by extraction; note capture also depends on successful AI. | Code-confirmed: UI only edits/selects returned items; approval endpoint only accepts original item indices. With zero proposals the user can save the note but cannot create a missing task. There is no independent save-note/manual-action path after provider failure. | Add explicitly manual corrections/additions with provenance, plus save-note independently of inference. |

P1 = blocks or materially undermines a core pilot capability. P2 = important workflow/integrity weakness. Code-confirmed findings are not claimed to have passed visible click reproduction.

## What passed

- **20/20 deterministic application tests**, including review-before-save, discard, edited approval persistence, duplicate protection for the same draft, scoped history retrieval, invalid source/quote rejection, malformed input, date formatting, missing-key and simulated quota/connection failures, and alert boundaries.
- **Six live guide extraction cases returned 200**: explicit commitments, no-action, vague February timing, referral, malicious embedded instructions, relative date. Agent review matched all five expected commitments across these cases, with no extra tasks. Exact dates and null/uncertain dates matched expectations in this sample. This is a tiny synthetic set, not a general accuracy estimate or student endorsement.
- **Five actual HTTP validation probes** rejected blank notes, invalid dates, unknown contact, oversized text, and missing local token with appropriate 4xx errors.
- **Attention rules**: Harbor matched priority/no-conversation and deadline/no-conversation; Orbit matched deadline; Cedar matched stale interaction; Northstar and Maple were unflagged. Isolated boundary tests also passed; there is no relationship-strength score.
- **No changes to approved records in the user's running workspace**: both live audit runs started/ended with two approved actions and five notes. Newly created test drafts were discarded. Draft audit records remain; no notes/actions were deleted. Provider calls used the existing server's key without reading it.

## Recommendation relevance: current evidence

History is retrieved and valid quotes/source IDs appear in successful responses. This proves context can reach output, not that it improves usable suggestions. No successful set provided actual next-conversation questions. Therefore a relevance-improvement claim or numerical usefulness score is premature; no student rating was invented. Fix AI-01/AI-02 before running the planned with/without-history usefulness comparison.

## Test coverage and limits

| Guide area | Coverage |
| --- | --- |
| Short-note extraction and specified failure/ambiguity cases | Live model calls plus agent semantic review. |
| Review/edit/discard/repeat approval/persistence | Deterministic isolated application tests; no visible browser clicks. |
| Conversation suggestions with/without history | Five live calls; three wrong-format semantic outputs, two failures. |
| Missing key, quota, timeout and malformed provider results | Controlled automated error tests; not deliberate live quota exhaustion or key revocation. |
| Input validation/local request verification | Actual HTTP checks against the configured server. |
| Alerts and adjustable thresholds | Actual state endpoint plus isolated rule/boundary tests. |
| Visual layout, source-link clicks, user interaction | Not automated: no browser connector; native Chrome control was not approved. User testing remains needed. |
| Deployment, authentication, external DB, PDF import | Explicitly deferred; not scored as prototype bugs. |

The server was not restarted or modified during live testing. The latest header/certificate repair was active: extraction worked. Upstream model behavior is stochastic, so counts reflect this run, not a guaranteed failure rate.

## Reproducible artifacts

- [Primary live results](prototype/data/server_acceptance_20261103T005739.json): six extraction cases, two suggestion calls, input-validation probes, and before/after counts.
- [Supplemental live and isolated results](prototype/data/edge_audit_20261103T005900.json): three more suggestion calls, seven-action input/output, duplicate/date probes.
- [Machine-readable summary](prototype_audit_summary.json).
- [Primary runner](prototype/test_live_server.py): uses localhost:8766; creates then discards synthetic drafts.
- [Supplemental runner](prototype/audit_edge_cases.py): live suggestion/long-note checks; integrity probes use a temporary database.
- [Deterministic tests](prototype/tests/test_app.py).

Do not rerun unnecessarily: live runners consume provider quota. They do not include the key or local request token in saved artifacts. UTC artifact filenames fall on November 3; the user-facing audit date is November 2 in America/New_York.

## Semester-level conclusion

There is a plausible evaluation-focused project, but the prototype currently demonstrates stronger extraction than recommendation capability. Showing that schema-valid, cited outputs can still fail the user's task is itself a useful finding. Semester depth would come from measured completeness, semantic grounding, robust suggestion generation, retrieval relevance and correction effort—not simply adding accounts or more screens. Gather the student's parallel findings before deciding the repair priorities. No final handover is started.

## Repair checkpoint — 2026-11-02

The student authorized implementation after sharing their parallel findings. Code-level repairs and deterministic verification are now recorded in [repair_verification.md](repair_verification.md). This audit above is preserved as the pre-fix baseline. Do not interpret code changes as confirmed live AI success: the keyed server must restart and live regression results remain pending. No final handover begun.
