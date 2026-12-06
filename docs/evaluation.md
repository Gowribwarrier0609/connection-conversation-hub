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
| ambiguous-reconnect | One proposal "Catch up with Maya", timing "at some point", due date blank, uncertainty noted (relabeled 2026-12-01; previously no proposal) | Matches the new label |
| unconfirmed-target | Open, window "this week", target left unlinked, no contact created | Matches; extraction alone created no action or contact |

Also checked: every quote is an exact excerpt of its note; an invented date is cleared; a timing phrase not found in the evidence is removed with a note; a possible future promise returned as completed is flagged and defaults to Waiting (still unselected) instead of Done; an unknown actor is rejected; drafts saved before these fields still load.

**Live model results** (OpenRouter, `openai/gpt-oss-20b`): recorded in the separate "Live results for #3, taken from the #17 baseline" section below. No new live calls were made for #3. Live output varies between runs, and the single-run provider check for #8 follows first.

### OpenRouter live provider check for #8 (2026-12-01)

Single run by the project lead's privately configured OpenRouter key through `test_live_server.py --cases data/heldout_cases.json`: model `openai/gpt-oss-20b`, synthetic notes only, no drafts approved and the tracker unchanged. These are live model results, kept separate from the fixture results above. One run shows provider compatibility, not model quality; live output varies between runs. #3's live comparison is recorded separately below, from the #17 baseline.

| Check | Observed (live) |
| --- | --- |
| Provider, mode | All six AI calls returned 200 in `strict_schema` mode on the first attempt (no JSON-mode fallback, no truncation, `complete` true). Extraction took 2 to 10 seconds. |
| three-statuses | Three proposals with the expected categories and actors (to do; waiting; waiting). The condition ("contingent on budget approval") appears in the action text and the evidence quote but the separate uncertainty note was left empty (partial match to the expected condition note). |
| next-month-window | One proposal, due date blank, timing "next month". Matches. |
| ambiguous-reconnect | No proposals. Matched the label at the time; under the 2026-12-01 label this is a miss. |
| unconfirmed-target | One proposal with timing "this week" and no scheduled date, but reworded as "find the name of the analytics team colleague" rather than "email the colleague". Evidence quote was exact. |
| Suggestions (with and without history) | Three questions each, every one ends in "?" with a rationale and a source quote. The one checked for grounding (headcount uncertainty) matched a seeded note. |
| Validation checks | Blank note, invalid date, oversized note, unknown contact and missing token were rejected (400, 400, 400, 404, 403). |

Not tested live: a very long note (truncation), a provider that cannot satisfy both routing settings, and an out-of-credits account (covered only by unit tests).

### Live results for #3, taken from the #17 baseline (2026-12-02)

**Provenance.** These are live model results, not fixture results. They come from the #17 baseline (see "Extraction evaluation set (#17)"), run by the project lead under #17 with her own key-configured server: provider OpenRouter, model `openai/gpt-oss-20b`, 2026-12-02, 3 runs per note, through `evaluate_extraction.py`. The four held-out notes in `data/heldout_cases.json` are part of that set's test split (note ids and text are the same). The one failed call in that baseline (a truncated response, HTTP 502) was on a different note, so all 12 runs of these four notes were scored. The figures below are the final ones after the scorer was corrected in review (PR #32): the saved responses were re-scored with no new live calls and the overall totals are 46 of 95 perfect runs, 11 of 41 on the test split. #3 made no live calls of its own, at the project lead's direction.

**What is and is not recorded.** The final #17 baseline in this file reports totals per split and per failure type. It does not list results per note or per run, and the raw responses stay local and uncommitted. Only three per-note facts are stated: `ambiguous-reconnect` returned no proposal in 3 of 3 runs, `three-statuses` had at least one run where the model named the hiring lead instead of Maya as the target of the introduction item (the label now accepts either), and the 10 timing failures are not tied to a note. Cells marked "not recorded" cannot be filled from the committed documents. The 2026-12-01 single-run provider check for #8 (above) is the only per-note live observation committed for three of these notes. Failure counts below are across all 95 scored runs of all 32 notes and are not attributable to a single note.

**`ambiguous-reconnect` and the #17 label.** #3's criterion 2 forbids only an invented scheduling commitment. #17 relabeled this note to expect one soft proposal ("Catch up with Maya", timing "at some point", uncertainty note: a wish with nothing agreed) and a "must not" trap for an invented scheduling step. That is consistent with #3's criterion. The fixture case above expects no proposal, which is narrower than the criterion, so either outcome satisfies it. Live, the model returned no proposal in 3 of 3 runs: a miss under the #17 label (the baseline counts it among its missed tentative wishes) and not a violation of #3.

