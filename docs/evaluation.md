# Evaluation

## Repeatable checks

Run `python3 -m unittest discover -s tests -v` from the repo root. Python tests use temporary databases and mocked provider responses. With Node installed, run `node --test tests/test_ui.cjs` for isolated UI checks. GitHub Actions runs the Python suite.

Use [baseline cases](../data/evaluation_cases.json) and [edge cases](../data/outlier_cases.json) for synthetic examples. For browser checks, use a disposable local database and record the expected and observed behavior for each check.

- Confirm that the tracker initially shows all approved records. Apply and clear each filter. Change the capture contact and verify that the tracker filters stay as set.
- Save a pending review, reload, and resume it. Confirm that edits persist and only selected items appear after approval.
- Check source versus target contact, explicit contact creation, duplicate warnings, and note reuse.
- Confirm manual capture works without provider access and check the deadline and stale thresholds around their boundaries.
- Compare proposed actions to the note for actor, status, wording, and timing. Check whether preparation questions are grounded and useful.

## Historical prototype results

The recorded prototype run passed 41 Python tests, nine isolated JavaScript checks, and seven HTTP acceptance checks against a temporary database. The live run returned validated responses for eight baseline and ten edge-case extraction scenarios and three suggestion requests. The live sample was small, and full browser acceptance and peer usefulness ratings were unverified. The HTTP acceptance and live runners are now included; see [handover](../handover.md#test-and-diagnostic-tools) for usage and their different scopes. Live calls require explicit authorization and a disposable synthetic workspace.

Four observed cases remain useful for regression testing:

1. A third party's future promise was marked completed instead of conditional waiting.
2. A vague time commitment such as “next month” disappeared from the proposed wording.
3. An ambiguous intent to reconnect turned into a concrete scheduling task.
4. A suggested question assumed a prior benefit that the source did not establish.

## Issue #3 held-out check: uncertainty, actors and timing

Cases are in [held-out cases](../data/heldout_cases.json) (fictional; never used in a prompt). Proposals now carry `time_window` (vague timing exactly as written, shown under the tracker's Due / follow-up column) and `uncertainty` (one plain-language note shown in review and in the evidence details), and these are saved on approved actions. The model also returns an internal `actor` (you / someone else / unclear) that is checked and stored but not shown in the review card or tracker: the status (To do or Waiting for response) already tells the user who must act. Fixture and live results are recorded separately; a fixture pass does not show model quality.

**Fixture results** (hand-written stand-in replies through the real validation, review and approval code; `tests/test_heldout.py`, run 2026-11-29):

| Case | Expected | Observed (fixture) |
| --- | --- | --- |
| three-statuses | You send a summary (open); Maya's answer awaited (waiting); Maya's introduction only if her manager approves the budget (waiting, condition kept, not Done) | Matches. Condition kept in the uncertainty note and saved on approval |
| next-month-window | Open, actor you, window "next month", due date blank | Matches |
| ambiguous-reconnect | No proposal | Matches (no items) |
| unconfirmed-target | Open, window "this week", target left unlinked, no contact created | Matches; extraction alone created no action or contact |

Also checked: every quote is an exact excerpt of its note; an invented date is cleared; a timing phrase not found in the evidence is removed with a note; a possible future promise returned as completed is flagged and defaults to Waiting (still unselected) instead of Done; an unknown actor is rejected; drafts saved before these fields still load.

**Live model results** (OpenRouter, `openai/gpt-oss-20b` by default): the #3 evaluation is not run; a provider check on these notes is recorded below. To record them, use a disposable seed-only workspace with a configured key and explicit authorization: `py -3.12 test_live_server.py --port 8766 --cases data/heldout_cases.json`, then compare each observed proposal with the expected column and note misses and corrections here. Live behavior can vary between runs.

### OpenRouter live provider check for #8 (2026-12-01)

Single run by the project lead's privately configured OpenRouter key through `test_live_server.py --cases data/heldout_cases.json`: model `openai/gpt-oss-20b`, synthetic notes only, no drafts approved and the tracker unchanged. These are live model results, kept separate from the fixture results above. One run shows provider compatibility, not model quality; live output varies between runs. #3's own live evaluation is still to be recorded separately.

| Check | Observed (live) |
| --- | --- |
| Provider, mode | All six AI calls returned 200 in `strict_schema` mode on the first attempt (no JSON-mode fallback, no truncation, `complete` true). Extraction took 2 to 10 seconds. |
| three-statuses | Three proposals with the expected categories and actors (to do; waiting; waiting). The condition ("contingent on budget approval") appears in the action text and the evidence quote but the separate uncertainty note was left empty (partial match to the expected condition note). |
| next-month-window | One proposal, due date blank, timing "next month". Matches. |
| ambiguous-reconnect | No proposals. Matches. |
| unconfirmed-target | One proposal with timing "this week" and no scheduled date, but reworded as "find the name of the analytics team colleague" rather than "email the colleague". Evidence quote was exact. |
| Suggestions (with and without history) | Three questions each, every one ends in "?" with a rationale and a source quote. The one checked for grounding (headcount uncertainty) matched a seeded note. |
| Validation checks | Blank note, invalid date, oversized note, unknown contact and missing token were rejected (400, 400, 400, 404, 403). |

Not tested live: a very long note (truncation), a provider that cannot satisfy both routing settings, and an out-of-credits account (covered only by unit tests).

**Browser check without a key:** `py -3.12 tests/fixture_server.py` serves these four notes from recorded replies on a temporary database. It checks display, review and approval only.

**Windows note:** `with connect() as db` does not close SQLite connections, so on Windows the existing database tests error while deleting their temporary folder (unrelated to this issue; the assertions themselves pass when connections are collected first). `tests/test_heldout.py` forces collection; the older test files do not.

## Issue #5: tracker context, filtering and status

The tracker keeps company and target in separate columns and displays the source contact
and conversation date outside the expandable evidence. Company priority is shown as the
existing user-assigned value. The contact filter is labeled **Target connection**; search
also matches source contacts. Selecting an unlinked name excludes linked contacts with the
same name. Status save messages appear beside the tracker, explain when a changed item no
longer matches the filter, and report failed saves without displaying an unsaved status.

Rebased onto `main` at `8deebe7`, including PR #16's issue #4 UI changes. Both note/review
and tracker regressions are retained. Existing note/review/approval endpoints are used by the persistence regression.
No backend or database schema change is needed.

| Check | Result | Scope |
| --- | --- | --- |
| Python suite | Pass: 62 tests after rebase | Python 3.15.2; includes three approved synthetic actions across Northstar/Cedar, distinct source/target contacts, an unlinked target, and status persistence without changing custom priorities |
| Isolated UI contracts | Pass: 23 checks after rebase | Individual/combined filters, clear filters, capture independence, explicit source/target labels, same-name unlinked target, failed save recovery, and fresh JS context reload |
| Real-browser acceptance | Not tested | Chrome Computer Use access was previously denied; isolated DOM checks do not establish browser behavior |
| Integration with PR #16 | Pass (automated); browser not tested | Combined Python and UI regressions pass; manual acceptance remains pending |
| Python 3.12 | Not tested locally | Target interpreter unavailable on PATH; SQLite ResourceWarnings tracked in #13 remain |
| Live AI | Not tested | No live inference needed for this tracker change or performed |

### Manual browser acceptance before closing #5

Use a separate synthetic database. Through the note/review workflow, approve three
uniquely worded actions: Maya as source with Eli as target at Northstar; Maya as source
with Samira as target at Cedar; and Maya as source with an unlinked fictional target at
Northstar (leave contact creation unchecked). Record the existing company priorities.

1. Reload: all three actions should appear. Change the capture contact and confirm the
   tracker remains unfiltered. Inspect company, target, source/date, note and evidence.
2. Test company, target and status individually, then together. Include the unlinked
   target and a combination with no matches. Clear filters and verify all three return.
3. Change one action from To do to Waiting for response to Done. With a status filter
   applied, verify the disappearance explanation. Clear filters and reload: the action
   must remain Done, the full list must return, and company priorities must be unchanged.

Record browser, OS, commit and Pass/Fail/Not tested per step. Use the merged #4
workflow before claiming browser acceptance.

Codex implemented these changes and drafted this verification record under the project
author's direction. No human or browser acceptance is claimed.

## Next evaluation

Label a held-out set of synthetic notes for expected action, actor, status, and timing. Measure missed and unsupported actions and record how much correction each proposal needs. Compare conversation questions generated with and without history using the same cases and have peers rate relevance and source support. Record browser task results separately from provider and automated test results.

## Issue #4: save notes and resume review

Implementation decision: saved reviews appear below the capture controls for the selected
contact, with the note date and a text preview. Saved conversation notes have an **Open
note** button and, when contact/date/text match a pending draft, a **Resume saved review**
button. Reloading does not automatically open an unrelated draft. Tracker filters remain
independent. Opening a note cannot replace an active review, and replacing unsaved capture
or review edits requires confirmation. Reopened notes are copies in the capture form;
saving identical content reuses the existing note, while changed content saves a new note.

| Check | Result | Evidence / limits |
| --- | --- | --- |
| Save without AI, then read date/text/source after reinitialization | Pass (automated) | New issue #4 regression in `tests/test_repairs.py`; no live provider |
| Restore edited wording, distinct target, and deselected proposal | Pass (automated) | Python persistence regression and isolated UI contracts |
| Approve only the selected proposal, preserving source note and target | Pass (automated) | Exactly one action saved; original source note reused |
| Note reopening, contact-specific review links, unchanged tracker filters, unsaved capture protection | Pass (isolated UI) | Mock DOM; not browser rendering |
| Python regression suite | Pass | 61 tests on Python 3.15.2; target Python 3.12 unavailable on PATH; known SQLite ResourceWarnings remain (#13) |
| UI contracts | Pass | 15 checks using the available Node runtime; Node CLI unavailable on PATH |
| Existing HTTP acceptance checks | Pass | 7 checks against a separate temporary database, no inference |
| Real-browser issue #4 acceptance | Not tested | Computer Use access to Google Chrome was not approved; no browser validation claimed |
| Live model quality | Not tested | No live calls made |

Before closing #4, use a separate synthetic database and record browser/OS/commit and
Pass, Fail, or Not tested for each issue acceptance step: save a dated note without a
key, reload and open it; edit one of two fixture proposals and its target, deselect the
other, save review progress, reload and resume; approve the selected item and verify
exactly one tracker action with the edited values and distinct source/target. Include
returning to the contact and resuming from the matching history entry. Fixture outputs
test the workflow only, not model quality.

Codex implemented the UI changes and drafted this verification record under the project
author's direction. No human or browser acceptance is claimed.

## Issue #26: clear the previous linked target name

Switching Target connection from a linked contact to **Unlinked mention / company-level
item** now clears both the link and the copied name, and resets contact-creation consent.
The reviewer can still explicitly enter an unlinked name. Existing stored records are not
rewritten, because a saved unlinked name may have been intentional.

The new UI regression failed before the fix with the previous contact name remaining,
then passed after the fix. Verification: 63 Python tests and 25 isolated UI checks pass;
the persistence regression confirms the blank target survives review save/reopen and
approval without changing company/source or creating a contact. Tests used Python 3.15.2
and the available Node runtime. Python 3.12 and real-browser verification were not run
locally; known SQLite ResourceWarnings remain (#13). No live inference was used.

Browser check still required: follow issue #26's fixture-server steps, select Eli and then
the company-level option, verify the mention field is blank, approve, and confirm the
tracker shows Company-level / unresolved. Also verify an explicitly entered unlinked
mention remains displayed. Codex implemented the fix and drafted this verification note;
no human or browser acceptance is claimed.

## Issue #10: two-step note capture

The agreed button sketch and rationale are in [Decisions](decisions.md#issue-10-save-a-note-before-requesting-proposals).
The current note must be saved before requesting AI proposals. Saving alone never calls
AI or creates tracker actions. Editing the note/date/source requires another save.
Manual entry remains available without AI and still requires approval. Empty complete
extractions show **No follow-ups found**; incomplete results do not make that claim.

A related integration repair adds the missing `tracker-status` HTML element, which the
tracker status handler already used. Its absence could interrupt status changes in a
real browser despite the earlier mock-DOM tests passing. A real-HTML assertion now
covers its presence.

| Check | Result | Scope |
| --- | --- | --- |
| Python suite | Pass: 63 tests | Python 3.15.2; existing SQLite ResourceWarnings remain (#13) |
| Isolated UI checks | Pass: 34 checks | Save-before-AI, changed inputs, failed saves, AI failure, manual approval, selected-only approval, empty/incomplete extraction, new HTML labels and tracker status element |
| HTTP checks | Pass: 9 checks | Real local HTTP with synthetic DB and mocked AI; save/extract/approve reuses the source note, empty extraction adds no action |
| Python 3.12 locally | Not tested | Target interpreter unavailable on PATH |
| Real-browser acceptance | In progress: user-reported save/reopen pass | Screenshot A reviewed December 2, 2026; remaining steps pending. Agent browser access was denied; no bypass attempted |
| Live model | Not tested | No live inference or quota used |

### Browser steps before closing #10

Use a separate synthetic database; record browser, OS, commit, AI mode and Pass/Fail/Not
tested for each step. Use the fixture server and held-out notes for recorded responses.

1. **Pass (user-reported, fixture mode):** The user reports saving the exact three-statuses
   note for Maya, reloading, reopening it, and checking that the tracker remains empty.
   Screenshot A shows Maya Chen, December 2, 2026, matching note text in the form and
   saved history, disabled Save note, and available Suggest follow-ups with AI. The
   pre-save state and empty tracker are reported by the user but not visible in this image.
   Separate verification with AI entirely unconfigured remains pending; this server uses
   a placeholder configuration and simulated responses, with no live provider calls.
2. **Pass for save gating (user-reported):** The user explicitly marked the check for
   editing a reopened note's text or date and requiring another save before AI as Pass.
   The available AI button after saving is also visible in Screenshot A. Changing the
   source contact was covered automatically but has not been separately confirmed in
   the browser. Pre-approval tracker behavior is covered by the earlier user report.
3. **Pass for review restoration and selected-only approval (user report and screenshots):** The user confirmed
   save/close/reload/resume worked. Screenshots supplied December 2 at 12:16:23 and
   12:17:04 AM show the note-linked Resume saved review button and restored edited
   wording (including the user's test annotation), with the first proposal selected.
   The user explicitly confirmed the other proposals were unchecked before approving.
   Screenshot C (December 2, 12:18:31 AM) shows 'Showing 1 of 1 approved items · no filters',
   the edited wording, Northstar Labs priority 1, target Maya Chen, To do status, and source
   Maya Chen dated December 2. The unchecked proposals are absent from the full tracker.
   Source-note record reuse is covered by automated HTTP checks; this screenshot alone
   does not establish database record identity.
4. **Pass (screenshot and user confirmation):**
   Screenshot D supplied December 2 at 12:22:24 AM shows the Maya review in recorded
   fixture mode with **No follow-ups found**, **Add missed item manually**, and
   **Save & close review** visible. The preceding screenshot shows the saved
   ambiguous-reconnect note. The tracker is outside this image; its unchanged count
   was subsequently confirmed unchanged by the user, who also confirmed the close and
   manual-entry steps worked as expected.
5. **Pass (user-reported):** After the empty review, the user confirmed the instructed
   sequence worked as expected: Save & close review; tracker remains at one item; add
   `Manual browser test follow-up`; tracker remains at one before approval; approve,
   then tracker contains two items with the new item labeled Manually added. No screenshot
   was supplied for this sequence. No-AI behavior is additionally covered by automated
   checks; the user did not independently inspect network calls.
6. **Not tested:** Use **Try an example**; verify it fills the note without saving or
   calling AI and warns before replacing unsaved text. Check tracker filters/status
   updates still work, including the status-save message beside the tracker.

Codex implemented the agreed flow, ran the automated checks, and drafted this record.
The save/reopen result above is attributed to the user, not to agent-operated browser
verification. Screenshot A was supplied in chat (December 2, 2026, 12:08:03 AM). The six user-supplied
synthetic browser screenshots are preserved in `docs/evidence/issue-10/` for PR review. Tested working tree: feature/10-note-capture-flow on c93fa0f
plus uncommitted changes. Browser and OS versions have not yet been supplied. Remaining
browser steps are not claimed as passed.

User follow-up: "I think all is working as expected." Recorded as positive overall
feedback, not separate confirmation of every remaining check. Example replacement,
filter clearing, and status persistence after browser reload are not individually
confirmed yet. Browser and macOS versions remain unspecified.

## Issue #24: frontend readability refactor

December 2, 2026, branch `refactor/24-readable-frontend`, based on `a1414d5`.
The existing `static/app.js` and `static/style.css` entry points are retained.
Compressed code is expanded into indented blocks with comments separating capture,
saved notes, tracker, review, topic suggestions, and event handling. Styles are
separated into readable rules and sections without changing cascade order.
No framework, build step, dependency, or feature was added.

| Check | Result | Evidence / scope |
| --- | --- | --- |
| JavaScript equivalence | Pass | Acorn syntax trees match before/after, ignoring source positions and literal spelling; comments are excluded |
| CSS equivalence | Pass | Ordered non-whitespace tokens, including quoted strings, match before/after after excluding comments; formatting preserves selector spacing and declaration order |
| Python suite | Pass: 63 tests | `python3 -m unittest discover -s tests -v`, Python 3.15.2; existing SQLite ResourceWarnings remain |
| UI contracts | Pass: 34 checks | Unchanged `tests/test_ui.cjs`, executed through Node REPL; mocked DOM, not browser rendering |
| HTTP acceptance | Pass: 9 checks | Unchanged `python3 http_acceptance.py`; isolated loopback server, synthetic DB, mocked AI |
| Fresh-database browser acceptance | Not tested | Follow the steps below on this refactor; earlier issue #10 screenshots predate this change |

### Browser acceptance for #24

Use a newly started fixture-server instance with an empty approved tracker, on a
free loopback port. Record browser/OS, tested commit or working tree, and fixture
mode. The fixture server uses recorded responses, not live inference.

| Step | Expected result | Result |
| --- | --- | --- |
| Capture | Select Maya, choose a date, paste the exact three-statuses note from `data/heldout_cases.json`; save, reload and reopen. Date/text survive, AI becomes available only after saving, tracker stays empty. | Not tested |
| Review | Request follow-ups; edit one proposal, deselect the others, save/close, reload and resume. Edits and selections survive; no action exists before approval. | Not tested |
| Approval | Approve selected and save. Exactly the selected edited action appears with company, target and source note intact; reload preserves it. | Not tested |
| Filters | Filter by company, connection, status and text; try a nonmatching search, then clear filters. Matching rows appear, nonmatching rows disappear, clearing restores all approved rows. | Not tested |

Before merging, coordinate this broad formatting diff with teammates working on
the same frontend files, as required by #24. No teammate notification has been sent
as part of this implementation. Keep #23 guidance changes separate.

Drafted with assistance from Codex (OpenAI), under the direction of the project author.


## Issue #23: first-use guidance and company reminders

December 2, 2026. Branch `feature/23-in-app-guidance`, based on main `177e0aa`
(PR #33 merged). The workspace now explains save → suggest/manual entry → review
→ approve → track. Empty notes, reviews, suggestions and tracker states explain
what to do next. Company reminders use plain-language labels and reasons, with
explicit explanations of the deadline and conversation-gap conditions. The
thresholds, defaults, approval flow and filtering behavior are unchanged. README
“How to use the Hub” matches the new labels. Settings are page-local, not stored.

| Check | Result | Scope |
| --- | --- | --- |
| Python suite | Pass: 63 tests | `python3 -m unittest discover -s tests -v`, Python 3.15.2; existing SQLite ResourceWarnings remain |
| UI contracts | Pass: 34 checks | Existing `tests/test_ui.cjs` through Node REPL; mocked DOM, not browser rendering |
| HTTP acceptance | Pass: 9 checks | Existing `python3 http_acceptance.py`; synthetic temporary database and mocked AI |
| Reminder conditions | Pass: 864 combinations | Priorities 1–3, absent/past/current/future deadlines, absent/recent/old conversations, thresholds 1/14/30/365; number of reminders matches unchanged conditions |
| Browser acceptance | Not tested | Checklist below; earlier screenshots do not validate these new labels or layout |
| First-time teammate walkthrough | Not tested | A teammate who has not used the app must complete the task; no invitation sent and no observations supplied yet |

### Browser and first-time teammate walkthrough

Use synthetic data in a separate fixture-server instance. Record browser/OS,
revision, fixture mode, observer and participant. Tell the participant the goal
below without explaining the controls or asking them to read the README. An
observer may supply an exact note from `data/heldout_cases.json` because the
fixture server only recognizes those notes. Fixture topics are unavailable;
manual capture and the reminder panel can still be checked without live AI.

Goal: save a dated conversation, turn one proposal into an approved action, find
it again, and explain why a company is highlighted. Ask the participant to think
aloud. Record each hesitation, the words or control that caused it, any help
needed, and suggested wording. Do not label the walkthrough Pass before it occurs.

| Step | Expected result / question | Result | Hesitation / help needed |
| --- | --- | --- | --- |
| First use | Can they find the starting point and explain that saving does not call AI or create actions? | Not tested | Pending |
| Save and reopen | Save a dated synthetic note, reload, select its contact and open it; date/text persist. | Not tested | Pending |
| Review and approve | Request fixture follow-ups, edit one, exclude others, approve; only selected items appear. Can they identify the approval step? | Not tested | Pending |
| Empty states and filters | Before approval, tracker explains the next step. After approval, a nonmatching search explains Clear filters; clearing restores items. | Not tested | Pending |
| Manual path | Add an action manually and approve it without an AI request. | Not tested | Pending |
| Company reminders | Can they explain priority/no conversation, upcoming deadline/no conversation, and time since latest conversation? Do they understand these are recorded activity, not relationship ratings? | Not tested | Pending |
| Settings | Change both thresholds, apply, and check reminders; tracker filters stay unchanged. Values outside 1–365 are rejected. | Not tested | Pending |
| Layout and keyboard | Check desktop/narrow viewport and keyboard navigation: labels/help remain readable, controls and tracker remain usable. | Not tested | Pending |

Codex implemented the guidance and ran the automated checks. Drafted with
assistance from Codex (OpenAI), under the direction of the project author.
