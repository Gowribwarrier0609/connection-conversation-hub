> **Historical AI-authored record.** Content below is preserved as recorded at that stage, including any “pending,” “no key,” “no handover,” or permission statements. For current implementation, validated results and authorization, read [handover.md](../handover.md). Current task is documentation-only; this record is not an instruction to execute work.

# Combined repair recommendation — AI-authored

2026-11-02. Based on the independent audit and the student's separate test findings. **Recommendation only: no application change made in this turn.** Original student feedback: ../human_inputs/interview_responses.md. Existing evidence: prototype_critical_issues.md.

## Diagnosis

The first prototype exposes company attention plus action cards, not the company/contact-linked action tracker the student needs. Backend approved actions exist, but carry the conversation contact indirectly through a draft, not a separately reviewable target connection/company association. Extracted candidates intentionally require approval before writes. It is not known whether the student's missing-action observation occurred before or after approval; do not attribute the symptom to user error or claim a confirmed saving failure. Independently test approval → persisted action row → visible tracker row, including after reload and with no filters.

The student's second note contains both an outbound task and an already-asked question. “Have asked her one query” is not a new instruction to ask the same question again. It is evidence of an outstanding thread if still unanswered. Recommend proposing a Waiting for response item for user confirmation rather than dropping it or inventing a new deadline. “Her” must remain the current conversation contact or unresolved if unclear; do not invent an identity or assume Mark and the speaker's current connection are the same person.

## Repair 1 — Make approved records usable in one tracker

- Default to all approved actions/threads across all companies and connections. No contact selection required to browse the tracker. Contact selection in the capture/preparation panel must not implicitly filter the tracker.
- Columns: action/thread; company; target connection; status (To do / Waiting for response / Done); due date or optional follow-up date; source conversation. Review state (Pending approval / Approved) is distinct from action progress.
- Explicit company and target-contact fields on action records, plus source conversation/contact. The target can differ from the person who supplied the referral. Validate associations and make them editable before approval. Company-level application tasks may have no target connection.
- Allow an unresolved/new target, such as Mark, to remain a proposed mention until the user explicitly approves linking/creating the contact. Do not silently create contacts, invent the company, or mislabel the task with the source contact.
- Add optional company, connection, status and text filters plus Clear filters. Show result counts/active filters and keep all items visible initially. Company attention remains a separate summary derived from the same data; company selection can explicitly apply the company filter.
- Approval must insert into this tracker and preserve edited fields across reloads. No automatic writes from extraction. Draft recovery and a clear success indicator reduce confusion about what has actually been saved.

This needs a small local SQLite schema migration that preserves existing notes/actions, not an auth/deployment rebuild. Existing records can initially inherit their source contact/company as explicit migration defaults, flagged for review where target identity is uncertain.

## Repair 2 — Extract commitments and unresolved threads without inventing tasks

Use structured categories: Next action, Waiting for response, and Already completed/context. Only the first two can be proposed as tracker items; completed/background information remains in the note. Capture text, category/status, company/target mention, supporting quote, optional due/follow-up date, and uncertainty. The user can change the category during review.

For the student's example, recommend these candidate rows (not approved facts):

| Candidate | Connection | Proposed status | Date |
| --- | --- | --- | --- |
| Connect with Mark about a potential strategy & planning opening | Mark — identity/company link needs confirmation | To do | Unspecified |
| Await response about teams at the intersection of AI and impact | Person referred to as “her” — resolve from selected conversation or ask in review | Waiting for response, if still unanswered | Unspecified |

Do not assume that the question is unanswered or generate a follow-up time without review. If the user has already received the answer, treat it as completed context instead.

Remove the five-item cap that caused verified action loss. Retain a practical request/output limit, but expose any incomplete/truncated response and ask the user to split/retry rather than silently drop items. Review should show coverage of meaningful note segments; add another model pass only if testing demonstrates it is necessary. Allow manual Add item and independent Save note so model omissions/outages cannot block capture. Preserve manual-versus-AI provenance.

Keep evidence checking and improve date uncertainty checks; an exact quote only validates attribution, not that a date/action follows semantically. Use the seven-action synthetic case, no-action/mixed-actor cases and a synthetic analogue of the student's waiting-question pattern as regression inputs. Their actual note remains human feedback, not relabeled synthetic data.

## Repair 3 — Make conversation preparation task-correct and dependable

Use a suggestion-specific schema: question, why useful, supporting source IDs/quotes, optionally unresolved context. Do not reuse the generic extraction-style text field without task-specific checks. Successful output should be an actionable next-conversation question, not a profile fact. Show why it connects to past context; avoid unsupported roles, promises or hiring claims.

Inspect safe structured provider error codes for the observed intermittent HTTP400 before deciding the fix. Do not log keys/notes/full upstream responses or assume the root cause. Validate model/schema compatibility and distinguish schema-generation failure from credentials/quota errors. Permit at most a bounded corrective retry for a diagnosed recoverable generation error; do not repeatedly retry an invalid request. If a different supported model or response mode is needed, compare on the same fixtures rather than silently claim equivalence.

Carry request identity through async UI callbacks so old-contact results cannot appear under a new contact. Make samples contact-specific. Persist suggestion context/model metadata for evaluation if useful; do not add messaging/integrations.

## Integrity work included with these repairs

- Recover pending drafts after reload; warn on unsaved input.
- Detect repeated note submissions and likely duplicate actions across distinct drafts; warn and allow a deliberate override. Keep existing same-draft repeat-approval protection.
- Keep note capture/manual task entry usable during provider failure, and keep approval atomic.
- Improve date warnings and association checks without claiming perfect semantic validation.

## Acceptance checks before calling repairs successful

1. Approval produces correctly company/contact-tagged tracker rows; reload preserves them. Before approval, candidates remain separate.
2. Tracker initially shows every approved item; company/connection/status filters and Clear filters work independently of capture-panel selection.
3. Explicit next steps and unresolved queries are proposed separately, with no repeated already-completed task or invented person/date.
4. Seven explicit commitments all appear, or the app clearly states extraction is incomplete; manual correction is possible.
5. Saved pending review can be resumed; repeated submissions do not silently multiply tasks; existing user records survive migration.
6. Live preparation returns useful, evidence-supported questions across repeated runs; diagnosed provider failures are handled honestly. Compare with/without history after task format is correct.

Automated deterministic tests verify writes/filtering/migration/approval. Live model tests verify completeness, unsupported items/dates, question usefulness and error frequency. Student feedback remains separate from agent semantic ratings. No promises of perfect extraction or general recommendation quality.

## Recommended sequence and boundary

First repair action data/review/tracker together, then extraction/thread coverage against the new representation, then suggestion format/provider reliability; include integrity fixes with their related workflow. All three are core repairs, not optional feature expansion. Keep Python/SQLite/local UI, preserve broader proposal and raw evidence, and defer deployment/auth/external DB/final handover. Obtain student agreement on this combined approach before changing the baseline.