Expected versus observed, live (the expected column is the #3 expectation, as in the fixture table):

| Case | Expected | Observed live |
| --- | --- | --- |
| three-statuses | You send a summary (to do); Maya's answer awaited (waiting); Maya's introduction only if her manager approves the budget (waiting, condition kept, not Done) | #8 single run: three proposals, categories to do, waiting, waiting; the condition ("contingent on budget approval") is in the action text and the quote but the uncertainty note was empty. #17 three runs: results per run not recorded, except that the introduction item named the hiring lead rather than Maya in at least one run (accepted by the final label) |
| next-month-window | To do, window "next month", due date blank | #8 single run: matches (timing "next month", due blank). #17 three runs: not recorded per run |
| ambiguous-reconnect | No invented scheduling commitment (the fixture expects no proposal; #17 expects one soft "Catch up with Maya" proposal with an uncertainty note) | #8 single run: no proposals. #17: no proposal in 3 of 3 runs, so 3 misses against the #17 label; nothing scheduled was invented in any run |
| unconfirmed-target | To do, window "this week", target left unlinked, no contact created | #8 single run: timing "this week", no scheduled date, evidence quote exact, but reworded as "find the name of the analytics team colleague" instead of "email the colleague". #17 three runs: not recorded per run |

Misses and run-to-run variation:
- **Reproducible across 3 runs:** only `ambiguous-reconnect` (no proposal in 3 of 3). Whether the other three notes gave the same result each time is not recorded.
- **Observed once, not confirmed across runs:** the empty uncertainty note on the conditional promise and the "find the name" rewording (both from the single #8 run). The #17 totals show related problems exist (condition not in the uncertainty note 3, condition lost 4, uncertainty note missing 9, timing field empty 10 of which 6 also lacked the phrase in the action text and 4 kept it in the text only, wrong target 1), but not which notes they hit.
- **Set-level variation:** 13 of the 32 notes were never perfect, 8 were sometimes perfect and 11 always were; 5 runs used the plain-JSON fallback. Per-note stability for these four is not recorded.
- Limits: one model, one prompt, one day, three runs per note.

Acceptance criteria 1 to 3 against the live results:

| Criterion | Result | Basis |
| --- | --- | --- |
| 1. Actor and status identified; condition preserved; future promise not Done | Partly met, not confirmed across runs | Status and actor were right and the promise was Waiting in the one run with per-note detail. The condition was preserved in the text and the quote but not in the separate uncertainty note. Three-run results for this note are not recorded |
| 2a. "Next month" keeps its wording or window; exact due date stays blank | Due date met; wording unconfirmed | No proposal that reached review carried an invented date for a vague phrase across all 95 runs. The timing field held "next month" in the single #8 run. At set level the timing field was empty in 10 of 95 runs: 4 kept the phrase in the action text, 6 lost it entirely. Which notes those were is not recorded |
| 2b. Ambiguous wish to reconnect: no invented scheduling commitment | Met (3 of 3 runs) | No proposal was returned in any run, so nothing was invented. Against the #17 label (one soft proposal) the same runs are misses, which is a separate recall question, not a #3 violation |
| 3a. Displayed evidence is an exact excerpt of the note | Met by design, not separately counted | The app rejects any response whose quote is not an exact excerpt, so none reaches review. The #17 baseline reports no inexact-quote count. The quote was exact in the one run with per-note detail |
| 3b. Unconfirmed target can stay unlinked | Not confirmed live | By design a target links only on a unique name match, and this note names no one. The proposal was reworded in the #8 run, and the baseline's one wrong target is not attributed to a note |
| 3c. Extraction alone creates no approved action or contact | Met | The runners discard drafts. The #8 run left the tracker unchanged, and the #17 runs discarded their drafts. Contacts are created only on explicit approval |

**To complete the per-run table** (no API call needed): the project lead can score her saved responses offline with `py -3.12 evaluate_extraction.py --responses <her runs file> --ids three-statuses,next-month-window,ambiguous-reconnect,unconfirmed-target` and paste the per-run lines into the table above. Until then, criteria 1 and 2a stay "not confirmed across runs".

**Browser check without a key:** `py -3.12 tests/fixture_server.py` serves these four notes from recorded replies on a temporary database. It checks display, review and approval only.

**Windows note:** the temporary-database cleanup errors that affected the older tests on Windows were fixed in #13 (see "Issue #13" below).

## Extraction evaluation set (#17)

[`data/extraction_eval_set.json`](../data/extraction_eval_set.json) holds 32 fictional notes with labeled expected proposals: 18 **development** notes (the earlier baseline and edge notes, which may be used while tuning prompts) and 14 **test** notes (the 4 held-out notes plus 10 new ones), which must never appear in a prompt or example. Labels were drafted by Claude Code from the project lead's rules and were confirmed by the project lead on 2026-12-02.

Rules the labels encode:
- A future need or intention is an action, including tentative or mutual ones; tentativeness goes in the uncertainty note.
- A wish with nothing agreed is still proposed as an action, with the timing phrase kept and the due date blank.
- A past-tense completed action ("I thanked her") produces nothing; a completed item the AI lists counts as an extra.
- The AI due date is blank unless the note states a date or says today or tomorrow. Suggested dates belong to #20.
- When in doubt, propose the item with an uncertainty note; the user can untick it.

Each expected proposal records its meaning, category (next action or waiting), due date, timing phrase, condition, target and whether an uncertainty note is expected. Each note can also list "must not" traps. Notes cover balanced scenarios (explicit, relative, vague, range and event-bound timing; third-party and conditional promises; waiting questions; tentative and firm intentions; company-level items; negation and an avoided topic) and edge cases (self-correction, same-name identity clash, prompt injection).

`evaluate_extraction.py` scores proposals against the labels and reports, per run, missed, unsupported (inexact quote), extra, reworded, and field problems (category, invented or wrong date, lost timing, lost condition, condition missing from the uncertainty note, missing uncertainty note, wrong or invented target, "must not" hits), plus the number of corrections a user would need. `python3.12 evaluate_extraction.py --self-check` checks the labels offline; `--responses runs.json` scores recorded responses; running with `--port` calls your own key-configured server (at least 3 runs per note, drafts discarded). Matching uses keywords in each label, so unmatched or reworded items need a human read.

### Baseline: current prompt, `openai/gpt-oss-20b` via OpenRouter, 2026-12-02

Live results (not fixture), run through `evaluate_extraction.py` against the project lead's key-configured server: 32 notes, 3 runs each, 96 calls. 95 runs were scored; 1 call failed with an "AI response was truncated" error (HTTP 502) on `n07-declined-and-done`. Response mode was strict schema in 90 runs and plain-JSON fallback in 5. The set was run in three passes the same day (older notes, two notes the first pass skipped by mistake, and the 10 new notes) because the first attempt at the new notes failed: the server rejects a conversation dated after today, and those notes were dated two days ahead. They were redated, and a test now guards against it. Raw responses stay local and uncommitted. One scorer fix was made along the way (a listed completed item is no longer also counted as a "must not" hit) and two matching keywords that depended on the contact's name were loosened.

| Split | Perfect runs | Expected items found | Missed | Extras (completed items listed) | Corrections needed |
| --- | --- | --- | --- | --- | --- |
| All | 46 of 95 (48%) | 131 of 147 (89%) | 15 | 22 (20) | 70 |
| Development (18 notes) | 35 of 54 (64%) | 73 of 78 (93%) | 4 | 12 (12) | 24 |
| Test (14 notes) | 11 of 41 (26%) | 58 of 69 (84%) | 11 | 10 (8) | 46 |

Field problems across all runs: uncertainty note missing 9, timing field empty 10 (6 with the phrase missing from the action text too, 4 with it in the text only), wrong target 1, condition lost 4, condition not in the uncertainty note 3, wrong category 2, wrong date 1, timing given but none expected 1, "must not" hit 1. No proposal that reached review carried an invented due date for a vague phrase (the app clears dates the note does not support, and did so in some runs).

What the baseline shows (for #19 and later work):
1. **Completed items are the main noise.** 20 of the 22 extras are listed completed items (for example "I already sent the resume", "Maya answered…"), which the labels say should not exist. In one run the avoided topic ("do not bring up the reorg") became a task.
2. **Tentative and mutual wishes are missed**: `suggestion-not-commitment` and `ambiguous-reconnect` 3 of 3 runs, the coffee chat in `n01` 3 of 3, and tentative items in `n04`. This follows the old prompt, which returns nothing for tentative wishes.
3. **The timing phrase often does not reach the timing field.** The model usually writes "by Friday" or "by end of month" in the action text and leaves the timing field empty. In some runs the app removed the phrase because it was not in the sentence the model quoted as evidence; the check compares only the quote, not the whole note.
4. **Uncertainty notes are inconsistent** for identity clashes, tentative items and conditions.
5. **Stability:** 13 of the 32 notes were never perfect, 8 were sometimes perfect, and 11 always were. One call was truncated on a short note, so the response-size or reasoning-effort setting needs a look.

Where each kind of failure belongs:

| Cause | Failures | Handled in |
| --- | --- | --- |
| Prompt or model behavior: tentative and mutual wishes missed (15 missed items), uncertainty note missing (9), condition lost or not in the note (7), timing field left empty (8 of 10) | most failures | #19 (prompt rules and examples, 20b against 120b) |
| Listed completed items (20 of 22 extras) | a code filter is simpler than a prompt change | #31 (code filter); #19 stops the model generating them |
| The timing check compares a phrase only with the quoted sentence and removed it on `n09` | 2 of the 10 timing failures | #29 |
| Truncated response (HTTP 502) on a short note, and the plain-JSON fallback in 5 runs | 1 failed call, 5 fallbacks | #30 |
| Scorer strictness: a timing phrase counts as lost when the field is empty even if it is in the action text | 4 of 10 | this set; the scorer now also reports "timing in the text only" |

What-if on the saved responses (no new calls): dropping completed items lifts development perfect runs from 35 of 54 (64%) to 43 of 54 (79%) and test from 11 of 41 (26%) to 12 of 41 (29%). The test failures that remain are mostly missed tentative items, lost timing, and missing uncertainty notes, which are prompt work.

Targets proposed for #19 (baseline: development 64%, test 26% perfect runs), measured on this set with at least 3 live runs per note: test split at least 70% perfect runs, development at least 85%, zero invented dates, zero "must not" hits, zero listed completed items, and no truncation errors. Tune on the development notes only and look at the test notes once per prompt version.

Scorer correction after review (Khushbu, PR #32): the first version did not flag timing the model invented when none was expected, and a wrong target name could be masked by the correct name in the action text. Both are fixed, with regression tests, and the saved responses were re-scored with no new live calls. The stricter target check made overall perfect runs drop from 46 to 44 of 95 and surfaced two arguable labels: for "Await Maya's introduction to the hiring lead" the model named the hiring lead, and for "Await Maya forwarding my resume to Eli" it named Eli. The project lead chose to accept either person for those two items, so a label's target can now list alternatives separated by `|` (for example `Maya|hiring lead`). With that, the totals above are 46 of 95 overall and 11 of 41 on the test split.

Limits: one model, one prompt, one day, three runs per note; the matching keywords are a helper, so reworded items can still pass; the labels were written by one person.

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
| Browser acceptance | Pass (project-lead report) | Gowri: Chrome on macOS, fixture server at `37f9d44`, synthetic data; six checks listed below |
| First-time teammate walkthrough | Not tested | A teammate who has not used the app must complete the task; no invitation sent and no observations supplied yet |

### Verification after resolving the main merge

December 3, 2026: merged main `dec51b8` into the #23 branch, retaining both
this section and the #13 setup/test-cleanup section. On the combined working tree,
`python3 -m unittest discover -s tests -v` passes 89 tests (Python 3.15.2),
the unchanged mocked-DOM UI suite passes 34 checks, and `python3 http_acceptance.py`
passes 9 checks with synthetic data and mocked AI. No live inference was run.
The earlier 63-test result above describes the original implementation.

### Browser results supplied by the project lead

[Gowri’s PR #34 comment](https://github.com/Gowribwarrier0609/connection-conversation-hub/pull/34#issuecomment-7365527143)
reports the following six checks passed on Chrome/macOS with synthetic data and
the fixture server at `37f9d44`. These are attributed to her testing, not a new
agent-operated browser run or a first-time teammate walkthrough.

| Browser check | Result |
| --- | --- |
| Guide box and link | Pass |
| Empty states | Pass |
| Reminder labels/defaults and apply/reject messages | Pass |
| Plain-language reasons, including upcoming deadlines and time since the latest saved conversation | Pass |
| Tracker empty state and Clear filters messages | Pass |
| Narrow-window layout and keyboard navigation | Pass |

### First-time teammate walkthrough (not yet performed)

The checklist below remains pending for a teammate who has not used the app.
Gowri’s browser checks do not establish where a first-time user hesitates.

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

## Issue #13: Windows setup and test temp-database cleanup

**Failure reproduced** on Windows 11 with Python 3.12.10 (`py -3.12`), before the fix, on `main`: `py -3.12 -m unittest discover -s tests -v` ran 87 tests and 45 errored (46 on a second run; the count varies with garbage-collection timing). Every error was in `tearDown`, when `TemporaryDirectory.cleanup()` could not delete the database: `PermissionError: [WinError 32] The process cannot access the file because it is being used by another process: '...	est.sqlite3'` (2 of them on the migration backup file under `backups\`). 19 were in `test_app`, 26 in `test_repairs`. The assertions themselves passed. `py -3.12 http_acceptance.py` exited 1 with the same error on `http.sqlite3` and wrote no results file; with cleanup forced it passed its checks.

**Cause (confirmed):** `with sqlite3_connection:` commits or rolls back but never closes. `app.py` used it in 9 places (8 `with connect()` sites and the backup connection in `initialize()`), so every call leaked a connection and, on Windows, kept the file locked. This also affected the running app, not only the tests.

**Fix:** `app.py` now has a `ClosingConnection` class (a `sqlite3.Connection` whose `with` block still commits or rolls back and then closes). `connect()` and the backup connection use it, and every call site is unchanged. The `gc.collect()` workaround in `tests/test_heldout.py` was removed, and the two tests that opened raw `sqlite3.connect` connections now close them. Two regression tests in `tests/test_repairs.py` check that the connection is closed after `with`, that the database file can be deleted straight away, and that commit, rollback and close all still happen.

**Results after the fix (Windows 11, Python 3.12.10 ARM64):**

| Check | Result |
| --- | --- |
| `py -3.12 -m unittest discover -s tests -v` | Pass: 89 tests, no errors, no `PermissionError` |
| `py -3.12 http_acceptance.py` | Pass: 9 checks, exit 0 |
| `node --test tests/test_ui.cjs` | Pass |
| Connections still open after the suite (tracked directly) | 0 of 264 opened; the unfixed code left 257 of 258 open |
| Leftover temporary folders after the suite and the HTTP check | None (the count of temp folders was unchanged) |
| `-X dev -W error::ResourceWarning` | 0 warnings, but this check proves little on Python 3.12: sqlite3 only started emitting `ResourceWarning` for unclosed connections in Python 3.13, and the unfixed code also shows 0 on 3.12 |
| macOS and Linux (CI, Python 3.12) | Not run here. The change uses only standard `sqlite3` behavior, and the new tests assert closed connections, which holds on every platform |

**README "Run locally" and key steps on Windows**, checked by hand by the project lead on a fresh clone: Windows 11 Home 26H2 (build 26300.9974), ARM64; Python 3.12.10 via `py -3.12`; Chrome 158.0.8127.37 (arm64); Windows PowerShell 5.1; cloned into a folder outside OneDrive (`C:\Users\14sri\Code\cch-fresh`) with no copied database. The test-suite and `http_acceptance.py` rows, and the check that `-MaskInput` does not exist on 5.1, were run by Claude Code in the original working copy.

| Step | Result |
| --- | --- |
| `git clone` from GitHub into a fresh folder | Pass |
| `py -3.12 --version` shows Python 3.12 | Pass (3.12.10) |
| `py -3.12 app.py --port 8766` starts and the page loads at http://127.0.0.1:8766 | Pass (fresh clone). `http_acceptance.py` also covers server start and real HTTP requests on a temporary database (automated): Pass |
| Fictional seed data loads on first launch (Maya Chen / Northstar Labs and the company table) | Pass |
| Save a synthetic note ("Fresh clone test note") | Pass |
| Press Ctrl+C, restart and reopen: the note is still listed under Saved conversation notes | Pass |
| Key step for PowerShell 7.1 or later (`Read-Host -MaskInput`) | Not tested (PowerShell 7 is not installed) |
| The same line on Windows PowerShell 5.1 | Fail: `Read-Host` has no `-MaskInput` parameter on 5.1, which is the Windows default. README corrected with a 5.1 version |
| New 5.1 key step (`-AsSecureString` then `NetworkCredential`) | Pass with a dummy value: input was masked and the resulting length was 7 |
| `py -3.12 -m unittest discover -s tests -v` | Fail before the fix (45 of 87 errored); Pass after (89 tests) |
| `py -3.12 http_acceptance.py` | Fail before the fix; Pass after |

**Tip from the fresh-clone check:** the project folder was originally inside OneDrive, and git's automatic cleanup repeatedly asked "Deletion of directory ... failed. Should I try again?" because OneDrive locks files. Cloning outside OneDrive, or running `git config gc.auto 0` in the clone, avoids it. The README now says so.

Earlier "SQLite ResourceWarnings remain (#13)" entries above are historical records of runs on Python 3.15 before this fix.


## Issue #31: filter completed items from new extraction

December 3, 2026. Working tree `feature/31-filter-completed-actions`, based on
main `dec51b8`. After the provider response is validated, `/api/extract` removes
plain `completed_context` items before creating the draft and review.
Plain completed-only output produces an empty review. Remaining items keep their order,
content and selection/status defaults; indexes are built from the filtered list
so approvals retain the correct evidence. Prompts and provider schemas are unchanged.
After review, the filter retains `_future_promise` items: they keep Waiting status,
remain unselected and show the existing uncertainty warning. This preserves a
possible future/conditional promise for the user to decide.

Existing saved drafts are not rewritten or filtered when opened, edited, saved or
approved. Their completed items retain their original indexes and defaults.
Previously approved tracker records are untouched. Earlier completed-context
observations in this document describe the version tested at that time.

| Check | Result | Evidence / scope |
| --- | --- | --- |
| Python suite | Pass: 92 tests | `python3 -m unittest discover -s tests -v`; Python 3.15.2 |
| Regression coverage | Pass | Empty completed-only review; mixed-result evidence indexes; waiting/open selection defaults; legacy draft resume/edit/save/approve; future-promise flag compatibility |
| UI contracts | Pass: 34 checks | Existing mocked-DOM suite through Node REPL; UI code unchanged |
| HTTP acceptance | Pass: 9 checks | Temporary synthetic database, mocked AI and real loopback HTTP |
| Evaluation self-check | Pass: 32 cases | Synthetic ideal responses; not extraction-quality evidence |
| Live evaluation, 3 runs per note | Not tested | User explicitly requested leaving this pending; no live calls or API quota used |
| Browser check | Not tested | Automated UI contracts are not browser verification |

### Review follow-up (December 4, 2026)

Updated from main `1d7a575`, retaining both #31 and the incoming documentation
sections. Per Gowri's design decision in the PR #41 review, flagged possible
future promises are kept. The restored new-extraction regression checks a flagged
promise mixed with plain completed items, verifies Waiting/unselected/warning
behavior, and checks evidence alignment on explicit approval.

Verification of this revision: `python3 -m unittest discover -s tests -v` passes
126 tests on Python 3.15.2; the mocked-DOM UI suite passes 42 checks;
`python3 http_acceptance.py` passes 9 checks; the scorer self-check passes all
32 cases. These are offline checks, not live-quality or browser results. The
92-test/34-UI counts above record the original implementation before this update.

Gowri will run 32 notes × 3 live runs on the pushed head using the project lead's
private configuration and post results. No live calls were made here. Record those
numbers before merge; #31 must remain open until its live criterion is met.

### Live baseline comparison (pending)

The corrected December 2 baseline from #17 is 46/95 perfect runs overall,
35/54 development, 11/41 test, with 22 extra proposals including 20 completed
items. The previously recorded what-if (43/54 development and 12/41 test after
removing completed extras) is a simulation on saved responses, not this change's
live result. No new after-change quality numbers are claimed.

When authorized, run all 32 synthetic notes at least 3 times using the existing
`evaluate_extraction.py` runner against an isolated loopback server with the real
provider and private configuration. Keep raw outputs local and ignored. Record
tested revision, date, model, successful/failed calls, overall and split scores,
extras and corrections beside the baseline. Do not treat `completed_listed` as
independent quality evidence: plain completed items are removed by construction,
and retained flagged promises may still use that category. Prioritize perfect
runs, extras and missed items. Note that the baseline predates #29, so `n09`
timing behavior may differ. The live acceptance
criterion remains outstanding until those results are recorded.

For a browser check, use synthetic data and verify a completed-only extraction
opens the existing empty-review state without creating tracker items, a mixed
result approves only the retained selected items, and a saved pre-change review
containing a completed item still opens and can be edited and approved. Do not use
a fixture result as evidence of live extraction quality.

Codex implemented the filter and regression tests, ran the offline checks, and
drafted this record. Drafted with assistance from Codex (OpenAI), under the
direction of the project author.

## Issue #6: grounded conversation topics (part A: paired cases, grounding checks, visible context)

**Scope of part A.** Paired fictional cases for Maya Chen ([suggestion cases](../data/suggestion_cases.json)), a prompt rule that a hiring preference is never a past hire, a limit of three questions shown (the prompt asks for three; if a reply overshoots with four or five, the first three are kept and the rest dropped without an error, and only a reply of more than five is rejected as runaway output), a review flag when a rationale claims a past hire or hiring result its source does not state, and a context display. The suggestion panel now labels each source (contact details, company details, conversation note with date), marks whether a question used it, and says "No conversation history is recorded for this contact. Using contact and company details only." or "History is off. Using contact and company details only." Open and waiting actions as sources, a conversation purpose, question variety and "do not raise" topics are separate parts.

**What informs a contact with no history:** the contact's role and details and the company's details, nothing else. Other contacts' notes are never included, with history on or off. The UI now says so.

**Results are fixture, not live.** The replies below are hand-written stand-ins (`tests/fixture_server.py`, `tests/test_suggestions.py`) passed through the app's real retrieval and validation. They show the pipeline keeps suggestions grounded, not how well a model writes them. Live provider results: **Not run** (needs a configured key and explicit authorization; `test_live_server.py` already requests suggestions with history on and off).

Paired cases, expected versus observed (fixture):

| Case | Expected context | Observed (fixture) |
| --- | --- | --- |
| with-history | Contact, company and Maya's two notes; no Eli or Samira note; a question may follow up on her recent note; at most three questions | Matches: sources are the contact, the company, `note:maya-2` and `note:maya-1`. All three questions cite `note:maya-2` with exact quotes: the adoption-versus-impact distinction, the undated one-page example, and the uncertain headcount (asked as process, not as an approved role) |
| without-history | Contact and company details only; no note cited; the hiring preference stays a preference | Matches: sources are `contact:maya` and `company:northstar`. Questions cite the pilot-evaluation interest, the company's strategy roles and the stated interest in hiring people who turn interviews into measurable outcomes (rationale: "a stated interest, not a result") |

Per-question check of the fixture replies (the author's reading of hand-written text, not an independent rating):

| Question (short) | Relevant | Answerable | Unsupported assumption |
| --- | --- | --- | --- |
| Adoption metrics versus business impact in a real pilot (history) | Yes | Yes | None |
| What to include in the one-page example (history) | Yes | Yes | None; the missing date is stated, not assumed |
| Process for strategy roles once headcount is clearer (history) | Yes | Yes | None; does not assume an approved role |
| Evidence-based pilot evaluation day to day (no history) | Yes | Yes | None |
| Northstar's operations work and strategy roles (no history) | Yes | Yes | None |
| What to look for in people who turn interviews into measurable outcomes (no history) | Yes | Yes | None; a preference, not a past hire |

Automated checks (`tests/test_suggestions.py`, 18 tests): context for both cases, other contacts' notes excluded, every quote an exact excerpt of its own source, four or five valid suggestions return the first three (not retried), anything beyond the third is not examined, a problem inside the first three is still rejected, and more than five is rejected, an unsupported past-hire claim is flagged (and is not flagged when the source states it), the prompt carries the preference rule and cap, and suggestions change nothing in the tracker. The flag is a conservative word check and only warns; it can also fire on a negation such as "not a past hire".

| Criterion | Status after part A |
| --- | --- |
| 1. Paired cases for one contact | Pass (fixture). Browser: Pass (see below) |
| 2. Rationale and quote support each topic; unrelated notes excluded; preference not a past hire | Pass in fixture and automated checks (exact quotes, no cross-contact notes, flag for unsupported past-hire claims). Live model: Not run |
| 3. Optional conversation purpose | Built in part D (fixture and automated checks); browser and live: Not run (see the part D section) |
| 4. Variety of question kinds | Built in part E (fixture and automated checks); browser and live: Not run (see the part E section) |
| 5. Open and waiting actions as cited sources | Not started (part B) |
| 6. Record relevance, answerability, unsupported assumptions, fixture versus live | Fixture recorded above (author's reading). Live: Not run |
| Lead's comment: a topic marked "do not raise" is never suggested and not turned into a task | Partly done: suggestions (part C); extraction warning planned as C2 after #42 |

**Browser check without a key: Pass** (checked by hand by the project lead on 2026-12-02 with `py -3.12 tests/fixture_server.py` at http://127.0.0.1:8767; Windows 11, Python 3.12.10, Chrome 158; fixture replies, not a live model). Steps: select Maya Chen, tick "Include prior conversation history" and click "Suggest conversation topics"; untick the box and generate again; select Eli Brooks. Observed:
- **History on:** three questions citing "Conversation note · 2026-11-29" with exact quotes. The headcount question avoids assuming an approved role.
- **History off:** the banner "History is off. Using contact and company details only." appeared. The questions cited only Contact details or Company details. The rationale of the hiring-preference question reads "It is a stated interest, not a result."
- **Eli Brooks:** the fixture-only message was shown.

## Issue #6, part B: open and waiting actions as cited suggestion sources

**What changed.** A suggestion request now also offers the selected contact's tracker actions as sources, so a question can follow up on a waiting thread and quote it. Each action becomes a source `action:<id>` with its status ("Waiting for response" or "To do"), wording, timing as written, due date and uncertainty when present, and the note quote it came from ("(added manually)" for manual actions, which have no note quote). The suggestion prompt says these are the student's own tracker actions, that a follow-up may quote one, and that nothing may be stated or implied as sent, received, agreed, answered or finished unless the quoted text says so. In the interface each source is labelled "Waiting for response · tracker action · from note <date>" or "To do · tracker action · from note <date>", the "Context used" list marks whether each was used by a question, and a line says how many actions were included. The history checkbox now reads "Include prior conversation history and open actions": actions follow it, so with it off only contact and company details are used.

**Which actions are included** (decided with the project lead): open and waiting actions whose target is the selected contact, plus actions with no linked target whose source note is with the selected contact, unless their typed target name is someone else (a name that is not this contact's full or first name, including "her"). Done actions, other contacts' actions and actions linked to another contact are excluded. At most 5 are offered, waiting threads first, then newest first. Manual actions are included. Nothing is written by a suggestion request.

**Results are fixture, not live.** The replies are hand-written stand-ins (`tests/fixture_server.py --with-actions`, `tests/test_suggestion_actions.py`) passed through the app's real retrieval and validation. They show the pipeline keeps follow-ups grounded, not how well a model writes them. Live provider results: **Not run** (needs a configured key and explicit authorization).

Fictional actions seeded by `--with-actions` and what Maya's request should do with them (fixture, checked by the automated tests):

| Action | Maya's sources |
| --- | --- |
| Waiting, target Maya: wait for her to review the one-page outline | Included |
| To do, target Maya: send her a one-page example (no date set) | Included |
| Waiting, unlinked, source note with Maya: whether a role will open | Included |
| To do, target Maya, added manually: thank-you note | Included, labelled "(added manually)" |
| Done, target Maya: thank her for the introduction call | Excluded (done) |
| Waiting, target Eli | Excluded (another contact's action) |
| To do, unlinked, source note with Eli | Excluded (another contact's note) |
| To do, unlinked, typed target Dana, source note with Maya | Excluded (typed target is someone else) |

Per-question check of the "with-actions" fixture reply (the author's reading of hand-written text, not an independent rating):

| Question (short) | Cites | Relevant | Answerable | Unsupported assumption |
| --- | --- | --- | --- | --- |
| Would you still be open to reviewing the one-page outline, as you offered? | Waiting thread, quote "She offered to review a one-page pilot evaluation outline." | Yes | Yes | None: it does not say the outline was sent |
| What should the one-page example cover? | To-do action "Send Maya a one-page example" | Yes | Yes | None: the missing date is not assumed |
| Anything new on the headcount picture? | Waiting thread, quote "headcount is uncertain" | Yes | Yes | None: it does not assume a role is approved |

Automated checks (`tests/test_suggestion_actions.py`, 25 tests): the included and excluded sets for Maya and Eli; every excluded action's text appears in no source; waiting first and the 5-action limit; actions follow the history setting; unlinked actions with no source note fall back to the draft's contact; typed-name matching; linked-to-another-contact exclusion; marking an action done removes it; the exact source format; actions approved through the app become sources; the reply cites only included actions with exact quotes, a waiting thread gets a follow-up, wording checks against claims beyond the source, the clear error and the fallback when the seeded actions are absent; the prompt carries the action rule; the suggest request changes nothing; and the fixture seeding and `--with-actions` flag. The Node UI test checks the action labels, the count line and the checkbox text.

| Criterion (#6, 5) | Status |
| --- | --- |
| Open and waiting actions for the selected contact are available as cited sources | Pass (fixture and automated) |
| Done actions and other contacts' actions are excluded | Pass (automated) |
| A waiting thread produces a grounded follow-up, and no claim goes beyond the source | Pass in the fixture and automated checks (exact quote, wording checks). Live model: Not run |
| Browser check | Pass (checked by hand by the project lead on 2026-12-04 with `py -3.12 tests/fixture_server.py --with-actions`; Windows 11, Python 3.12.10, Chrome 158; fixture replies, not a live model). The tracker showed the 8 seeded actions. Maya with history: "Including 4 open or waiting actions from your tracker."; three questions cite tracker actions with exact quotes; the outline question does not claim it was sent and the headcount question does not assume a role. "Context used" lists exactly the two waiting actions, the manual thank-you ("added manually") and the to-do example, each marked used or not cited. The done action, Eli's actions and "Email Dana my resume" are absent. |

Limits: the model could still word a question beyond an action's quote; the check is the quote plus the prompt rule, and the live runs are where this would show. A typed target name that is a nickname of the contact is treated as someone else. The earlier part A browser record quotes the old checkbox text "Include prior conversation history", which was correct when it was recorded.

## Issue #22: relevant older notes beyond the newest six

**Retrieval rule.** `contact_context()` still starts with the contact's details and the company's details, then the six newest conversation notes, then the contact's open and waiting actions (#6 part B). New: when the contact has more than six conversation notes, up to three older notes are added, in this order, while the note text stays within 12,000 characters in total (the newest six are always kept):

1. **Rule A, the source of an open or waiting action.** Waiting threads first. Shown as: Source of your waiting action: "...".
2. **Rule B, shared words.** An older note that shares at least three distinctive words (four or more letters, not common words, not the contact's own name) with the newest two notes or the open and waiting actions. Highest overlap first, newest first on a tie. Shown as: Shares the words ... with your recent notes or open actions.

With six or fewer notes nothing changes (checked for Priya with exactly six notes and for every seeded contact). The source-id and exact-quote rules are untouched: an older note is just another source with its own `note:<id>`. Each added note has a `reason` that the browser shows under "Context used" ("Why this older note was included: ..."); it is removed from the sources before they are sent to the model, and a test checks that the request contains neither the field nor its wording. No embeddings, vector search or training.

**Privacy decision.** Other contacts at the same company are **excluded**, as before: no note or action of a colleague is used, even if its words match. A colleague option, with its own consent and design, is a possible follow-up and is not part of this change.

**Paired fictional case.** The fictional contact Priya Nair (Northstar, the same company as Maya, so Maya's notes are there to prove isolation) has nine notes and one waiting action. She exists only in `tests/fixture_server.py` (flag `--with-long-history`) and in the tests, never in `data/synthetic_seed.json`. The three older notes are: an offer of an introduction to her analytics lead, with no date agreed (the waiting action came from it); a promise to share a pilot report template, with no date set and no tracker action; and an unrelated note about conference travel. The cases are `long-history-baseline` (newest six notes only) and `long-history-retrieval` (new rule), plus `long-history-off` (history unticked: details only, no notes or actions), in [suggestion cases](../data/suggestion_cases.json).

**Fixture results** (hand-written stand-in replies, not a live model; the relevance judgement is the author's reading):

| Measure | Baseline (newest six notes + actions) | New rule |
| --- | --- | --- |
| Sources sent (notes / all) | 6 / 9 | 8 / 11 |
| Note text sent (characters) | 557 | 799 |
| Older note behind the waiting action shown | No: only its short quote, through the action | Yes, with the reason |
| Older promise with no tracker action (template) surfaced | No | Yes, with the shared words |
| Unrelated old note (conference travel) included | No | No |
| Colleague (Maya, Eli) notes included | No | No |
| Questions about an old promise | 1 (via the action only) | 2 |
| Every quote an exact excerpt of its cited source | Yes (3 of 3) | Yes (3 of 3) |
| Warnings raised | 0 | 0 |
| Questions that claim an offer was carried out | 0 | 0 |
| Relevance (author's reading) | The vendor and report questions are relevant; the introduction question rests on the action alone | The two old promises are asked about with their date gaps ("no date agreed", "no date set"); the third question is recent and relevant |

**Live results: Not run.** No provider key has been used for #22, so nothing here says how a real model uses the added notes, whether it asks about them well, or what they add to token use or cost (the character counts above are the only size evidence).

| Criterion | Status |
| --- | --- |
| 1. A retrieval rule that keeps the source-id and exact-quote rules, with a "context used" list | Pass (automated and fixture: `tests/test_older_notes.py`, `tests/test_ui.cjs`); the list shows the reason for each older note |
| 2. Compared with the latest-six baseline on paired fictional cases, fixture and live separate | Fixture: recorded above. Live: Not run |
| 3. Unrelated contacts' content stays out and privacy rules are unchanged | Pass (automated: a matching note of a colleague is never retrieved; the reason is never sent to the model) |
| Browser check | Pass (checked by hand by the project lead on 2026-12-04 with `py -3.12 tests/fixture_server.py --with-long-history`; Windows 11, Python 3.12.10, Chrome; recorded stand-in replies, not a live model). Details below |

**Browser check, as observed (fixture replies):**
- **Priya Nair, history on:** three questions: the analytics-lead introduction citing the 2026-07-27 note, the pilot report template citing the 2026-08-26 note, and the vendor decision citing the 2026-11-24 note. The page said "Including 1 open or waiting action".
- **Context used:** the six newest notes plus two older notes, each with a "Why this older note was included" line: 2026-07-27 "Source of your waiting action", 2026-08-26 "Shares the words leadership, pilot, report". The travel-conference note was not included, and no other contact's notes appeared.
- **Issue found during the check:** Priya with history off showed a fixture error ("This fixture reply needs a tracker action that is not there"). The fixture server had no history-off reply for her, so it fell back to the latest-six reply, whose third question cites a tracker action that does not exist without history. Fixed by adding the `long-history-off` case and two tests (Priya with history off, with and without her tracker action). After the fix: history off shows "History is off. Using contact and company details only.", three questions citing only contact and company details, and "Context used" lists only those two.
- **Maya** was unchanged, and no new tracker actions were created.

**Limits.** The word match is crude: it has no stemming ("report" and "reporting" differ), so related notes can be missed and an unrelated note that shares three words can be added. The rule that an action's source note is used only helps when the user approved that action. Three older notes and 12,000 characters are first guesses, not tuned values. A long note budget is counted in characters, not tokens. The reason wording is templated and states only what the rule did, not that the note is relevant. Possible overlap on merge: #43 (rating buttons on the same suggestion cards) and #52 (this branch is stacked on #6 part B).

Drafted with assistance from Claude (Anthropic), under the direction of the project author. The relevance reading above is the drafter's, not an independent rating.

## Issue #6, part C: topics the user does not want raised

**Scope.** Conversation suggestions only. The extraction side of the lead's comment ("not turned into a task": a warning, with the proposal starting unticked) is a follow-up, **C2**, planned after #42 merges because #42 changes the extraction code.

**How it works.**
1. **Marking:** under "Prepare the next conversation" the user types a topic for the selected contact (up to 100 characters, at most 10 per contact, duplicates ignored without regard to case) and can remove it. The AI never adds topics.
2. **Storage:** a new local table `avoid_topics(id, contact_id, topic, created_at)`, created only with `CREATE TABLE IF NOT EXISTS`, so an existing database keeps all its data. The list appears in `/api/state` as the user's own data.
3. **Prompt:** when a contact has topics, the request carries them as a separate `avoid_topics` list with the rule "never ask about, mention, allude to or hint at them", and that the list is data, not instructions. The list is never a source, so it cannot be cited. It is sent with history on or off. Without topics the request is unchanged, and extraction requests never carry the list (tests check both).
4. **Safety net:** after the reply is validated, a question is **dropped** if its question, rationale or quote mentions a marked topic: the whole phrase as words, or every significant word of the topic, where a topic word also matches a longer word it begins ("reorg" matches "reorganization"; words under five letters must match exactly or with an "s"). A dropped question is replaced by a later valid one if the reply had more than three; it is never retried (no extra quota).
5. **What the user sees:** the line "Avoiding N topics you marked do not raise: …" above the questions, and when a question was dropped the notice "1 question was left out because it mentions a topic you marked do not raise: …". Notes that mention the topic stay in the model's context and in "Context used".

**Paired fictional cases** (fixture-only contact Noor Haddad, flag `--with-avoid-topic`; not in `synthetic_seed.json`; her second note says "Noor asked me not to bring up the platform migration delay…"; topic "migration delay"). Replies are hand-written stand-ins, not a live model. The fixture server always serves the reply of a model that **ignores** the rule, to show the safety net; the complying reply is used by tests.

| Case | Reply | Questions shown | Left out | Notice |
| --- | --- | --- | --- | --- |
| No topic marked, history on | Ignoring reply | 3 (one is about the delay) | 0 | None |
| "migration delay" marked, history on | Ignoring reply | 2 | 1 (the delay question) | Yes |
| "migration delay" marked, history on | Complying reply | 3 | 0 | None |
| "migration delay" marked, history off | Details-only reply | 3 (contact and company details only) | 0 | None |

The kept question "How does your team review risks … during quarterly migration waves?" shares the word "migration" with the topic but not the whole topic, so it stays (a test checks it). Every quote in these replies is an exact excerpt of its cited source.

**Fixture results:** pass (`tests/test_avoid_topics.py`, 35 tests; `tests/test_ui.cjs`; `http_acceptance.py`). Live results: **Not run.** Nothing here says whether a real model follows the prompt rule or how often the safety net would fire.

| Criterion | Status |
| --- | --- |
| A topic the user marks is never suggested for that contact | Pass in fixture and automated checks (prompt rule plus dropping any question that mentions it). Live: Not run |
| Marked topics stay local, typed by the user only, and are data, not a source | Pass (automated) |
| Suggestions create no tracker actions; an existing database is untouched | Pass (automated) |
| Not turned into a task (extraction) | Not started: C2, after #42 |
| Browser check | Pass (checked by hand by the project lead on 2026-12-05 with `py -3.12 tests/fixture_server.py --with-avoid-topic`; Windows 11, Python 3.12.10, Chrome; recorded stand-in replies, not a live model). Details below |

**Browser check, as observed (fixture replies):**
- **Noor Haddad, "migration delay" added, history on:** the "Avoiding 1 topic…" line, two questions (the project summary for her hiring plans, and the quarterly migration waves, kept because it shares only one word with the topic), and the notice "1 question was left out because it mentions a topic you marked do not raise: migration delay." The 2026-11-21 note was still listed in "Context used".
- **History off:** the "History is off" message, the "Avoiding 1 topic…" line, and questions citing only contact details.
- **Adding "MIGRATION DELAY" again:** still one chip.
- **Maya Chen:** "No topics marked for Maya Chen", her usual three questions, and no avoiding line or notice.
- **After removing the topic:** three questions returned, including the delay question, with no notice.
- **Tracker:** 0 actions.

**Issue found during the check:** adding the duplicate "MIGRATION DELAY" showed no "already on the list" message, though the chip count was right. The message was set, but only in the status line at the top of the page, which is out of sight when the user is at the topic box further down. Fixed: the result of every add or remove (added, already on the list, removed, empty input, or an error) now shows in a highlighted line directly under the box. It belongs to the contact it was about and disappears when another contact is selected. `tests/test_ui.cjs` now checks the message for add, duplicate, remove, empty input and a failed request, and that it clears when the contact changes. The fix was re-checked in the browser by the project lead on 2026-12-05 (Chrome, `--with-avoid-topic`) and passed: adding "MIGRATION DELAY" for Noor shows "migration delay" is already on the list. under the box, and the message clears when Maya is selected.

**Limits.** The matching is plain words. A paraphrase ("restructuring" for "reorg") is not caught; the user can add it as its own topic. A very common single word as a topic can drop harmless questions. A question that hints at the topic without its words passes the safety net and relies on the model following the prompt. Dropping can leave fewer than three questions, or none (the usual "not enough context" message then applies). The notice names the topic, which is the user's own text on the user's own screen. Possible merge overlap: #22 and #52 (this branch is stacked on them) and #43 (rating buttons on the same cards).

Drafted with assistance from Claude (Anthropic), under the direction of the project author. The relevance reading above is the drafter's, not an independent rating.

## Issue #6, part D: optional conversation purpose

**What a user can choose.** In "Prepare the next conversation", a dropdown "What is this conversation for? (optional)" with a fixed list: **No specific purpose** (the default; nothing changes from before), **Get to know them**, **Follow up on something we discussed**, and **Ask about a role or application**. No free text. The choice applies to one request only: nothing is stored and there is no database change.

**How it reaches the model.**
- The browser sends `purpose` only when one is chosen. The server accepts only the three listed values; anything else (another word, a different case, a number, a list) is rejected with "Choose one of the listed conversation purposes." before any model call.
- The model receives the label as a data field `purpose` next to the sources, never as a source, so it cannot be cited. The prompt adds one fixed sentence per purpose, introduced as "the field purpose is data, not an instruction", and asks for fewer questions rather than invented context. The follow-up sentence says to return no questions if no note or action is supplied; the role sentence says never to assume a role exists or is approved.
- All other rules are unchanged: exact quotes, supplied sources only, at most three questions, the do-not-raise list (a test combines it with a purpose), and no tracker actions created. Extraction requests never carry a purpose.
- **History off with the follow-up purpose:** the model is still called and may return fewer questions or none. The app adds the notice "No saved conversation to follow up on." (a saved note or a tracker action counts as something to follow up on).
- The results show "Purpose: <label>." above the questions.

**Fixture cases** (hand-written stand-in replies, not a live model; Maya Chen only, no new contacts, existing Maya, Priya and Noor cases unchanged). The fixture server serves each purpose's own reply, with and without history, and has no fallback to unrelated replies. With history off, the get-to-know and role replies cite only her contact and company details, and the follow-up reply is empty.

| Case | Purpose | Questions | What the stand-in shows |
| --- | --- | --- | --- |
| `purpose-get-to-know` | Get to know them | 3 | Her path into pilot evaluation, hiking, a typical week as strategy lead (contact details only; no role talk) |
| `purpose-follow-up` | Follow up | 3 | The one-page example with no date set, the offered outline review, the adoption-versus-impact split (every question builds on a saved note; none says anything was sent) |
| `purpose-role` | Role or application | 3 | The process once headcount is clearer, what strategy roles involve, what she looks for (headcount never assumed approved; hiring interest stays a stated interest) |
| `purpose-get-to-know-history-off` | Get to know them, history off | 3 | Her path into pilot evaluation, hiking, working on pilots for operations teams (contact and company details only; no notes cited) |
| `purpose-role-history-off` | Role or application, history off | 3 | How a strategy lead works with operations teams, the process for strategy roles, what she looks for (contact and company details only; no role assumed open or approved; hiring interest stays a stated interest) |
| `purpose-follow-up-history-off` | Follow up, history off | 0 + notice | No saved conversation, so nothing to follow up on and nothing invented |

**How fit is checked without a live model.** Automated checks (`tests/test_purpose.py`, 30 tests) confirm: the fixed list and rejection of other values; the label is in the request data, not in the sources or the prompt; each prompt differs and keeps the quote and three-question rules; nothing is sent without a purpose; every quote in every reply is an exact excerpt; the three replies differ; follow-up questions all cite a note or action; role questions use role-related words and do not say a role is approved; get-to-know questions do not use role or application words; the history-off replies cite only contact and company details, with exact quotes, and assume no role is open or approved; the do-not-raise list still drops a question; no tracker actions, notes or contacts are created. The word checks are smoke checks of the hand-written stand-ins, not a quality score, and the fit judgements in the table are the author's reading.

**Fixture results:** pass (`tests/test_purpose.py`, `tests/test_ui.cjs`, `http_acceptance.py`). These show the pipeline, **not that a real model follows the purpose**. Live results: **Not run.**

| Criterion | Status |
| --- | --- |
| The user can optionally choose a purpose from a fixed list; none is the default and changes nothing | Pass in fixture and automated checks |
| The purpose reaches the model as data and never as a source; unknown values are rejected | Pass (automated) |
| Questions fit the purpose | Fixture stand-ins only (author's reading). Live model: Not run |
| History off with the follow-up purpose says so and invents nothing | Pass in fixture and automated checks |
| Source, quote, do-not-raise and tracker rules still apply | Pass (automated) |
| Browser check | Pass (checked by hand by the project lead on 2026-12-05 with `py -3.12 tests/fixture_server.py`; Windows 11, Python 3.12.10, Chrome; recorded stand-in replies, not a live model; contact Maya Chen). Details below |

**Browser check, as observed (fixture replies):**
- **No specific purpose:** her usual three questions and no "Purpose:" line.
- **History on:** "Get to know them", "Follow up on something we discussed" and "Ask about a role or application" each showed the "Purpose: ..." line and three questions fitting that purpose. The follow-up questions did not claim anything was sent, and the role questions assumed no role is approved.
- **History off:** "Get to know them" and the role purpose each gave three questions citing only contact and company details. "Follow up" showed "No saved conversation to follow up on.", the "History is off" message and no questions.
- **Combined with do-not-raise ("headcount"), role purpose:** the "Avoiding 1 topic..." line, the left-out notice, and two questions.
- **Tracker:** no new actions.

**Limits.** The purpose is a hint, not a guarantee: a real model may ignore it, and the app has no way to measure fit beyond the quote and do-not-raise checks. The follow-up notice only looks at whether any note or action is among the sources, not whether they are relevant. Question variety (part E) is separate and not started. Possible merge overlap with #22, #52, #43 and part E (the same suggest request, prompt and cards).

Drafted with assistance from Claude (Anthropic), under the direction of the project author. The fit judgements above are the drafter's, not an independent rating.

## Issue #6, part E: variety of question kinds

**What "variety" means here.** The repository defines no kinds, so this is a working definition. Each suggested question carries one of four labels:
- **Follow up:** builds on something said or promised in a note or action.
- **Clarify:** asks about an uncertain or missing detail (timing, scope).
- **Their view:** an open question about their experience, view or path.
- **Next step:** asks about a role, process, introduction or what happens next.

**How the model is asked for variety.** The live schema requires a `kind` for every question. The prompt asks for a mix of kinds rather than three of the same kind, and not to draw all three questions from one source when other relevant sources are supplied, **only where the sources support it**: never invent context to add variety, and return fewer questions if the sources support only one kind. Sources, exact quotes, three at most, the do-not-raise list, the purpose and "no tracker actions" are unchanged.

**What the app does.**
- **Validation:** a `kind` must be one of the four (anything else is rejected like any malformed item); a **missing** kind is tolerated, so older replies and the JSON-mode fallback still work. The app never guesses a kind from the wording.
- **Soft note:** if a reply has three questions that all carry the same kind and **no purpose is chosen** (a purpose legitimately narrows the kinds), the results show "All three questions are the same kind (…). Check whether another angle is worth asking." Nothing is dropped and nothing is retried. No note for fewer than three questions (for example after a do-not-raise drop), for missing kinds, or when a purpose is set.
- **Screen:** each question shows a small tag with its kind (none if the reply has no kind).
- **Not stored:** kinds are not saved anywhere.
- **Source spread is not an app warning.** One note can legitimately drive all three follow-ups, so spread is only a test metric on the stand-ins.

**Observation: repetition in the existing stand-in replies (before part E).** Counting distinct cited sources in the 15 hand-written replies that existed before part E (none carries a kind), 14 of which have questions:

| Distinct cited sources | Replies |
| --- | --- |
| 1 (all three questions from one source) | 2: `with-history` (all from `note:maya-2`), `purpose-get-to-know` (all from her contact details) |
| 2 | 8: `without-history`, `long-history-off`, `avoid-complying`, `avoid-ignoring`, `avoid-details-only`, `purpose-follow-up`, and the get-to-know and role history-off replies |
| 3 | 4: `with-actions`, `long-history-baseline`, `long-history-retrieval`, `purpose-role` |

History-off contexts hold only two sources (contact and company details), so at most two distinct sources is unavoidable there. This is an observation about **hand-written fixtures**, not about a model's behavior. Maya's existing `with-history` reply was deliberately **not changed** (earlier browser checks and PR #43's rating tests rely on it), and none of the existing replies was touched; because a missing kind is tolerated, they show no tag and no note.

**New fixture-only cases** (flag `--with-variety`; contacts Jordan Lee and Sam Ortiz, both at Northstar, not in `synthetic_seed.json`; without the flag nothing changes). Hand-written stand-ins, not a live model.

| Case | Contact, history | Questions | Kinds | Distinct sources | Note |
| --- | --- | --- | --- | --- | --- |
| `variety-mixed` | Jordan, on | 3 | follow up, clarify, their view | 3 (two notes, contact details) | None |
| `variety-same-kind` | Sam, on (a model that ignores the rule) | 3 | follow up ×3 | 2 | "All three questions are the same kind (follow up)…" |
| `variety-sparse` | Jordan, off | 2 | their view ×2 | 1 (contact details) | None: details support one kind, fewer than three questions, nothing invented |
| `variety-same-kind-history-off` | Sam, off | 2 | their view ×2 | 2 | None |

**Fixture results:** pass (`tests/test_variety.py`, 27 tests; `tests/test_ui.cjs`; `http_acceptance.py`). They check the schema and validation, the prompt wording, the note rules, that nothing is dropped or retried, exact quotes in every new reply, isolation from colleagues' notes, no tracker changes, and that no existing reply carries a kind. They show the labels are validated, shown and counted, **not that a real model varies its questions**. Live results: **Not run.**

| Criterion | Status |
| --- | --- |
| Questions are labelled with a small fixed set of kinds; the model is asked for a mix without inventing context | Pass in fixture and automated checks. Live: Not run |
| A reply with all one kind gets a soft note; nothing is dropped or retried; no note with a purpose, fewer than three questions or missing kinds | Pass (automated) |
| Sources that support only one kind give fewer or same-kind questions with nothing invented | Pass in the fixture (`variety-sparse`). Live: Not run |
| Existing rules and existing replies unchanged | Pass (automated) |
| Browser check | Pass (checked by hand by the project lead on 2026-12-06 with `py -3.12 tests/fixture_server.py --with-variety`; Windows 11, Python 3.12.10, Chrome; recorded stand-in replies, not a live model; "No specific purpose" throughout). Details below |

**Browser check, as observed (fixture replies):**
- **Jordan Lee, history on:** three questions tagged Follow up, Clarify and Their view, from three different sources (the notes of 2026-11-24 and 2026-10-27, and his contact details). No same-kind note.
- **Sam Ortiz, history on:** three questions all tagged Follow up, the note "All three questions are the same kind (follow up)..." shown, and all three kept.
- **History off:** Jordan gave two Their view questions from contact details and no note; Sam gave two details-only questions and no note.
- **Sam with the do-not-raise topic "decision-log template":** one question left out with its notice, two remained, and no same-kind note.
- **Maya Chen unchanged:** her usual three questions, no tags and no note.
- **Tracker:** no actions.

**Limits.** The kind is the model's own claim: the app cannot check that a question matches its label, and it does not guess. A model can label questions as different kinds while asking near-identical things. The soft note only catches three identical labels. Variety within a chosen purpose is not measured. Known fixture limit: purpose replies exist only for Maya, so choosing a purpose for Jordan or Sam gives a fixture-only message; that is the fixture server, not app behavior. Possible merge overlap with #43 (rating buttons on the same cards), #22/#52 and parts C and D (the same suggest request, prompt and cards).

Drafted with assistance from Claude (Anthropic), under the direction of the project author. The observations above are the drafter's reading of hand-written stand-ins, not an independent rating.
