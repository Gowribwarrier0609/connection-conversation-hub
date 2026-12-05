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
| 3. Optional conversation purpose | Not started (part D) |
| 4. Variety of question kinds | Not started (part E) |
| 5. Open and waiting actions as cited sources | Not started (part B) |
| 6. Record relevance, answerability, unsupported assumptions, fixture versus live | Fixture recorded above (author's reading). Live: Not run |
| Lead's comment: a topic marked "do not raise" is never suggested and not turned into a task | Not started (part C) |

**Browser check without a key: Pass** (checked by hand by the project lead on 2026-12-02 with `py -3.12 tests/fixture_server.py` at http://127.0.0.1:8767; Windows 11, Python 3.12.10, Chrome 158; fixture replies, not a live model). Steps: select Maya Chen, tick "Include prior conversation history" and click "Suggest conversation topics"; untick the box and generate again; select Eli Brooks. Observed:
- **History on:** three questions citing "Conversation note · 2026-11-29" with exact quotes. The headcount question avoids assuming an approved role.
- **History off:** the banner "History is off. Using contact and company details only." appeared. The questions cited only Contact details or Company details. The rationale of the hiring-preference question reads "It is a stated interest, not a result."
- **Eli Brooks:** the fixture-only message was shown.

## Issue #49: tentative wishes are proposed with an uncertainty note

December 4, 2026. Provider OpenRouter, model `openai/gpt-oss-20b`, temperature 0.2 (unchanged). All results below are live runs of synthetic notes through `evaluate_extraction.py`; raw responses stay local and uncommitted.

**Problem.** Since #3 the extraction prompt told the model to return no item for a tentative wish. The #17 labels (relabelled December 1) expect such a wish to be proposed with an uncertainty note, no invented date, and the timing phrase kept. In the December 4 live run on #41's head, 20 expected items were missed; by my classification 14 were tentative statements, and the model had also left the uncertainty note empty on the tentative items it did return.

**Change.** One rule in the extraction prompt (`TENTATIVE_RULE` in `app.py`): a tentative intention, or an offer the user has not accepted, that names a possible step is returned as a `next_action` item with a vague timing phrase in `time_window`, an uncertainty note saying it is tentative, and `due_date` null unless the note gives a specific date or says today or tomorrow. A statement that nothing was agreed, a declined or unnecessary step, a feeling or hope about an outcome, and a past regret are not items and must not be filed as `completed_context`. The rule's examples are not in any evaluation or guard note (`tests/test_tentative_prompt.py`). No schema or validation change. Eight guard notes (`data/tentative_guard_cases.json`: 3 expect a tentative item, 5 expect nothing) were labelled before any run and confirmed by the project lead.

**Method.** The version tested here is the third prompt wording run live (earlier wordings v1b and v2a are summarised below; a first draft, v1, was never run). Every comparison that matters was run against a same-day control: the unchanged prompt on a second server, because model behaviour drifted from day to day with the prompt unchanged. Seven pass criteria were fixed before the final run.

### Final run (same day, control = unchanged prompt; 32 notes x 3 plus 8 guard notes x 3)

| Criterion (fixed beforehand) | Control | This change | Result |
| --- | --- | --- | --- |
| 1. Tentative notes (4 notes x 3): at most 4 missed items | 11 | 3 | Pass |
| 2. Zero model-proposed extras on the guard negatives | 0 | 0 | Pass |
| 3. All 3 guard positives proposed every run, uncertainty note on at least 8 of 9 | 9/9 proposed, note on 2 | 9/9 proposed, note on 7 | **Fail (one short)** |
| 4. Perfect runs not more than 6 below control | 55/96 | 59/95 | Pass |
| 5a. No note where control is 3/3 and this change 0/3 | | none | Pass |
| 5b. `multiple-statuses` keeps its "tomorrow" date at least as often as control minus one | 3 of 3 | 1 of 3 | **Fail** |
| 6. Total missed items lower than control | 18 | 7 | Pass |
| 7. Hard problems (missed, extra, blank target, lost or wrong date) not worse than control by more than 5 | 30 | 18 | Pass |

Other measures: development split 41/54 against 40/54, test split 18/41 against 15/42; guard notes 18/24 perfect against 12/24; `ambiguous-reconnect` and `n04-firm-and-tentative` 2/3 each against 0/3. The change run had 1 unscored call (a 502); the control had none.

**Decision.** Two criteria failed, both narrowly. The project lead decided on December 4, 2026 to merge anyway, knowing this: every aggregate measure improved against a same-day control, the misses are one uncertainty note and one note's date, the PR is reviewed by a teammate and can be reverted. This is a waiver of the pre-registered rule, not a clean pass.

**Known cost.** "Tomorrow" sometimes keeps its timing phrase but loses its pre-filled date (4 `wrong_date` problems against 0 in the control). The #20 suggestion should still offer the date on the review card from the timing phrase; that was not verified live or in a browser. A follow-up issue is recommended.

### Earlier rounds (summarised)

| Round | What was run | Finding |
| --- | --- | --- |
| Before (unchanged prompt, guard notes x 3) | 24 calls | 12/24 perfect; uncertainty note missing on all returned positives; 3 "extras" on negatives, all kept-completed items from #41's future-promise rule, not model proposals |
| v1b (global field wording), guard notes x 3 | 24 calls | 18/24 perfect, all three positives proposed |
| v1b, full 32 x 3 (compared with a run from the day before) | 96 calls | 59/96 against 57/93; missed items 20 to 5; `cancelled-action`, `n02` and others appeared to regress |
| Three-way same-day screen: unchanged, v1b, v2a | about 200 calls | The apparent `cancelled-action`, `n02` and `waiting-query` regressions also appeared on the unchanged prompt: drift, not the change. One regression was real and reproducible: `multiple-statuses` 4/5 to 0/5 with "due_date null" applied to every item. v2a (removing the "without the timing words" sentence) made the guard notes worse (16/24 against 20/24) and was dropped |
| This change | full and guard runs above | The `due_date` sentence was scoped to tentative items; the misses and guard results held, the date cost shrank but did not disappear |

### Lessons recorded

- Compare with a same-day control. Runs from earlier days misled two diagnoses.
- Change one thing per version. A cause stated without a same-day A/B was wrong twice.
- "Perfect runs" with 3 to 5 runs per note cannot show small differences; use item-level measures (missed items, uncertainty notes, extras, hard problems) beside it.
- The offline replay (#50) cost nothing and found a real bug; prefer replay for any code-side question.

### Not fixed or not claimed

- `suggestion-not-commitment` is still missed in 3 of 3 runs on every prompt tested. The note says "neither of us agreed", which matches the rule's own exclusion; the label and the rule conflict. A decision is needed (relabel the note or reword the rule).
- `explicit-decline` still returns a kept-completed item ("I will leave it" matches the future-promise wording); accepted as a known limitation, the item arrives unselected with a warning.
- One model, one provider route that was not recorded (#44 would record it), synthetic notes, runs of 3 to 5 per note. No browser check was done.

Drafted with assistance from Claude Code (Anthropic), under the direction of the project author.

## Issue #55: an idle remark that names a step is proposed (December 5, 2026)

Provider OpenRouter, model `openai/gpt-oss-20b`. Live results are runs of synthetic notes; raw responses stay local and uncommitted.

**The conflict.** The note `suggestion-not-commitment` ("Maya said a portfolio might be useful someday, but neither of us agreed to prepare or send one") was labelled to expect one tentative item (relabelled 2026-12-01, confirmed 2026-12-02), but the #49 rule said a statement that nothing was agreed "is not an item", so every prompt tested returned nothing for it. The original V2 live results had recorded "empty items" for this note as correct, and `data/outlier_cases.json` still said so; the December 1 label superseded that.

**Decision (project lead, 2026-12-05).** An idle remark by someone else that names a specific step is proposed as a tentative item, ticked by default like other tentative items, with an uncertainty note and no invented date. The label stays; the rule changes.

**Change** (prompt text only; no schema, validation or UI change). In `TENTATIVE_RULE`: "someone offers something" became "someone offers or suggests a specific step" with a new example ('he said a short checklist for pilot reviews might be handy someday'); "a statement that nothing was agreed" is no longer an exclusion ("does not stop a specific step named beside it from being an item; a note that names no step returns nothing"); and "a prediction about what someone else may do" is a new exclusion. The "declined or unnecessary" exclusion stays. `data/outlier_cases.json` now agrees with the eval set. Seven new guard notes (`data/idle_remark_cases.json`: 3 expect a tentative item, 4 expect nothing) were labelled and confirmed before any run; `tests/test_tentative_prompt.py` pins the new clauses and checks that the rule's examples are in no note, including the new ones.

**Probe, then full run, each against the unchanged #49 rule on the same day** (two servers).

| Probe (about 54 calls per server) | Control | Candidate rule |
| --- | --- | --- |
| `suggestion-not-commitment`, proposed | 0 of 5 | 4 of 5 |
| New positives proposed in at least 4 of 5 runs | 2 of 3 (`summary`, `toolkit`) | 2 of 3 |
| `case-study` | 0 of 5 | 1 of 5 |
| Model-proposed extras on 4 empty notes, 4 new negatives, 5 guard negatives | 1 | 0 |

| Full run (32 notes x 3, then the 7 new notes x 3) | Control | Candidate rule |
| --- | --- | --- |
| Perfect runs | 65/96 | 64/95 (1 unscored call: a truncated reply on the portfolio note) |
| Hard problems | 13 | 18 |
| Missed items on the 4 tentative notes | 3 | 1 |
| `suggestion-not-commitment`, proposed | 0 of 3 | 1 of 2 scored |
| Model-proposed extras on the 4 empty notes | 0 | 0 |
| Any note 3/3 to 0/3 | none | none |
| New idle-remark notes: `summary`, `toolkit`, `case-study` proposed | 2/3, 3/3, 0/3 | 3/3, 3/3, 0/3 |

Across both runs the portfolio note went from 0 of 8 to 5 of 7 scored runs.

**Against the criteria fixed beforehand.** Met: the note is proposed (4 of 5); at least 2 of 3 new positives proposed; the tentative notes no worse; no regression (perfect runs within 6; no note collapsed); zero model-proposed extras on the empty notes. **At the limit:** hard problems +5 against a limit of +5, which is within the day-to-day noise seen elsewhere but cannot be shown not to be the rule. **Not strictly met:** zero extras on the new negatives: `g55-neg-their-plan` ("Maya said she might attend the conference in March; nothing was agreed") returned one waiting item in 1 of 3 probe runs ("Await response about Maya attending…"), and the unchanged rule returned two in the same run and one earlier, so the rule is not the cause; the model sometimes reads another person's idle plan as a waiting thread.

**Caveats.** The gain is narrow: one note, about one expected item in 150. `case-study` (a benefit, "could be a good conversation starter", not a step) is still not proposed, so the rule does not cover every idle remark. The `target` labels I wrote for the new notes expect the speaker, but the model leaves the target blank because the step is the user's own; the unchanged rule fails the same way, so `target_wrong` is not meaningful for these notes. `g55-neg-declined` returns a kept completed item in every run on both rules (the #41 future-promise wording matches "would"); it is not a model proposal. One model, one day, 3 to 5 runs per note.

**Not claimed.** No browser check (no UI change); no live check of how a user reacts to a ticked idle-remark item. A suggestion-only default (unticked) would be a separate change.
