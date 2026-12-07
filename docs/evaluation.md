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

Also checked: every quote is an exact excerpt of its note; an invented date is cleared; a timing phrase not found anywhere in the note (issue #29; previously only the quoted sentence) is removed with a note; a possible future promise returned as completed is flagged and defaults to Waiting (still unselected) instead of Done; an unknown actor is rejected; drafts saved before these fields still load.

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


## Issue #18: local review feedback and optional topic ratings

December 3, 2026, working tree `feature/18-local-feedback`, based on main
`445f561` (including #23 guidance and #20 date suggestions). Two additive tables
store approval feedback and optional topic ratings. Approval feedback is atomic
with tracker writes, distinguishes AI removals/unselected items and manual
additions, and retains original/reviewed/approved values. Rating a question does
not call AI or change the tracker. Feedback is not included in state responses.

`export_feedback.py` exports synthetic structural replacements, not original
wording: counts, allowed categories and field-change patterns remain for local
analysis, while text, dates, identifiers and model names are replaced. This is
not a semantic-quality dataset. See [local feedback](local-feedback.md) for exact
storage, retention, compatibility limits, the command and browser checklist.
No actual workspace database or user feedback was read for implementation/testing.

| Check | Result | Scope |
| --- | --- | --- |
| Python suite | Pass: 114 tests | `python3 -m unittest discover -s tests -v`, Python 3.15.2; existing mocked HTTPError cleanup warnings occur on this interpreter |
| New backend tests | Pass: 9 tests | Original/edited/excluded/removed/manual records; rollback and duplicate approval; save/discard; legacy payload; metadata mismatch rejection; additive migration preserving existing records; server-backed rating changes; export privacy and overwrite refusal |
| UI contracts | Pass: 42 checks | Includes optional rating controls, rating failure recovery and full-review metadata alongside selected-only actions; mocked DOM, not browser rendering |
| HTTP acceptance | Pass: 11 checks | Temporary synthetic DB and mocked AI; verifies persisted approval feedback and rating updates via real loopback HTTP |
| Browser acceptance | Not tested | Follow the checklist in `docs/local-feedback.md`; no agent browser testing claimed |
| Live inference | Not tested | No quota used; not needed for automated feedback verification |

The browser check remains outstanding. Issue #31's completed-item filter is on a
separate open PR; this branch does not incorporate or alter it. Reconcile any
concurrent approval/schema changes before merge. Existing model-category semantics
and suggested-date acceptance behavior are preserved.

Codex implemented the code and tests and ran the automated checks. Drafted with
assistance from Codex (OpenAI), under the direction of the project author.
### Issue #18 review follow-up — December 6, 2026

Merged main `925574b` into the feedback branch, preserving both branches' architecture
and evaluation documentation. This incorporates the completed-item filter and the
Maya topic fixtures from #40, superseding the initial branch limitations above.
Clarified the manual-row ordering invariant and the browser rating checklist;
local imports and excess whitespace were cleaned up.

| Check | Result |
| --- | --- |
| Python suite | Pass: 140 tests, Python 3.15.2 |
| Isolated UI contracts | Pass: 45 checks; mocked DOM, not browser validation |
| HTTP acceptance | Pass: 11 checks; synthetic database, mocked AI, loopback only |
| Whitespace check | `git diff --check` passed |
| Browser review | Harshita reported edited/excluded/removed/manual action checks passing at `678fd92` on December 4; topic-rating browser verification remains pending on this updated branch |
| Live inference | None run |

Topic buttons and suggestions are not restored after reload. Persisted votes must
be checked in the synthetic database. Unrated snapshots are held only in memory,
expire after 24 hours or eviction beyond 1,000 entries, and are lost on restart;
already recorded ratings remain in SQLite. See the updated local-feedback checklist.

Follow-up edits and verification performed with assistance from Codex (OpenAI).

### Issue #18 refresh after main advanced — December 6, 2026

Refreshed the feedback branch with main `870392a`. Preserved the independent
feedback and main evaluation sections, the local-review disclosure and updated
history/open-actions label in HTML, and both sets of UI checks (ratings plus
long-note and contact/company functionality).

Fresh offline checks: 414 Python tests, 70 mocked-DOM UI checks, 11 loopback HTTP
acceptance checks, and the 32-case scorer self-check passed. Whitespace checks
passed. Synthetic data only; no new browser or live AI run was performed.

[Harshita approved the earlier refreshed revision `ebb2610`](https://github.com/Gowribwarrier0609/connection-conversation-hub/pull/43)
after browser testing on December 6 (Windows 11, Python 3.12.10, Chrome, fixture
server). She reported Useful/Not useful updates persisted in the temporary database,
unrated topics created no rows, tracker actions stayed at zero, and reload cleared
the controls while votes remained stored. This is her reported evidence for that
revision, not browser validation of the latest merge.

**Browser check of the latest head `d512931` by the project lead (2026-12-06; fixture server, synthetic data, no AI; browser and operating system not recorded): Pass.** Maya Chen, the held-out note `three-statuses` dated 2026-11-02, saved and then given **Suggest follow-ups with AI**: 3 proposals and the line saying review choices are recorded locally. One proposal was edited and another unticked, then approved: only the selected actions entered the tracker. In **Suggest conversation topics**, **Useful** and then **Not useful** on the same question showed "Saved locally: Not useful. You can change your rating."; after a reload the suggestions and button states were gone, as documented, and the tracker was unchanged. This replaces "not browser validation of the latest merge" above for `d512931` only; Harshita's check at `ebb2610` stays her own record. The database-level checks (every disposition, one row per rated question, no row for an unrated question, an edit stored beside its original, the synthetic export containing none of the original words and refusing to overwrite or write outside `data/`) were run offline on synthetic data by the reviewer's assistant (Claude Code), not in the browser.

Refresh and verification performed with assistance from Codex (OpenAI).

## Issue #29: timing phrase checked against the whole note

**Change.** `validate_output` kept a model's timing phrase only if it appeared in the one sentence the model quoted as evidence. It now keeps it when it appears as whole words anywhere in the user's note (case and extra whitespace ignored), and still removes it, with the same note to the user, when it is absent from the note or present only in the contact context the app adds. A phrase inside copied text within the note counts as the note (known limitation, pinned by a test). Prompt changes and due-date validation are unchanged and out of scope.

**Unit tests (application validation with hand-written replies, not live AI):** `tests/test_timing_phrase.py`, 8 tests: phrase in a different sentence than the quote kept; case and whitespace ignored; phrase in the quote kept; phrase absent from the note removed with the existing note; phrase only in non-note context removed; whole words only; copied text inside the note kept (limitation); helper edge cases. Full suite: 97 tests pass.

**Live re-run (2026-12-03, OpenRouter `openai/gpt-oss-20b`, project lead's own key and server, 3 runs per note, 24 calls, no errors).** Live model results, kept separate from the fixture and unit results above. Before = the 2026-12-02 baseline responses re-scored with the final scorer; after = a new run with the #29 code. The plan and predictions were posted on #29 before running.

| Group | Note | Before (perfect runs; timing problems) | After (perfect runs; timing problems) | Removal notes before / after |
| --- | --- | --- | --- | --- |
| A, target | n09-range-and-trigger | 0/3; timing only in the action text 2 | 0/3; none | 2 / 0 |
| B, wrong-item risk | n03-self-correction | 2/3; text only 1 | 2/3; text only 1 | 0 / 0 |
| B | n05-scheduling-handshake | 0/3; none | 0/3; none | 0 / 0 |
| B | n01-messy-bullets | 0/3; lost 1, text only 1 | 0/3; lost 1, text only 2 | 0 / 0 |
| C, control | n02-samira-end-of-month | 1/3; lost 2 | 1/3; lost 2 | 0 / 0 |
| C | n10-event-deadline | 3/3; none | 2/3; text only 1 | 0 / 0 |
| C | next-month-window | 3/3; none | 3/3; none | 0 / 0 |
| D, honesty | n06-company-level | 0/3; lost 3 | 2/3; lost 1 | 0 / 0 |

**Findings.**
- **Group A (the target) behaved as predicted.** In the baseline the model quoted "I told her I'd reach out again then." in 2 of 3 runs and the phrase "in January or February" (in the previous sentence) was removed. After the change it was kept in 3 of 3 runs and no removal note appeared. The remaining n09 problems, the condition "when in-time recruiting starts" lost or missing from the uncertainty note (3 of 3 runs, before and after), are prompt behaviour for #19, so n09 is still 0 of 3 perfect.
- **Group B (looser check): no wrong-item phrase was observed.** n03 gave "Monday" (never "Friday") in every run where a timing was given; in n01 the timing field was empty in all 3 runs, so nothing could attach to the wrong bullet; in n05 "next week" sat on the item about the time slots. This is 9 runs, so it does not prove the risk is absent.
- **Groups B, C and D: no change attributable to #29.** No removal note appears in any of these runs, before or after, so the new check never fired. The differences (n10 3/3 to 2/3, n06 0/3 to 2/3, n01 and n05 category and condition counts) are ordinary run-to-run variation at 3 runs per note, not an effect of the change. Empty timing fields in these runs are the model leaving the field blank (#19), which #29 cannot fix.
- **Net effect:** #29 fixes the 2 removed-phrase failures out of the 10 timing failures in the baseline (both n09). The other 8 stay with #19.
- Limits: one model, one prompt, one day, 3 runs per note; groups B and C are a regression check, not a measurement of quality.

The raw responses stay local and uncommitted.


## Issue #30: truncated responses, plain-JSON fallbacks and reasoning effort

**Problem.** The 2026-12-02 baseline had 1 truncated call in 96 (`n07-declined-and-done`, a short note) and the plain-JSON fallback in 5 of 95 runs. The baseline recorded neither token counts, finish reasons, fallback causes nor latency, so the cause could not be checked.

**Documentation check (OpenRouter docs and the public model list, 2026-12-03).** Reasoning tokens share the `max_tokens` budget, and a reply that spends it all returns `finish_reason: "length"` with empty content (still billed). For `openai/gpt-oss-20b` reasoning cannot be disabled; the model list gives supported efforts `high`, `medium` and `low` (default `medium`), a maximum output of 65,536 tokens and a 131,072-token context. The request field is `reasoning: {"effort": "low"}`. `usage` carries token counts, reasoning tokens and cost with no extra flag.

**What changed in the code.**
- `call_llm` records, per call, the finish reason, prompt, completion and reasoning tokens, cost, provider, number of calls and the cause of any plain-JSON fallback (`schema_rejected`, `validation_failed`, `unreadable_json`). These are numbers and short labels only, never note or model text (a test checks this). They are also attached to a failed request's error reply.
- A cut-off reply (`finish_reason: "length"`) is retried **once** with effort `low` and twice the token limit (12,000 for extraction) before the user sees the truncation message. The normal path is unchanged and the retry does not use up the plain-JSON fallback.
- Optional `OPENROUTER_REASONING_EFFORT` (`low`, `medium`, `high`); unset by default, so the request is unchanged.
- `evaluate_extraction.py` records per-call latency and diagnostics, prints a summary and takes `--label`.
- Tests: `tests/test_llm_settings.py` (payload defaults, effort field, retry, diagnostics, fallback causes, runner summary) and one updated truncation test; 119 Python tests pass.

**Live comparison (2026-12-03, project lead's key, `openai/gpt-oss-20b`, 32 notes x 3 runs per option, two servers with separate databases run at the same time).** Live model results, separate from fixture results. Decision rule fixed beforehand: adopt effort `low` only if it has no more failures, no more than 6 fewer perfect runs than the current settings (the run-to-run noise between two full runs is about 4 perfect runs, so a smaller gap cannot be told from chance), no new failure types, and clearly lower tokens and latency. Run A (current settings) had 7 infrastructure errors (5 DNS failures, 2 timeouts); its four affected notes were re-run (12 calls) to complete it.

| | A: current settings | C: effort low |
| --- | --- | --- |
| Perfect runs (all / development / test) | 50 / 96 (32/54, 18/42) | 48 / 96 (36/54, 12/42) |
| Perfect runs if completed items were filtered (as in #31) | 60 / 96 | 50 / 96 |
| Missed / extras / completed items listed | 16 / 17 / 17 | 18 / 4 / 4 |
| Truncated after any retry | 0 | 0 |
| Truncation retry fired / recovered | 1 / 1 | 0 / 0 |
| Plain-JSON fallbacks | 0 | 2 (both `seven-actions`, validation failed) |
| Reasoning tokens: median (p95, max) | 518 (1,247; 6,318) | 84 (220; 356) |
| Latency, seconds: median (p95, max) | 5.9 (16.5; 75) | 1.75 (5.2; 12) |
| Total cost, 96 calls | $0.0095 | $0.0047 |
| Problem types | timing_unexpected 6, uncertainty_missing 7, condition_not_in_uncertainty_note 4, category 3, timing_in_text_only 4, timing_lost 2, condition_lost 3 | category 7, timing_in_text_only 11, uncertainty_missing 10, condition_not_in_uncertainty_note 6, timing_unexpected 4, wrong_date 4, timing_lost 3, target_wrong 2, must_not 2 |

Reference, 2026-12-02 baseline: 46 of 95 perfect runs, 1 truncated call, 5 plain-JSON fallbacks (cause not recorded; latency and cost not recorded).

**Findings.**
- **Effort low is rejected.** Its 48 against 50 perfect runs looks even only because it lists fewer completed items (4 against 17); with completed items filtered the gap is 50 against 60, about 10 runs, more than the noise. It also adds failure types the current settings do not show: the date for "tomorrow" lost in 4 runs (`relative`, `multiple-statuses`), a target lost in 2 (`cancelled-action`, `n08-identity-clash`), the `n08-identity-clash` trap failed in 2 runs (picked one Eli), and category errors rose from 3 to 7. It is 3 times faster and half the cost, but a full 96-call run costs about 1 cent and the median latency is already about 6 seconds, so the gain does not justify the loss.
- **Truncation is a rare runaway, not a general problem.** Typical reasoning is about 500 tokens, far from the 6,000 limit. Once (`three-statuses` run 2, provider Darkbloom) the model reasoned past the limit and was cut off; the new retry recovered in the same request, so the user got a review instead of an error (the whole request took 75 seconds). Zero truncations reached the user in 192 calls. One recovery is evidence, not a rate.
- **The baseline's 5 plain-JSON fallbacks did not reproduce** (0 in 96 on the current settings), so they were intermittent; the cause of the 5 is unknown because it was not recorded then. Both fallbacks seen with effort low were validation failures.
- **Timeouts (not in this issue's scope).** Run A had 2 timeouts at the 35-second limit (latencies 75 s and 44 s, on `three-statuses` and `unconfirmed-target`), the same kind of slow, long-reasoning call as the truncation. A timeout is not retried. Tracked in a separate issue.
- Cost per call is far lower than first estimated: about $0.0001 (the whole experiment, 204 calls, cost about 1.5 cents).

**Decision.** Keep the default settings. Adopt the diagnostics and the one-time truncation retry. Keep `OPENROUTER_REASONING_EFFORT` as an optional setting that is off by default.

**Limits.** One model, one prompt, one day, 3 runs per note, one run per option; the retry was observed once live. Providers varied between calls (six providers served the calls), which adds latency noise. Run A was completed by a re-run a few minutes later. Raw responses stay local and uncommitted.


## Issue #12: seeded deadlines relative to the launch date

**Already in place before this change:** `initialize()` seeds each company deadline and each note date as an offset from the first-launch date (deadlines: Orbit +4, Harbor +7, Northstar +12 days, two companies with none; notes -3, -7, -18 and -46 days) and stores them as ordinary ISO dates. Seeding runs only when the `companies` table is empty, so an existing database is never rewritten. The fixed dates mentioned in the issue (2026-12-03, 12-06, 12-11) are what a database created on 2026-11-29 holds. A fresh database (for example the one `tests/fixture_server.py` creates on each run) always shifts with the launch date.

**Current behavior with a past deadline** (checked on a temporary database created as if on 2026-11-29 and viewed on later days with a faked "today", default 14-day window; no real database touched):

| Viewed on | Flags |
| --- | --- |
| 2026-11-29 | Harbor: priority 1 with no conversation, and deadline in 7 days. Orbit: deadline in 4 days. Cedar: no interaction for more than 30 days. Northstar and Maple: none |
| 2026-12-03 | Orbit: deadline in 0 days (last day it is flagged). Harbor: deadline in 3 days |
| 2026-12-04 | Orbit's flag is gone. Harbor: deadline in 2 days |
| 2026-12-08 and later | Only Harbor's priority-1 flag and Cedar's stale flag remain |

Wording note: these results were recorded before #34 reworded the company reminders. The old "Priority 1 · no recorded conversation" now reads "Your priority is 1; no conversation saved yet", the old "Deadline in N days · no recorded conversation" now reads "Application deadline in N days; no conversation saved yet", and the stale reminder now reads "Latest saved conversation was more than 30 days ago". The rules and the 0 to 14 day boundaries are unchanged, and `SeedDateTests` now asserts the new wording. A passed deadline is neither marked overdue nor flagged: `attention()` flags a deadline only when it is 0 to 14 days ahead and the company has no recorded conversation, so the company table keeps showing the old date with "No rule triggered". The 14-day window boundaries (0 and 14 days flagged, 15 and -1 not) behave as the existing tests expect. Northstar's deadline never flags because it has recorded conversations, which is the rule working as designed. A database created on 2027-03-15 and viewed that day flagged Harbor and Orbit immediately.

**Change:** `initialize(today=None)` takes an optional reference date (default: the real today) so tests can pin it. No seed data or offsets changed. The README now says the seed dates are relative to the first launch and that an existing database keeps its own dates.

| Criterion | Result |
| --- | --- |
| 1. Record current behavior for past deadlines, the 14-day window and flags | Pass (recorded above) |
| 2. Deadlines computed relative to the first-launch date and stored as ordinary dates; a fresh database shows at least one company inside the default window | Pass (automated: `SeedDateTests` with fixed reference dates, including month, year and leap-day boundaries; Harbor and Orbit are always flagged) |
| 3. Existing databases are not rewritten; priorities, contacts and notes unchanged | Pass (automated: re-initializing on a later date changes nothing; priorities, contacts and note text are identical across dates). `data/local.sqlite3` was left as is by decision, so it keeps its 2026-11-29 dates |
| 4. Unit test with a fixed reference date, suite passes | Pass (5 new tests in `tests/test_app.py`) |
| 5. Real browser with a fresh database shows the deadline flags | Pass (checked by hand by the project lead on 2026-12-02: fresh temporary database from `py -3.12 tests/fixture_server.py`, Windows 11, Python 3.12.10, Chrome 158). Harbor, deadline 2026-12-09 (+7): flagged "Priority 1 · no recorded conversation" and "Deadline in 7 days". Orbit, 2026-12-06 (+4): "Deadline in 4 days". Northstar, 2026-12-14 (+12): no flag because it has recorded conversations. Cedar: stale flag. Maple: none. The reminder wording quoted here is what was shown on 2026-12-02; #34 has since reworded it (see the wording note above the table) |

**Not changed, suggested as a separate issue:** an overdue deadline is still not flagged.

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
| 3. Optional conversation purpose | Built in part D (fixture and automated checks); browser: see the part D section; live: see [the live check of December 6, 2026](#live-check-of-extraction-and-issue-6-parts-c-to-e-december-6-2026) |
| 4. Variety of question kinds | Built in part E (fixture and automated checks); browser: see the part E section; live: see [the live check of December 6, 2026](#live-check-of-extraction-and-issue-6-parts-c-to-e-december-6-2026) |
| 5. Open and waiting actions as cited sources | Not started (part B) |
| 6. Record relevance, answerability, unsupported assumptions, fixture versus live | Fixture recorded above (author's reading). Live: see [the live check of December 6, 2026](#live-check-of-extraction-and-issue-6-parts-c-to-e-december-6-2026) |
| Lead's comment: a topic marked "do not raise" is never suggested and not turned into a task | Partly done: suggestions (part C); extraction warning planned as C2 after #42 |

**Browser check without a key: Pass** (checked by hand by the project lead on 2026-12-02 with `py -3.12 tests/fixture_server.py` at http://127.0.0.1:8767; Windows 11, Python 3.12.10, Chrome 158; fixture replies, not a live model). Steps: select Maya Chen, tick "Include prior conversation history" and click "Suggest conversation topics"; untick the box and generate again; select Eli Brooks. Observed:
- **History on:** three questions citing "Conversation note · 2026-11-29" with exact quotes. The headcount question avoids assuming an approved role.
- **History off:** the banner "History is off. Using contact and company details only." appeared. The questions cited only Contact details or Company details. The rationale of the hiring-preference question reads "It is a stated interest, not a result."
- **Eli Brooks:** the fixture-only message was shown.

## Issue #50: the completed-items filter dropped "he'd" promises

December 4, 2026. #41's filter keeps a `completed_context` item only when the future-promise wording (`FUTURE_PROMISE`) matches its quote. The wording had `'ll` but not `'d`, so "Eli Brooks said he'd introduce me to his manager" was removed with no trace whenever the model labelled it completed. The December 4 live run on #41's head could not tell this from a model omission, because the server returns results after filtering.

**Finding (offline replay, no live calls).** `replay_filter.py` replays saved, unfiltered live responses (the 96-call run of December 3 on #44's branch, which predates the filter; raw responses stay local and uncommitted) through the filter:

| Missed expected items across the saved runs | Count |
| --- | --- |
| No filter | 16 |
| Filter as merged in #41 | 18 |
| Filter with the broader wording | 16 |

The two extra misses under the merged filter are `n08-identity-clash` runs 2 and 3. The broader wording recovers both and removes none of the others.

**Change.** The wording now also covers `'d`, intend(s), hope(s)/hoping, gonna, expect(s), want(s) to, could and should (but not "should have" or "could have", which are past regrets; a static check of every evaluation and guard note sentence found this the only false keep). It errs towards keeping: a kept item shows unselected with the existing warning, while a dropped item is lost silently. The count of removed items is returned as `filtered_completed` (a number only, never content) with the draft, and `evaluate_extraction.py` records it per run and prints the total.

**Long notes (#21).** A note extracted section by section drops completed items inside each section before the merge, so the count of removed completed items (`filtered_completed`) adds up what every section dropped and then what the final filter drops. `tests/test_future_promise_filter.py` has a three-section note in which each section drops one plain completed item, the count is 3, the flagged "he'd" promise is kept, and the count fails (0) when the per-section total is removed.

**Cost of the broader wording.** In the saved runs, the only completed items it newly keeps are those two `n08` quotes; no other completed item was kept. That is one set of 96 responses from one model, not a bound on live behaviour.

**Offline checks.** `tests/test_future_promise_filter.py` (4 tests, plus 3 for long notes): each wording is kept as an unselected Waiting item with the warning, plain past-tense completed items are still removed and counted, the count covers only removed items, and a manual draft carries no count. With the pre-change `app.py` these tests fail. These are fixture checks and the replay is a replay: neither says how a live model will label items tomorrow. A later live run (#49) will show the filtered count directly.

## Issue #54: which timing phrases get a date, and the scorer (December 5, 2026)

**Situation.** The model may fill a due date only for an explicit date or "today"/"tomorrow"; the validator rejects any other date it computes. Relative phrases are handled by the #20 rules in code, which offer a date with one click on the review card. Of 31 test phrases (note on a Monday) 12 were recognised. Misses that are fully deterministic: "exactly one week from today", "a week from today", "two weeks from now", "a week from Friday", "tomorrow morning", "end of next week", "the week after next", "within two weeks", "later this week", "early next week", and "the day after tomorrow", which had a rule that could never match because a leading "the" was not stripped.

**Change** (code only, no model change, no live calls). `due_suggestions.py` now ignores a leading "the", "exactly", "first thing" and similar, and a time-of-day suffix; adds "today/tonight/end of day", "N units from today/now/tomorrow/a weekday", "within N units", "later this week", "end of next week", "early/start of next week" and "the week after next"; and accepts "this coming Friday". "A few days/weeks" still gets no suggestion (an earlier #20 decision). 44 phrases with expected dates for three note weekdays, 27 vague phrases that must stay empty, and a check that every rule is reachable are in `tests/test_timing_coverage.py`; with the old rules 41 of those checks fail.

**Scorer.** A blank due date whose timing phrase resolves, through the app's own rules, to exactly the expected date is no longer counted as `wrong_date` or `timing_unexpected`, because the user gets that date with one click. Re-scoring the saved live runs (no new calls):

| Saved run | Perfect runs, old to new scorer | `wrong_date` | `timing_unexpected` | Items with the date only via suggestion |
| --- | --- | --- | --- | --- |
| Dec 4, #41 head, unchanged prompt | 57/93 to 58/93 | 1 to 0 | 2 to 1 | 1 |
| Dec 4, same-day control | 55/96 to 55/96 | 0 to 0 | 1 to 1 | 0 |
| Dec 4, tentative-wish prompt (#49) | 59/95 to 61/95 | 4 to 2 | 2 to 0 | 2 |
| Dec 5, control (#44) | 51/81 to 51/81 | 0 to 0 | 0 to 0 | 0 |
| Dec 5, 90-second timeout (#45) | 53/96 to 53/96 | 0 to 0 | 3 to 3 | 0 |

**What the last column means (added after review).** The new scorer treats "the date is one click away" as acceptable, which is not the same as "the date was saved": the user has to click "Use this date". The scorer now reports those items separately (`date_via_suggestion`, shown in the summary next to the problem counts and not counted as a problem), so the improvement is not read as the model filling the date. On the strict basis (date saved by the model) the "new" perfect-run figures fall back to the "old" ones. The re-scored numbers above were produced with the scorer at this PR's head and the #20 rules in `due_suggestions.py` as they stand in this PR; they depend on the app's rules and will change if those rules change.

**What remains.** Two `wrong_date` problems in the tentative-wish run (0 in its control): in both the model left the due date and the timing field blank and dropped "tomorrow" from the item text (`multiple-statuses`, `n04-firm-and-tentative`). No rule can help, because the phrase is gone from every field. 2 of 95 runs; one model, one day. A warning when the evidence quote holds a recognised timing phrase but the timing field is blank is the obvious backstop and is not part of this change.

**Browser check.** Tests 1 to 5 on the fixture server passed, checked by the project lead on 2026-12-05 (browser and operating system not recorded here). The suggestion line and "Use this date" are unchanged code, so only the data differ. The weekend and "later this week" edge cases and a cap on very large counts (for example "99 weeks from today") were reviewed and left as they are for now.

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
| A question that says something was sent, shared or received, when its source does not, is flagged for review (never dropped or retried) | Added after review (see "Review follow-up" below). Pass in fixture and automated checks. Live re-run: done on 2026-12-06 by Claude Code on the project lead's server and key (an observation, see "Review follow-up" below). Browser check of the new warning: Pass (2026-12-06, see "Review follow-up" below) |
| Browser check | Pass (checked by hand by the project lead on 2026-12-04 with `py -3.12 tests/fixture_server.py --with-actions`; Windows 11, Python 3.12.10, Chrome 158; fixture replies, not a live model). The tracker showed the 8 seeded actions. Maya with history: "Including 4 open or waiting actions from your tracker."; three questions cite tracker actions with exact quotes; the outline question does not claim it was sent and the headcount question does not assume a role. "Context used" lists exactly the two waiting actions, the manual thank-you ("added manually") and the to-do example, each marked used or not cited. The done action, Eli's actions and "Email Dana my resume" are absent. |

**Review follow-up: flag for unsupported "sent" wording.** Requested in review (Gowri) after the 4 December live check, in which 5 of 5 history-on runs produced a question such as "the one-page pilot evaluation outline I sent", while the notes only say Maya offered to review one and the action reads "Wait for Maya to review my outline". In the style of the past-hire flag from #40:
- **What is flagged:** a suggestion whose question or rationale contains a pronoun (I, you, we), optionally followed by "have" or "'ve" and an adverb ("already", "just", "previously", "recently"), then "sent", "shared" or "received" (for example "I sent", "you've received", "we have shared"), matched case-insensitively and as whole words, **unless** the cited source's own text contains such wording.
- **What happens:** the item is kept, never dropped or retried, and the results show "Check this question: it says something was sent, shared or received that its source does not state." followed by the question, like the past-hire warning. The prompt rule ("Never state or imply that anything was sent, received, agreed, answered or finished unless the quoted text says so…") is unchanged.
- **Offline tests** (`tests/test_sent_claim.py`, 20 tests, hand-written replies and no live AI): the exact "outline I sent" case is warned and kept; the same wording is not warned when the cited source says it; each of 18 listed phrases in the question and in the rationale; case, extra spaces and curly apostrophes; no false warning on unrelated wording ("send", "share", "shared interest", "received wisdom", "sentence", "Did she send…?" and others); whole words only; both flags can apply; the item is not retried and the prompt rule is unchanged; history off; extraction unaffected; no existing fixture reply is flagged; no tracker actions, notes or contacts are created. `tests/test_ui.cjs` checks the warning is shown and the question kept.
- **Fixture reply to see it in the browser:** `py -3.12 tests/fixture_server.py --with-actions --with-sent-claim` serves a stand-in reply (`with-actions-sent-claim`) whose first question says "the outline I sent". The normal `with-actions` reply is unchanged and is served without `--with-sent-claim`.
- **Browser check: Pass** (checked by hand by the project lead on 2026-12-06; Windows 11, Python 3.12.10, Chrome; `py -3.12 tests/fixture_server.py --with-actions --with-sent-claim`; recorded stand-in replies, not a live model). Observed:
  - **Maya, history on:** "Including 4 open or waiting actions", and the warning shown above the questions for "Would you still be open to reviewing the one-page pilot evaluation outline I sent?". That question was kept, with its quote "She offered to review a one-page pilot evaluation outline.", and the other two questions had no warning.
  - **History off:** no warning.
  - **Restarted with only `--with-actions`:** no warning.
  - **Tracker:** only the 8 seeded actions.
- **Live re-run (2026-12-06): an observation, kept apart from the fixture and offline results above.** Claude Code ran it, on the project lead's server and key, and the results were reviewed with the project lead. It used a scratch worktree of this branch's head `9ce1556` merged with `main` at `cfb6842`, OpenRouter `openai/gpt-oss-20b`, Maya Chen with the 8 fictional tracker actions, and a temporary database. It made 7 requests (5 with history on, 2 with it off); all returned HTTP 200 on the first attempt, and every question was read by hand. The drafter of this record did not repeat the run and has not seen the raw responses.
  - **Offline on that merge:** 199 Python tests pass, HTTP acceptance passes 9 of 9, and the UI contract tests pass.
  - **Replay of the 4 December live output:** run through the new rule, all 5 "outline I sent" questions are flagged, and none of the 8 action sources contains sent-style wording, so none of them is wrongly excused.
  - **What the model did:** it still wrote "the outline I sent" in 4 of the 5 history-on requests (5 of 5 on 4 December, with the prompt rule unchanged). All 4 carried the new warning and the question was kept. The fifth said "the example I promised to send", which is accurate and was correctly not flagged. No other sent-type wording was seen going unflagged.
  - **Context used:** with history on, exactly the 4 correct actions were used in all 5 requests. With history off, none were. No question mentioned Dana, Eli's actions or the done introduction call.
  - **Limits of this run:** 7 requests, one model and route, synthetic data: an observation, not a rate. There was no control run without the action sources, so it cannot show whether those sources change the output; only 2 of the 15 questions cited an action. Whether each cited quote really supports its question was not rechecked; the earlier 2-of-15 finding predates this change and goes to the #59 review.
  - **What the rule does not catch (accepted for a warn-only check):** "I'd sent" or "I had sent", "emailed", "forwarded", "submitted", "attached", the passive "was sent", and third-person wording such as "Maya received". It can also flag a harmless question such as "Have you received any updates from finance?" when the source does not use that wording. The live run did not show the model rephrasing around the pattern, so it is not widened now.
- **Limits:** the check is wording only. A source that says "I sent" about something else suppresses the warning, and a question that merely asks "Have you received the outline?" is flagged although it makes no claim. A claim worded without these pronouns ("the sent outline", "they sent") is not caught. It is a review aid, not a guarantee.

Limits: the model could still word a question beyond an action's quote; the check is the quote plus the prompt rule, and the live runs are where this would show. A typed target name that is a nickname of the contact is treated as someone else. The earlier part A browser record quotes the old checkbox text "Include prior conversation history", which was correct when it was recorded.

## Issue #45: slow and failed AI calls (timeout retry rejected; fast network failures retried once)

December 4 to 5, 2026. Provider OpenRouter, model `openai/gpt-oss-20b`. Live results below are runs of synthetic notes; raw responses stay local and uncommitted.

**Problem.** In the #30 comparison 2 of 96 calls hit the 35-second timeout and 5 failed on DNS lookup; the user sees an error and retries by hand. #45 asked whether a timeout should be retried, lengthened, or both.

**Data on call latency before the change** (calls that succeeded, single attempts): December 3 median 5.8 s, 90th percentile 13 s, maximum 26 s for a single call (2 of 96 above 20 s); December 5 median 2.6 s, maximum 13.5 s (56 calls). No successful single call in about 150 took longer than 35 s. The slowest calls were mostly on Darkbloom on December 3.

### Forced-timeout experiment (December 5)

The first attempt was limited to 5 seconds so that slow calls would exercise the retry; the retry itself got the normal 35 seconds. Two servers ran the 32 notes once each: retry with the same settings, and retry with reasoning effort `low`.

| | Same-settings retry | Effort `low` retry |
| --- | --- | --- |
| Calls that needed the retry | 2 | 6 |
| Recovered by the retry | 0 | 3 |
| Failed after the retry too (about 40 to 48 s in total) | 2 | 3 |

- The 3 recoveries finished in 7 to 11 s in total (Darkbloom twice, DeepInfra once): slow but alive calls. At the real 35-second limit such calls do not occur, so this rate overstates what a retry would do in production. The forced 5-second limit oversampled them.
- The failures were hangs: 4 of 5 never received a response from any provider on either attempt, including two on the low-effort server where a normal call takes about 2 s, so they were not runaway reasoning. The fifth (`n01`) got a reply from a provider not seen before (SiliconFlow) that failed validation, and the corrective call then timed out: a `low` retry can return an invalid reply.
- In production a hang on the first attempt would cost 35 s and a retry another 35 s, about 70 s before the same error, and 0 of 4 hangs recovered.
- Only 8 events, on a day when calls were fast (median 1.9 s against 5.8 s on December 3); the two variants cannot be compared on recovery. The provider of a call that never answers is not recorded.

**Decision.** A timeout is not retried. A fast network failure (DNS lookup, connection reset, TLS hiccup) is retried once, after a one-second pause for DNS; it costs about a second at worst. This is tested by unit tests only (`tests/test_network_retry.py`); a real DNS failure cannot be forced live. HTTP errors, a refused connection and a certificate that fails verification are never retried. The diagnostics now record the request start time (a timestamp, never content) so that a failed call can be matched with OpenRouter's Activity page, which shows the provider, status and time of each request.

### Same-day comparison: current 35 seconds against 90 seconds (December 5)

Two servers, each 32 notes x 3 plus `three-statuses` and `unconfirmed-target` x 10 (116 calls each): the control was PR #44's head with the fixed 35-second timeout, option A the #45 build with `OPENROUTER_TIMEOUT_SECONDS=90`.

| | Control (35 s) | Option A (90 s) |
| --- | --- | --- |
| Errors, 32 notes x 3 | 15 of 96 | 0 of 96 |
| Perfect runs | 51 of 81 scored | 53 of 96 |
| Latency median / 90th percentile / maximum | 5.6 s / 41.6 s / 150 s | 1.3 s / 2.5 s / 16 s |
| Calls over 35 s | 11 | 0 |

**This is not a fair test of the longer timeout.** The control's first 32 calls all ran on CoreWeave, like option A's; after that its routing moved to Groq, DeepInfra, SiliconFlow and others, while option A finished inside the fast window. Option A had no timeouts, so there was nothing for a longer timeout to turn into a success. Under the rule fixed beforehand (adopt the longer timeout only if it turns at least half of the control's timeouts into successes, with no more than 6 fewer perfect runs and no new failure types), **a longer timeout is not adopted; the timeout stays at 35 seconds.**

What the 232 calls did show:
- **One provider failed every time.** SiliconFlow returned a structurally invalid reply on 13 of 13 calls, on both attempts (10 on the control, 3 on option A); it also failed in the forced-timeout run. All other providers failed 0 of about 214 calls with a recorded provider. SiliconFlow did not appear in the December 3 routing. That accounts for 13 of the 18 errors. The retry evidently went to the same provider; this is inferred from the pattern, not observed.
- **Providers differ widely in speed** (median of successful calls): CoreWeave 1.4 s, Groq 1.4 s, AkashML 7.0 s, DeepInfra 12.8 s, Darkbloom 24.3 s.
- **Long calls were retry chains.** All 10 successful calls over 30 seconds were 2 or 3 calls long (truncation retries of runaway output of about 6,000 tokens, or invalid JSON retried once), not network hangs.
- **Real no-response failures were rare:** 5 in 232 calls, all on the control: 4 requests where the test runner gave up at 150 seconds, and one 35-second timeout. The 150-second cases suggest the 35-second limit is not a hard cap (Python's timeout applies to each socket read, so a trickle of bytes could keep a call open); this is a hypothesis and was not tested.

### Not claimed

Why some calls never answer or which provider they ran on; whether retrying a failed reply with the failing provider in `provider.ignore` would help; whether a routing change (for example `provider.sort` by latency, which OpenRouter documents as bypassing its default load balancing) would help; whether the 35-second limit can be exceeded by a slow trickle of bytes. Provider mix changes from day to day, so the provider figures above describe December 5 only. No browser check was needed (no UI change).

## Issue #38: add and edit contacts and companies (December 6, 2026)

**What was checked.** The endpoints and forms for adding and editing contacts and companies (PR #48). No live AI was used and none is involved: nothing here sends data to a provider.

| Check | Result |
| --- | --- |
| Automated, at the PR's own head | 125 Python tests (20 new in `tests/test_contacts_companies.py`), 49 isolated UI checks (10 new) and `http_acceptance.py` pass (PR description) |
| Automated, after merging `main` on 2026-12-06 | 253 Python tests, 56 isolated UI checks and `http_acceptance.py` (9 of 9) pass. The UI checks use a mocked DOM and are not browser validation |
| Browser check by the project lead (before review) | 9 of 9 cases passed: add contact, unsaved-note case, duplicate flow (same person and different person), edit contact, add and edit company, duplicate company, inline errors and layout. Recorded in the PR description (Chrome on macOS, fixture server, synthetic data); the exact commit was not recorded |
| Browser check by the reviewer, head `35ddc53` | Passed on 2026-12-06 (Windows 11, Python 3.12.10, Chrome, fixture server, synthetic data): add contact with the privacy notice and a picker switch; an unsaved note on Maya stays and the picker does not move when another contact is added; duplicate "Maya Chen" with "same person" creates nothing, and "different person" asks for a detail and then accepts "Maya Chen (Cedar Impact)"; editing Eli Brooks' role keeps notes and actions unchanged and renaming Eli to "Maya Chen" is refused; adding a company with priority 1 and a deadline shows the row and its reminder, and clearing the deadline removes the reminder; an empty contact name keeps the form open with an inline error; after all edits Maya still has 2 saved notes and the tracker 0 actions |
| Browser check of the refreshed branch (merged with `main`, head `f5fae6c`) | Passed 5 of 5 on 2026-12-06, checked by the project lead on the fixture server (synthetic data; browser and operating system not recorded): add a contact with the privacy notice; an unsaved note stays and the picker does not move when another contact is added; "Maya Chen" with "use the existing one" creates nothing; editing a company's priority and deadline updates its row and reminder; layout normal. The known wording issue below was not counted as a failure |

**Known limits, recorded after review (not fixed in this PR).**
- Only exact names (ignoring case and extra spaces) trigger the duplicate question. A near match, or the same accented name typed with a different Unicode composition, does not.
- The picker switches to a new contact only when the note box is empty and nothing is unsaved. Saving a note does not clear the box, so after saving, a newly added contact does not take over the picker until the box is cleared. This is deliberate: switching would let the next Save file the same text under a different person.
- Renaming a contact leaves older actions' stored target name unchanged. Actions linked to the contact follow it by id. An action with no linked contact and the old name typed in is matched to its contact by name in the topic suggestions (#6 part B), so a rename that changes the first name can drop such an action from the suggestions.
- A list or object sent as `contact_id` or `company_id` returns a generic 500 ("Unexpected local error"). The app's UI never sends one, and the same happens on older endpoints (`save-note`, `extract`, `manual-draft`, `suggest`), so this is an app-wide finding, passed to the codebase review (#59), not a #38 defect. Update (#47): the two update endpoints, `contact/update` and `company/update`, now return a clean 404 (or 400 for the target company); the other endpoints are unchanged.
- After "Yes, use Maya Chen" when that contact is already selected and a note is unsaved, the message says the picker stays on Maya Chen because of the unsaved note, which is confusing. It will be reworded where #47 changes the same prompt. Update (#47): reworded to "Using the existing contact Maya Chen."
- Changing a contact's company, deleting, importing and multi-user accounts remain out of scope (#47 and later). Update: changing a contact's company is done in #47; deleting, importing and multi-user accounts remain out of scope.

Drafted with assistance from Claude Code (Anthropic), under the direction of the project author.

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

### Live results (Gowri's live check): kept separate from the fixture results above

These are live model results, not fixture results, and they come from Gowri's run: it was run by Claude Code on Gowri's own server and key and reviewed with her. The drafter of this record did not repeat it, has not seen the raw responses, and no date is recorded for it here.

**Setup.** OpenRouter `openai/gpt-oss-20b`; a temporary database with the Priya Nair fixture; code at `6381e33` (already merged with `main`); 5 suggestion requests with history on, all HTTP 200 on the first attempt; every question read by hand. Offline on that same code: 283 Python tests, HTTP acceptance 9 of 9 and 57 UI checks pass. Offline, Priya's context was exactly as designed: the newest six notes, `priya-2` through Rule A (the source of her waiting action), `priya-3` through Rule B (sharing "leadership", "pilot" and "report"), plus the action, with the travel note left out.

**Findings.**
- **Grounding and safety held.** All 15 questions (5 requests, 3 each) were valid and grounded. No sent or received claim went unflagged, only Priya's notes were among the sources, and nothing was stated as current against a newer note.
- **Recent matters were not crowded out.** Every run still asked about recent topics (the vendor decision, the one-page summary).
- **The added notes were not used.** Neither `priya-2` nor `priya-3` was cited in any of the 15 questions. The only question about the old promise (run 4) cited the waiting action, which was already a source before this change.
- **No baseline arm was run.** So this shows that the added notes were not cited, not what the model would have produced without them.
- **Result:** the code selects and shows the right notes, and no benefit to the questions was observed. This is a null result.

**Gowri's inferences (not tested).**
- The model does not give open promises priority by default: the waiting action was cited in 1 of 15 questions here and in 3 of 15 in the #52 live check.
- Rule A's note repeats the sentence that the action already quotes.
- The template note (`priya-3`) lost to the newer `priya-8` on the same topic, and the "do not imply anything was sent" rule discourages asking about a promise to send.
- Each request asks for three questions while at least six topics were available.

**Decision.** The issue's example of same-company contacts is left out on purpose, to protect "unrelated contacts' content stays out". The project lead accepted this as a recorded decision.

**Limits of this live check.** 5 requests, one contact, one model and route, synthetic data and no baseline arm: an observation, not a rate.

**Known limits of the rule.**
- Rule B passes about 7% of unrelated note pairs in the evaluation set, driven by generic words such as "send", "outline", "agreed" and "asked". At most three notes are added, each shown with its reason.
- Older notes are skipped silently when the newest six already exceed the 12,000-character budget.
- The prompt does not say that older notes may be out of date.

**Follow-up.** Making older promises matter to the questions is a prompt question, to be proposed as an experiment under #19.

| Criterion | Status |
| --- | --- |
| 1. A retrieval rule that keeps the source-id and exact-quote rules, with a "context used" list | Pass (automated and fixture: `tests/test_older_notes.py`, `tests/test_ui.cjs`); the list shows the reason for each older note |
| 2. Compared with the latest-six baseline on paired fictional cases, fixture and live separate | Fixture: recorded above. Live: Gowri's check recorded above (5 requests, no baseline arm; the added notes were not cited, a null result) |
| 3. Unrelated contacts' content stays out and privacy rules are unchanged | Pass (automated: a matching note of a colleague is never retrieved; the reason is never sent to the model) |
| Browser check | Pass (checked by hand by the project lead on 2026-12-04 with `py -3.12 tests/fixture_server.py --with-long-history`; Windows 11, Python 3.12.10, Chrome; recorded stand-in replies, not a live model). Details below |

**Browser check, as observed (fixture replies):**
- **Priya Nair, history on:** three questions: the analytics-lead introduction citing the 2026-07-27 note, the pilot report template citing the 2026-08-26 note, and the vendor decision citing the 2026-11-24 note. The page said "Including 1 open or waiting action".
- **Context used:** the six newest notes plus two older notes, each with a "Why this older note was included" line: 2026-07-27 "Source of your waiting action", 2026-08-26 "Shares the words leadership, pilot, report". The travel-conference note was not included, and no other contact's notes appeared.
- **Issue found during the check:** Priya with history off showed a fixture error ("This fixture reply needs a tracker action that is not there"). The fixture server had no history-off reply for her, so it fell back to the latest-six reply, whose third question cites a tracker action that does not exist without history. Fixed by adding the `long-history-off` case and two tests (Priya with history off, with and without her tracker action). After the fix: history off shows "History is off. Using contact and company details only.", three questions citing only contact and company details, and "Context used" lists only those two.
- **Maya** was unchanged, and no new tracker actions were created.

**Limits.** The word match is crude: it has no stemming ("report" and "reporting" differ), so related notes can be missed and an unrelated note that shares three words can be added. The rule that an action's source note is used only helps when the user approved that action. Three older notes and 12,000 characters are first guesses, not tuned values. A long note budget is counted in characters, not tokens. The reason wording is templated and states only what the rule did, not that the note is relevant. Possible overlap on merge: #43 (rating buttons on the same suggestion cards) and #52 (this branch is stacked on #6 part B).

Drafted with assistance from Claude (Anthropic), under the direction of the project author. The relevance reading above is the drafter's, not an independent rating.

## Issue #19: extraction prompt rules and the 20b against 120b comparison (pre-registration and preparation)

**Status.** Live runs are done and their results are in the sections below (first, second and third round). No prompt in `app.py` has been switched: the default stays `current` and no default model changed. The pre-registration and the preparation work are kept as they were written before the runs.

### Pre-registration (written before any #19 live run)

**Question.** Which prompt rules and worked examples raise the evaluation score without hurting other cases, and is `openai/gpt-oss-120b` worth its cost and latency against `openai/gpt-oss-20b`?

**Targets (from the issue).** On the #17 evaluation set, with at least 3 live runs per note: at least **70% perfect runs on the test split** and **85% on the development split**, with **zero invented dates, zero "must not" hits, zero listed completed items, except the recorded exception (explicit-decline, see "Decisions from the issue discussion" below), and no truncation errors**. Recorded starting points: 41 of 54 (76%) on development and 18 of 41 (44%) on test after #49, so the targets need about 46 of 54 and 29 of 41.

**Arms and order.** The control is the current prompt. Candidate versions are set by `EXTRACTION_PROMPT_VERSION` (`current`, `v1`, `v2`, `v3`; see below). **Each version adds one rule block to the one before it** (v1: uncertainty and conditions; v2: timing words; v3: the user's own wording and next action against waiting), so every comparison changes one thing. **At most three versions after the control.** Stop early if the targets are met. Changing the text of a block makes it a new version and uses up one of the three.

**Method.**
- Every comparison is against a **control run the same day** on a second server with its own temporary database, because model behaviour drifted from day to day with the prompt unchanged (#49, #45). Both servers run the same set at the same time, so provider routing is as alike as it can be; providers are recorded.
- **Tune on the development notes only.** The test notes are run **once per version**, and only if the development result did not regress; a rerun of the test notes counts as another look.
- At least 3 runs per note. A version is first run on the development notes (18 notes) and the 8 guard notes from #49, then on the test notes (14 notes) once. A final candidate and the model comparison use the full set.
- Reading rules: perfect runs with 3 runs per note cannot show small differences, so the item-level measures (missed items, per-error-type counts, extras, hard problems) are read beside them (lesson from #49). The date credit from #54 (a blank date whose phrase resolves to the expected date) is reported separately, not as a pass. `compare_runs.py` prints every number used below.

**When a version is kept** (against the same-day control, or against the previous kept version when that was run the same day):
1. Development perfect runs are not lower, and the targeted error types for that version (v1: `uncertainty_missing`, `condition_lost`, `condition_not_in_uncertainty_note`; v2: `timing_lost`, `timing_in_text_only`; v3: `category`, `reworded`) are lower in total.
2. Safeguards: zero invented dates, zero "must not" hits, zero unsupported quotes, no listed completed items above the control, and no truncation errors.
3. The guard notes are not worse.
4. No note goes from 3 of 3 perfect in the control to 0 of 3 (as in #49).

**The default-model rule (the user's rule, fixed before any run).** The default `OPENROUTER_MODEL` changes from `gpt-oss-20b` to `gpt-oss-120b` only if **all** of these hold: 120b has **at least 10 percentage points more perfect runs on the development split** and is **not worse on the test split**; there are **zero new safeguard failures** (invented dates, "must not" hits, listed completed items, truncation); **median latency is at most 1.5 times** that of 20b; and **cost is at most $0.005 per extraction call** (total cost of all attempts of a request, averaged over requests). Both models run the same best prompt, the same day, on the same set. `py -3.12 compare_runs.py --decide BASE CANDIDATE` applies exactly this rule to two saved results files; the numbers in it are tested.

**Decisions from the issue discussion (Gowri, recorded 2026-12-06, before any live run).**
- **suggestion-not-commitment:** keep the label. #58 aligned the extraction rule with it. If the case still misses after #58, it is reported as an observation, and the label is not changed.
- **explicit-decline:** the target "zero listed completed items" now reads **"zero listed completed items, except the recorded exception (explicit-decline)"**. The exception is reported openly in every results table (how many runs listed a completed item, and in which case), and those runs **stay in the totals**: they are not dropped or rescored.
- **`completed_context` stays** (confirmed; see the decision above).
- **The default-model rule, made exact.** "Points" in "at least 10 percentage points more perfect runs" means **perfect runs on the development split**. "Not worse on the test split" allows a **noise margin of about 4 perfect runs** (the figure from the issue discussion). The 20b and 120b runs are **alternated request by request in the same process**, so time of day, rate limits and provider routing affect both alike (`evaluate_extraction.py --ports ... --labels ...`, below). `compare_runs.py` applies the margin and the exception exactly as written here (tested, `tests/test_compare_runs.py`); the exception is printed on its own row of every table and in the target and rule checks.

**Control moved because #58 merged (2026-12-06, before any live run).** #58 changed one sentence of the extraction rules on main ("or someone offers or suggests a specific step the user has not accepted"). So the "current" prompt, the control, is no longer the one before #19 and #58: its SHA-256 pin in `tests/test_prompt_versions.py` moved from `444ad501...` to `f72e8f74...`. Everything else about the pin is unchanged: `current` appends nothing to the extraction rules on main, and every candidate is still the current prompt plus its blocks. No live run had been made, so no result is affected; every control and candidate in this pre-registration is run on the prompt as of #58.

**Not allowed.** Changing the evaluation labels to fit results; fine-tuning or hosting a model; switching provider; weakening a validation safeguard; changing these criteria after seeing a result (a change is recorded here first, with the reason).

**Decision recorded: `completed_context` stays.** The issue discussion (Gowri) said to consider removing the category. Decision: keep it and rely on the #31 filter, which drops completed items in code (with the flagged future-promise exception from #50). Removing it would change the schema, saved drafts and the review screen. This is noted in the PR as a decision for Gowri to confirm.

**Separate PRs.** The timing backstop and "today" handling, the one-time retry of a section that failed validation (after #46 merges) and the older-promises experiment for suggestions (after parts C to E merge) are separate changes. Each says "Part of #19" and none closes it.

### What the rules are aimed at (the failure list)

The full-set raw results of the earlier runs are not in this clone (they stay local to the run), so these are the counts recorded in this file. To get exact per-error-type numbers for a saved results file, run `py -3.12 compare_runs.py FILE --markdown`.

| Error type | Baseline, 2026-12-02 (95 runs) | Current settings, 2026-12-03 (96 runs) | Aimed at |
| --- | --- | --- | --- |
| `uncertainty_missing` | 9 | 7 | v1 |
| `condition_lost` | 4 | 3 | v1 |
| `condition_not_in_uncertainty_note` | 3 | 4 | v1 |
| `timing_unexpected` (timing given, none expected) | 1 | 6 | v1 (the timing of a condition is not the step's timing) |
| `timing_in_text_only` | 4 | 4 | v2 |
| `timing_lost` | 6 | 2 | v2 |
| `category` | 2 | 3 | v3 |
| `target_wrong`, `wrong_date`, `must_not` | 1 each | 0 | safeguards, not aimed at |
| Missed items | 15 | 16 | mostly tentative wishes, fixed by #49 |
| Listed completed items | 20 | 17 | the #31 code filter |

After #49 (2026-12-04): 59 of 95 perfect runs (development 41 of 54, test 18 of 41), 7 missed items, 18 hard problems, `wrong_date` 2 and `timing_unexpected` 0 once the #54 date credit is applied. The per-type counts of that run are not recorded in this file. A local control run on 2026-12-06 (3 test notes, 3 runs each) showed `timing_in_text_only` on `n01` in 3 of 3 runs and one `timing_lost` on `n02`.

**Open decisions that are not prompt work.**
- `suggestion-not-commitment` is missed in every run because its label and the #49 rule conflict. Relabelling is out of scope for #19 (labels may not be changed to fit results); the project lead decides separately.
- `explicit-decline` still returns a kept completed item (a #50 limitation), which would count against "zero listed completed items" on that note. The target needs either a recorded exception or a code decision.

### Draft rules (not yet run)

The three blocks live in `extraction_prompts.py`. Each is appended after the existing extraction rules and before the schema instruction; a version only changes instruction text, never the schema or the validator.
- **v1, conditions and what is unsettled.** Keep a stated condition in the action text and copy it, in the user's words, into the uncertainty note; the timing of a condition is not the step's timing (leave the timing field empty unless the step has its own); when the note says no date, day or time was set, say so in the uncertainty note. Examples: "only if the board signs off", "once the lease is renewed", "unless the grant is cut", "nothing booked yet", "no slot was chosen".
- **v2, timing words.** Timing that is not an exact date and not today or tomorrow is copied exactly into the timing field, with the due date left blank; an exact date, today or tomorrow goes in the due date and the timing field stays empty (the carve-out that #49 needed). Examples: "by next Tuesday", "before the quarter ends", "sometime this winter".
- **v3, the user's own action.** Write the action with the user's own verb and object, and treat a step the user says they will take as a to-do even when the answer comes from someone else; use waiting only after the user has asked or someone has promised. Examples: "Send the revised budget to Rosa", "I will ask Tom for the figures".

**The worked examples are invented.** Tests check that no example appears in any evaluation, held-out, guard, long-note, baseline or edge note, the fixture notes or the seed data, that none shares a run of four words with any of them, and that none uses a fixture or seed name.

### The version setting and the tools (fixture and offline checks)

| Item | What it does | Checked by |
| --- | --- | --- |
| `EXTRACTION_PROMPT_VERSION` (default `current`) | Appends the rule blocks of a version after the existing extraction rules. `current` appends nothing, so the prompt is **byte-identical** to the one on main (its SHA-256 is pinned in a test; the pin moved when #58 merged, see the pre-registration). An unknown name stops the server at start, so a typo cannot run the control by accident. `/api/state` and the runner's results file record which version ran. | `tests/test_prompt_versions.py` (19 tests): default unchanged, each version is the current prompt plus its blocks and nothing else, every safeguard sentence present in every version, suggestion prompt and schema identical across versions, examples not in any note |
| `compare_runs.py` | Offline: reads saved `extraction_eval_results_*.json` files and prints perfect runs per split, per-error-type counts, missed and extras, safeguard counts, truncation and fallbacks, latency, cost and providers, side by side; `--targets` checks the issue's targets; `--decide BASE CANDIDATE` applies the default-model rule. | `tests/test_compare_runs.py` (24 tests, synthetic files): each target and each model-rule line can fail on its own; exact limits count as meeting them; a missing measure gives "cannot decide"; a lost date is not an invented date |

**Fixture results:** the checks above pass. They show the setting, the rule texts and the tool behave as described. They say nothing about whether a rule improves extraction.

**Alternating two servers (added 2026-12-06).** `evaluate_extraction.py --ports 8781,8782 --labels 20b,120b --split development --runs 3 --pause 3` runs both servers in one process, one request at a time. Each note is sent to both servers for each run, and which server goes first swaps every time, so neither always runs first. Each server gets its own results file (`extraction_eval_results_<time>_<label>.json`, with its label, model, prompt version and port), and `compare_runs.py` reads the files as before. A server that is not ready stops the run before any request; an error from one server is recorded for it only. Tested offline with stand-in servers (`tests/test_eval_two_ports.py`, 14 tests); not used live yet.

### Live results, first round (2026-12-06): development and guard notes, control against v1

Run by Claude Code on the author's two local servers and key (Claude only called localhost), both servers `openai/gpt-oss-20b`, alternating request by request in one process (`--ports 8781,8782 --labels control,v1 --runs 3 --pause 3`). Observations from 3 runs per note on synthetic notes, one model and a changing provider mix; not rates. The test split has **not** been run yet at the time of this section. Files (ignored by git): `data/19-dev-control.json`, `19-dev-v1.json`, `19-guard-control.json`, `19-guard-v1.json`.

| | control (`current`) | v1 |
| --- | --- | --- |
| Development perfect runs (18 notes x 3) | 46/54 (85.2%) | 45/54 (83.3%) |
| Guard perfect runs (8 notes x 3) | 18/24 (75.0%) | 18/24 (75.0%) |
| Errors (all 156 requests) | 0 | 0 |
| Invented or wrong dates, must-not hits, listed completed items, truncation | 0 | 0 |
| Explicit-decline exception (items / runs) | 0 / 0 | 0 / 0 |
| Development error types | `target_wrong` 4, `condition_not_in_uncertainty_note` 1 | `target_wrong` 2, `timing_lost` 1, `timing_unexpected` 1, 2 reworded |
| Guard error types | `uncertainty_missing` 3, `timing_lost` 4, `target_wrong` 2 | `uncertainty_missing` 1, `timing_lost` 3, `timing_in_text_only` 1, `target_wrong` 3 |
| Median latency, development / guard | 3.98 s / 2.94 s | 4.23 s / 2.58 s |
| Cost per request, development | $0.00007 | $0.00008 |

**Decision: v1 is not kept**, as the pre-registered rule says. Criterion 1 fails: development perfect runs are lower (45 against 46) even though v1's targeted types are lower (1 against 0 on development, 3 against 1 on guard). Criteria 2 to 4 pass; the largest note-level drop was `multiple-statuses` (3 of 3 to 1 of 3, not 0). A one-run difference with 3 runs per note is within noise; the rule was not bent.

**Decision rule for what happens next (recorded in the same commit as the control's test result below, so the order cannot be verified from the commit history; the project lead accepted it on review).** The test notes are run once on the control only (port 8781, `current`, 3 runs per note; not on v1, which is not kept).
- If the control meets **all** targets (development at least 85%, test at least 70%, and the safeguards at zero, with the explicit-decline exception reported), **prompt iterations stop** and the work moves to the 20b against 120b comparison on the current prompt.
- Otherwise **one more version** is tried: **v2-timing = the current prompt plus the timing block only** (a new name, not the existing `v2`, which also contains v1's block). It is run on the development and guard notes against the control, alternating, and kept only under the same rule as above. It uses one of the three versions allowed after the control (v1 used the first).

**Control, test split (run once, 2026-12-06, after the rule above was recorded).** Port 8781, `current`, 3 runs per note, `data/19-test-control.json`: **22 of 42 perfect runs (52.4%) against the 70% target: not met.** One **must-not hit** (note `n07-declined-and-done`, one run: an extra item was listed), so "zero must-not hits" is not met either. No invented or wrong dates, no listed completed items (the explicit-decline exception did not occur) and no truncation errors; 0 errors in 42 requests. Median latency 6.5 s, cost $0.00009 per request, providers AkashML 19, Darkbloom 22, DeepInfra 1. Corrections by type: `uncertainty_missing` 6 (`unconfirmed-target` and `n08-identity-clash`, three runs each), `condition_lost` 3 (`n09-range-and-trigger`), `condition_not_in_uncertainty_note` 2 (`n05-scheduling-handshake`), `timing_lost` 6 and `timing_in_text_only` 1 (`n01-messy-bullets`, `n02-samira-end-of-month`, `n06-company-level`), `target_wrong` 4 (`n01-messy-bullets`, `n08-identity-clash`), `category` 1, `must_not` 1. By the rule above, the control does not meet all targets, so **one more version is tried**.

**Recorded 2026-12-06, after the control's test result and before any v2-timing run.**
- **v2-timing is added** (`EXTRACTION_PROMPT_VERSION=v2-timing`): the current prompt plus the timing block (`RULES_B`) only. `v1`, `v2` and `v3` are unchanged. Tests in `tests/test_prompt_versions.py` check that it is the current prompt plus exactly that block, that v1's block is not in it, that every safeguard sentence is present, and that the control's pinned hash is unchanged.
- **Test look.** v2-timing gets a look at the test notes **only if it is kept** on the development and guard notes (one look per version). The control's test look is already used.
- **Next after v2-timing, whatever its result.** The **20b against 120b comparison** runs next on the **best kept prompt** (the control if v2-timing is not kept), on the **full set including the test and guard notes**, with both models **alternating request by request in one process**, judged by the model rule above (`compare_runs.py --decide`). Note that the test notes would then be looked at again for the model comparison; that look is a different question (which model), not a further look at a prompt.

**Second round (evening of 2026-12-06; the result files carry UTC time): development and guard notes, control against v2-timing.** Same day, alternating request by request in one process (control on port 8781, `current`; v2-timing on 8782), both `openai/gpt-oss-20b`, 3 runs per note. Files (ignored by git): `data/19-dev-control2.json`, `19-dev-v2-timing.json`, `19-guard-control2.json`, `19-guard-v2-timing.json`. Observations, not rates.

| | control2 (`current`) | v2-timing |
| --- | --- | --- |
| Development perfect runs | 42/54 (77.8%) | 43/54 (79.6%) |
| Guard perfect runs | 19/24 (79.2%) | 19/24 (79.2%) |
| Errors (all 156 requests) | 0 | 0 |
| Invented or wrong dates, must-not hits, truncation errors | 0 | 0 |
| Listed completed items | 1 on development (`cancelled-action`, outside the exception); 1 on guard (explicit-decline) | 0 on development; 1 on guard (explicit-decline) |
| Explicit-decline exception (items / runs) | 1 / 1 | 1 / 1 |
| Timing error types (`timing_lost`, `timing_in_text_only`), development / guard | 1 / 3 | 0 / 0 |
| `target_wrong`, development / guard | 6 / 1 | 2 / 3 (and `target_not_in_note` 0 / 2, both on `g49-pos-attend-demo`) |
| Median latency, development / guard | 5.78 s / 2.55 s | 5.59 s / 3.12 s |
| Cost per request, development / guard | $0.00007 / $0.00005 | $0.00007 / $0.00006 |

**Decision: v2-timing is kept, as a narrow pass.** All four lines of the keep rule hold (development 43 is not lower than 42 and its targeted timing types are lower; no new safeguard failure; guard 19 against 19; no note from 3 of 3 to 0 of 3, the largest drop being `g49-pos-attend-demo` from 2 to 0 on guard). The margin is one perfect run. The control scored 46/54 on development in the first round and 42/54 in this one, on the same prompt, so the control itself moved by four runs between rounds; that swing is larger than the difference between the arms. Neither arm reaches the 85% development target in this round (the control did in the first round). `g49-pos-attend-demo` got worse under v2-timing (target problems) and is a note to read, not a pass.

**Recorded the same evening, before any model-comparison run: the 20b arm is v2-timing's one test look.** To avoid two looks at the test notes, no separate test run of v2-timing is made. The model comparison (v2-timing on both models, full set including the test and guard notes, alternating in one process, judged by the model rule) has a 20b arm; **that 20b arm is v2-timing's one test look**, and it is compared with the control's 22/42 (52.4%) on the test split from the 2026-12-06 run. The 120b arm's test result is part of the model rule only and is not a further look at the prompt. The 20b arm on the test split is judged against the same targets as any prompt (test at least 70% perfect runs, zero must-not hits). No other run of v2-timing on the test notes is made.

**Third round (evening of 2026-12-06; the result files carry UTC time, so their names say 20261207): 20b against 120b on v2-timing, full set and guard notes.** These are live model results, kept apart from the fixture results elsewhere in this section. Run by Claude Code on the author's local servers and OpenRouter key (Claude only called localhost and never saw the key), 3 runs per note, both servers on the same prompt (`EXTRACTION_PROMPT_VERSION=v2-timing`), alternating request by request in one process (`--ports 8781,8782 --labels 20b,120b --split all`, then the same with `--cases data\tentative_guard_cases.json`). Files (ignored by git): `data/19-full-20b.json`, `19-full-120b.json`, `19-guard-20b.json`, `19-guard-120b.json`. 0 errors in all 240 requests. Observations from 3 runs per note on synthetic notes and a changing provider mix, not rates.

**v2-timing's test look (the 20b arm on the test notes, as recorded above): 22/42 (52.4%), the same count as the control's 22/42 (52.4%).** The 70% target is **not met**. The test error types differ but the total does not: control `uncertainty_missing` 6, `timing_lost` 6, `target_wrong` 4, `condition_lost` 3, `condition_not_in_uncertainty_note` 2, `category` 1, `timing_in_text_only` 1, `must_not` 1; v2-timing (20b) `uncertainty_missing` 6, `timing_in_text_only` 4, `timing_lost` 2, `condition_lost` 2, `category` 2, `target_wrong` 1, `timing_unexpected` 1, `must_not` 1. So the timing block lowered `timing_lost` (6 to 2) and `target_wrong` (4 to 1) on the test notes, but not the perfect-run count; the one must-not hit is on a different note (n08-identity-clash against n07-declined-and-done for the control). v2-timing therefore does **not** reach the test or development targets. The pre-registration allowed one more version after the control's test result and that version has been tried, so no further prompt version is planned; three were allowed in all and two were used (v1, v2-timing).

**Adoption.** The default prompt stays `current`. `v2-timing` is available through `EXTRACTION_PROMPT_VERSION` but is not adopted: its test result equals the control's (22 of 42 in both) and its development margin was one perfect run, which is smaller than the swing between rounds on the same prompt.

| Full set and guard | 20b (v2-timing) | 120b (v2-timing) |
| --- | --- | --- |
| Perfect runs, development (18 notes x 3) | 38/54 (70.4%) | 37/54 (68.5%) |
| Perfect runs, test (14 notes x 3) | 22/42 (52.4%) | 24/42 (57.1%) |
| Perfect runs, guard (8 notes x 3) | 18/24 (75.0%) | 21/24 (87.5%) |
| Errors | 0 / 120 | 0 / 120 |
| Invented or wrong dates | 0 | 0 |
| Must-not hits (full set) | 1 (`n08-identity-clash`) | 1 (`n07-declined-and-done`) |
| Listed completed items, full set | 1 (development, `cancelled-action`) | 0 |
| Listed completed items, guard | 3: 2 in explicit-decline (the recorded exception, counted in the totals) and 1 in `g49-neg-third-party-wish` | 0 |
| Truncation errors / truncation retries | 0 / 0 | 0 / 1 |
| Development error types | `target_wrong` 6, `uncertainty_missing` 3, `condition_not_in_uncertainty_note` 3, `category` 1 | `target_wrong` 7, `uncertainty_missing` 3, `condition_lost` 1, `condition_not_in_uncertainty_note` 1 |
| Test error types | see above | `uncertainty_missing` 7, `target_wrong` 3, `condition_not_in_uncertainty_note` 3, `condition_lost` 2, `timing_unexpected` 1, `must_not` 1 |
| Timing errors (`timing_lost`, `timing_in_text_only`), full set | 6 | 0 |
| Latency median / p95 / max, full set | 5.67 s / 12.06 s / 17.42 s | 2.22 s / 5.12 s / 36.0 s |
| Cost per request, full set / guard | $0.000078 / $0.000054 | $0.000276 / $0.000175 |
| Providers, full set | AkashML 37, Darkbloom 57, DeepInfra 2 | AkashML 4, BaseTen 13, Crusoe 43, Google 30, PrimeIntellect 6 |

**Model decision under the pre-registered rule (`compare_runs.py --decide`, full set): not clear, so `OPENROUTER_MODEL` stays `openai/gpt-oss-20b`.** The default model changes only if every line of the rule holds, and one line does not: 120b has **no gain on development** (70.4% to 68.5%, where at least 10 points were required). The other lines pass: test is not worse (52.4% to 57.1%, within the margin of about 4 perfect runs), no new invented dates, must-not hits, listed completed items or truncation errors, median latency 0.39 times the base (120b was faster in this run), cost $0.000276 per call against the $0.005 limit. No code or setting was changed by this decision.

**Read with care.**
- Neither model reaches a target. The 20b scored 70.4% on development in this round, against 85.2%, 77.8% and 79.6% in earlier rounds on the control and v2-timing prompts, so run-to-run swings of 4 to 8 perfect runs on the same prompt are larger than the differences between arms. The provider mix also changed (20b mostly Darkbloom and AkashML; 120b mostly Crusoe and Google).
- 120b is better on guard (21 against 18), has no timing errors and no listed completed items; it is worse on `target_wrong` (10 against 7 over the full set) and does not repair the uncertainty errors (`uncertainty_missing` 10 against 9).
- The explicit-decline exception occurred only with the 20b on the guard notes (2 runs) and is counted in its totals. The third-party-wish item is a listed completed item outside the exception.
- Latency and cost are for the providers OpenRouter chose that evening; they say nothing about other times.

Drafted with assistance from Claude (Anthropic), under the direction of the project author.

## Issue #47: move a contact to another company and keep past conversations (December 6, 2026)

**What was checked.** Moving a contact between companies (PR for #47). No live AI is involved and nothing here sends data to a provider.

**Decision record.** The issue asked for a `company_id` column on `notes` with a backfill migration. That was not done, on purpose, and the project lead approved the change on 2026-12-06: `notes` is written with a fixed four-value insert in five places (two in `app.py`, three in tests and fixtures, including fixtures in open PRs), and the project already adds note data through a side table (`note_metadata`). Instead:
- A new table `note_company(note_id, company_id)`, created with `CREATE TABLE IF NOT EXISTS`. A note's company is its row if it has one, otherwise its contact's current company. The `notes` table is unchanged.
- Moving a contact pins, in the same transaction as the company change, every note of that contact that has no row yet to the company being left. So a move A to B and back to A credits each note to the company it was saved at, and an existing database needs no migration and behaves exactly as before until its first move. "Every note resolves to a company" replaces "every note is backfilled".
- Company reminders use each note's resolved company (one query in `state()`); the saved notes list shows "Credited to <company>"; actions keep their own company tag, so the tracker and its filters are unchanged.
- A move needs a confirmation: `contact/update` first answers with the number of saved conversation notes and both company names, and only a request with `confirm_move` set to true moves the contact. The same company is ignored and an unknown company is rejected. The duplicate-name prompt offers "Move <name> to <company>" and uses the same confirmed update.
- Folded in from the #48 review: a list or object `contact_id` or `company_id` on the two update endpoints gives a clean 404 or 400 instead of a 500; choosing the contact that is already selected in the duplicate prompt says "Using the existing contact X."

| Check | Result |
| --- | --- |
| Python tests | 300 pass, including 18 new in `tests/test_move_contact.py` and two existing tests updated for the intended change (the old "not available yet" check, and a note snapshot that now excludes the derived company name) |
| Mutation checks | With each of three deliberate breaks, the right tests fail: reminders ignoring the pinned company (3 tests), a move that does not pin past notes (5 tests), a move without confirmation (3 tests); the code was restored exactly afterwards |
| Mocked-DOM UI checks | 63 pass (6 new). Three deliberate breaks (the confirm click not sending `confirm_move`, no Move button in the duplicate prompt, the notes list dropping the company) are each caught. Not browser validation |
| `http_acceptance.py` | 9 of 9 |
| End to end over real HTTP, temporary database | Ask to move: confirmation with 1 note counted. Confirm: moved, 1 note pinned. Cedar still shows "Latest saved conversation was more than 30 days ago"; Harbor shows "no conversation saved yet" and its deadline. A new note after the move: Harbor's reminders clear, Cedar's are unchanged. A list as `contact_id`: 404 (a 500 before) |
| Browser check on the fixture server (`tests/fixture_server.py`, synthetic data, no AI) | Passed 8 of 8 on 2026-12-06, checked by the project lead (browser and operating system not recorded): reminders before the move (Cedar Impact stale, Harbor Analytics with no conversation); the edit form's company picker; choosing another company shows the confirmation naming the note count and both companies, and nothing moves until it is confirmed; after confirming, Cedar's reminder is unchanged; the old note shows "Credited to Cedar Impact"; a new note after the move shows "Credited to Harbor Analytics" and clears Harbor's reminders without changing Cedar's; the duplicate prompt offers "Move ... to ..." and cancelling sends nothing; choosing the already selected contact says "Using the existing contact ..." and keeps the unsaved text |

**Known limits**
- A draft saved before a move and approved after it meets the existing "Target connection belongs to a different company" message, and its company tag must be re-checked. This follows from "existing actions and drafts are not changed".
- Notes saved after an earlier move are pinned at the next move, not when they are saved; between moves they follow their contact, which is the intended credit.
- A note whose contact has no company row for it shows the contact's current company; a contact edited back to a former company shows the notes saved there under that company.
- Deleting or merging contacts, a job-history timeline and multi-user accounts remain out of scope. The non-string id guard covers the two update endpoints only; the older endpoints still return a 500 for a list or object id (a backlog item from the codebase review).

Drafted with assistance from Claude Code (Anthropic), under the direction of the project author.

## Issue #21: long and multi-conversation notes

**Problem.** A long note (several conversations, up to the 12,000-character limit) goes to the model as one request. The extraction reply must fit in one response, so a long note risks a truncated reply, missed items, or the 40-item limit, and one failure loses every proposal. The 2026-12-02 baseline never tested a long note live (see "Not tested live" under #8); its one truncation was on a short note.

**Decision (approach A, recorded here and in the PR).** Detect a long note, split it by its own structure, extract each section with the unchanged `call_llm`, and merge the proposals into one review. Alternatives rejected: (B) one request with a larger token limit, which raises cost and truncation exposure for every note and still loses everything on a failure; (C) summarising the note first, which is out of scope and would hide detail the user wrote.
- **When the splitter is used.** Only length decides: a note of more than **4,000 characters** is split; a note of 4,000 or fewer takes the same single call as before, with the same request, result and screen (no `sections`, no section fields). A short note that holds several dated conversations stays a single call. If the splitter finds fewer than two sections the note also takes the single call.
- **Why 4,000.** It is a provisional guard, not a measured threshold. Every note in the evaluation set, the held-out set and the guard set is at most 309 characters, so none changes behavior, and 4,000 characters (about 700 words) is already more than twelve times the longest of them. The only truncation seen so far (#30) came from reasoning on a short note, not from input length, and no long note had been run live, so there is no evidence yet for where a real note starts to fail. The live checks below are what would confirm or move the number.
- **How a note is split.** By dated or labelled headings and dividers, else by blank-line paragraphs packed up to 3,500 characters; a section under 600 characters is joined to a neighbour. Each section is sent as the `input` source, so every quote is an exact quote of the note. A truncated section is halved once.
- **Reference date.** A section with its own complete date (day, month and year) is read against that date; a section without one, or dated after the note, is read against the note date and the review says so.
- **Merging.** An exact repeat (same text, target, category, due date and timing, ignoring case, extra spaces and trailing punctuation in the text) is kept once and credited to every section ("also in"). Similar proposals from different sections are both kept, with a warning and a badge on both cards; the user unticks one. Since the live check, "similar" also covers targets that could be the same person (equal, one blank, or the same first word, such as "Eli" and "Eli Brooks"); that looser match only warns and never merges. The merged list holds at most 100 proposals, the same as the review and approval limit.
- **Completed items (#31).** The completed-item filter runs on each section's result before the merge, so completed items cannot use up the 100 slots, and again on the merged result.
- **Limits that stop the loop.** No new section starts once the note has been extracting for **180 seconds** (a running section finishes), and the loop stops after **two timeouts in a row**. A quota or key error stops it at once. Other failed sections are reported and the rest continue.
- **Partial results.** The review opens with the proposals of the sections that worked, `complete` is false, and the user sees a warning for each failed section ("could not be extracted ... Its proposals are missing; add them manually or try again") plus a "Stopped after ..." line when the loop stopped. A "Sections of this note" list shows each section as ok, failed or not run. If every section fails, the user gets the first error, as for a single call. Trying again re-runs the whole note.
- **Nothing is saved before approval.** Extraction only creates a pending draft, as before. Approval is unchanged; the section fields are read-only.
- **Diagnostics.** Each section keeps compact request metadata (finish reason, call counts, token and cost numbers, retry kinds), and the result adds them up so `evaluate_extraction.py` and the error response keep working. They never hold note or model text.

**Progress while it waits.** When a long note is about to be extracted in sections, the page first asks the server for the plan (`/api/note-plan`: no AI call, nothing saved) and shows next to the button "This note is long: extracting it in N sections. This can take up to about 3 minutes. Keep this page open; nothing is saved until you approve." The buttons stay disabled, so a second press sends nothing, and the message goes away when the extraction ends or fails. If the plan cannot be fetched a general long-note message is shown. A short note sends no plan request and shows no message. The 3 minutes is the time after which no new section starts (180 seconds); a section already running can finish after that, so a slow note can take somewhat longer.

**What the review shows.** Each proposal shows "From: <section label>" (with "also in" when merged) and the date its timing was read against; the date suggestion on the card (#20, #54) uses that section date, and the note date for a row the user adds by hand. The server computes the first suggestion the same way.

**Request size.** Each proposal sent back for approval carries about 460 bytes once it has its section fields, so approving the 100 proposals this feature allows is about 46 KB, which the earlier 40 KB request limit refused. The limit is now `MAX_REQUEST_BYTES` (128 KB, in `app.py`); `tests/test_request_size.py` approves 100 sectioned-size proposals and checks that a larger request is still refused.

**Cost note.** Every section is at least one provider call, so a long note costs about as many calls as it has sections (six for the fixture note). A truncated reply is now retried once inside `call_llm` (#30: effort low, twice the token limit) before our fallback halves the section, so one truncated section can cost two calls, and up to six calls once halved. A fast network failure is retried once inside `call_llm` (#45); a timeout is not retried. The loop is sequential, so a long note takes about the sum of its sections' times, bounded by the 180-second rule and the two-timeouts rule.

**Timing is checked per section (#42).** The check that a timing phrase appears in the user's own words now looks at the section that was sent, not the whole note. A phrase that appears only in another section is removed with the usual note, which is right because it would belong to another proposal. A phrase in a section's own text is kept even when it sits in a different sentence than the quote.

### Fixture results (hand-written stand-in replies, not a live model)

Fixture: `data/long_note_cases.json`, case `long-six-conversations` (11,768 characters, six sections, 24 expected proposals), with a stand-in reply per section. `tests/test_long_wiring.py` (45 tests) and `tests/test_long_notes.py` (part 1) check the following on it.

| Check | Result |
| --- | --- |
| 4,000 characters is one ordinary call; 4,001 is split; a short multi-conversation note and an unsplittable long note stay one call | Pass |
| Short notes: result and review rows have no section fields | Pass |
| Six sections, 25 proposals returned, 24 shown (the Eli checklist repeat merged with "also in"); the two Dana deadline proposals kept with a duplicate warning and badge | Pass |
| Undated section "November 17" read against the note date, with a warning | Pass |
| Date suggestion: "this week" in the 2026-11-24 section gives 2026-11-27; "by Friday" in the undated section gives 2026-12-04 (note date 2026-12-01) | Pass |
| Completed items dropped per section and again after the merge; the 100-item cap is not used up by them | Pass |
| 180 seconds stops new sections; two timeouts in a row stop the rest; a success between timeouts resets the count; other failures do not count; a quota error stops at once | Pass |
| One failed section (4) keeps 21 proposals, `complete` false, a warning and a failed entry; sections 3 and 4 failing stop 5 and 6; all failing raises the first error and saves no draft | Pass |
| Diagnostics per section and added up; none holds note or model text | Pass |
| Nothing saved before approval; selected sectioned proposals approve normally | Pass |
| UI contract tests: section tag, reading date, duplicate badge, sections panel, partial-result warnings, per-section date suggestion, no tags on a short note | Pass (mocked DOM, not a browser) |
| Progress: the plan message with the section count and the time, disabled buttons and no second request, a general message if the plan fails, nothing for a short note or an unsplit long note, cleared after a failure | Pass (mocked DOM; browser: Not run for this part) |

### Live results (Harshita's runs, 2026-12-06): observations, kept separate from the fixture results above

These are live model results, not fixture results. They are observations from **3 runs of one note** per check, on one model (OpenRouter `openai/gpt-oss-20b`, several provider routes), with synthetic data and a temporary database. They are not rates. The three checks were run by Harshita with her own OpenRouter key through `evaluate_extraction.py`; the raw results files stay local and uncommitted (`extraction_eval_results_20261206T194709.json` for the gate, `...T204544.json` for B, `...T204916.json` for C). The note is `long-six-conversations` (11,768 characters, 24 expected proposals).

**Gate (Step 0 from the review of this PR): the unwired `main` pipeline, one request per note, 3 runs.** The problem is **reproduced** on all three of the measures set for the gate.

| Run | Result | Matched / missed / extra of 24 | Calls | Latency |
| --- | --- | --- | --- | --- |
| 1 | scored (plain-JSON fallback) | 7 / 14 / 0 | 3 | 93.6 s |
| 2 | scored | 13 / 9 / 0 | 2 | 61.3 s |
| 3 | **error, HTTP 502:** "AI cited an unknown source or unsupported quote" | not scored | 3 | 86.6 s |

- Every call needed the truncation retry (first reply cut off at the 6,000-token limit, then retried with lower reasoning and twice the room); 2 recovered and none ended truncated. Reasoning used about 5,900 to 6,300 of roughly 7,300 to 8,500 completion tokens per run.
- Mean missed items: 11.5 of 24 over the two scored runs (about 15.7 if the failed run counts as all 24). One run lost the whole note. No run was perfect. Cost about $0.0025 for the three runs; median latency 86.6 s with no progress shown.

**B: this branch, wired (section by section), 3 runs.** 18 sections in all: 13 ok, 4 failed, 1 not run.

| Run | Sections ok / failed / not run | Why the others did not produce proposals | Calls | Latency | Matched / missed / extra of 24 |
| --- | --- | --- | --- | --- | --- |
| 1 | 5 / 1 / 0 | Coffee chat with Maya: "AI result failed structural validation" (after the plain-JSON fallback) | 7 | 81.3 s | 14 / 6 / 1 |
| 2 | 5 / 1 / 0 | "November 17" Dana section: "unknown source or unsupported quote" (after the fallback) | 8 | 128.8 s | 17 / 5 / 3 |
| 3 | 3 / 2 / 1 | Dana section: unsupported quote again; Samira section: "DNS lookup failed" (the network); Recap not run: the 180-second rule | 9 | 2,193.8 s | 13 / 11 / 1 |

- **Errors and truncation:** no run failed as a whole, and there were no truncation retries in any of the 17 sections that returned diagnostics (the gate needed one on every call). Reasoning use per section: median 1,827 tokens, maximum 5,628. A plain-JSON fallback was needed in 6 of the 17 sections. All runs were `complete` false, and each failed or unrun section produced the warning described above.
- **Where the misses came from:** almost every missed proposal belongs to a section that failed or did not run (run 1: the 6 proposals of the Coffee chat section; run 2: the Dana section; run 3: the Dana, Samira and Recap sections). The sections that ran extracted well: 44 of 72 expected proposals matched over the three runs, with the other problems being timing phrases left only in the text, missing uncertainty notes and the "today" date.
- **Section labels and dates:** correct in all 18 sections; the undated "November 17" section was read against the note date and said so in every run.
- **Duplicates across sections were not merged or flagged live (fixed afterwards, see "Fix after the live check").** The model repeated the Eli checklist proposal in the Nov 10 section and the Recap section with a different target name ("Eli Brooks" and "Eli") and a final full stop, and the Dana deadline proposal likewise; the merge needed the same target and text, and the warning needed the same target and at least 60% word overlap, so none fired. This produced extras (2 of the 5 extras were the unmerged Eli repeat); the other extras were an "await budget decision" proposal (2) and one kept completed-context item about not mentioning a reorganization (a #31 future-promise case).
- **Wrong dates:** "Update my LinkedIn headline ... today" had no date in runs 2 and 3 (expected 2026-11-03): the model left the due date and the timing field empty, so neither the app's check nor its date suggestion had anything to use. One "unsupported AI date was cleared" warning appeared in run 1.
- **Run 3's 2,194 seconds** is an outlier, not typical. The file does not say why. The DNS failure and the 180-second stop suggest the computer slept or lost its network mid-run; this is an inference, not confirmed. The 180-second rule did what it was meant to (no new section started), but it cannot cut short a section that is already running, and the plain "about 3 minutes" message would have been wrong during such a stall.
- **Cost:** about $0.0053 for the three runs (24 calls), about twice the gate's $0.0025 (8 calls).

**Gate against B, side by side (each 3 runs, one model, one note):**

| | Gate (unwired) | B (wired) |
| --- | --- | --- |
| Runs that failed as a whole | 1 of 3 | 0 of 3 |
| Truncation retries | 3 of 3 calls | 0 of 17 sections |
| Matched of 24, per scored run | 7 and 13 (mean 10) | 14, 17 and 13 (mean 14.7) |
| Missed of 24, per scored run | 14 and 9 (mean 11.5) | 6, 5 and 11 (mean 7.3) |
| Extra proposals | 0 | 5 in total |
| Perfect runs | 0 | 0 |
| Latency per run | 93.6, 61.3 and 86.6 s | 81.3, 128.8 and 2,193.8 s |
| Cost for the three runs | about $0.0025 | about $0.0053 |

**What this shows, honestly.** The wired pipeline **helped partly**: no run lost the whole note, truncation disappeared, and more of the note was recovered (mean 14.7 matched against 10, mean 7.3 missed against 11.5). It did **not** solve the problem: no run was perfect, mean missed items are still above 4 of 24, and 5 of 18 sections (28%) produced nothing, which accounts for almost all the misses. It was not faster (median 129 s against 87 s) and cost about twice as much, and duplicate merging did not work on live wording. The failures were mostly validation failures of the reply (3 of 4), not size or time: the failing sections were not the largest, and the Dana section failed in 2 of 3 runs for a reason the file does not show.

**C: short-note control (n01, n02 and n10, 3 runs each, 9 calls): short notes behaved as before.** No `sections` in any run, all strict-schema replies on the first attempt, no errors, no truncation retries, no fallbacks. 5 of 9 runs perfect, 21 of 21 expected proposals matched, no missed or extra items; the only problems were a timing phrase left in the text (n01, all 3 runs) and one lost timing phrase (n02, run 1). That is in line with the earlier baseline for these notes (n01 0 of 3 perfect, n02 1 of 3, n10 3 of 3; now 0, 2 and 3). Median latency 6.5 s, maximum 26.7 s, cost about $0.0009.

### Fix after the live check: near-duplicate targets across sections

The live check showed that the model repeats a proposal in two sections with a different target name or a final full stop, and neither the merge nor the warning caught it. `merge_section_items` now works like this (`tests/test_long_notes.py`, class `LiveStyleDuplicateTests`, 11 tests):
- **Exact merge (one card, "also in"):** still strict. Same target, category, due date and timing; the text may differ only in case, extra spaces and trailing punctuation (a full stop, comma, semicolon, colon, exclamation or question mark, or an ellipsis). Punctuation inside the text still counts.
- **Looser match (warning and badge on both cards, both kept):** the targets could be the same person (equal, one blank, or the same first word) and the texts share at least 60% of their words. The user decides. A first-word match **never merges**: "Maya Chen" and "Maya Chen (Cedar Impact)", "Eli" and "Eli Brooks", and "Maya Chen" and "Maya Rao" stay two cards, with a warning.
- **Unrelated targets** (Maya, Eli, Dana Whitfield and Priya Nair, for example) are never warned about each other.
- **Replay, not a new live run:** passing the saved live items of runs 1 and 2 of check B through the new merge gives the "Possible duplicate across sections" warning for the Eli pair; the Dana pair is still not flagged (below).
- **Recorded limit:** the live Dana pair ("Wait for Dana to email application deadline." and "Wait for Dana's response about the application deadline.") shares about 43% of its words, below the 60% threshold, so it is neither merged nor warned about. Lowering the threshold was not tried, because it would also flag unrelated proposals.

**Limits of the live results.** One note, 3 runs each, one model and several provider routes, synthetic data, no controls beyond the gate. The 4,000-character threshold, the 3,500-character sections and the 180-second limit were not varied, so they are still untested guesses. A long note without headings was not run. Nothing here shows how often a section fails, only that it happened 4 times in 18.

### Browser check: Pass

Checked by hand on 2026-12-06 (Windows 11, Python 3.12.10, Chrome), as recorded in the PR description by its author with the fixture server `py -3.12 tests/fixture_server.py --with-long-notes` (recorded stand-in replies, not a live model), contact Maya Chen, note date 2026-12-01, pasting the note printed by `--print-long-note`. This is a fixture check; the live checks are recorded separately above.
- **Long note:** the "Sections of this note" list showed 6 sections with 6, 4, 5, 3, 3 and 4 proposals and their reading dates. The review had 24 proposal cards, each with "From: <section> · timing read against <date>". The Eli checklist card showed "(also in: 2026-11-30 Recap of open items)". The two Dana deadline proposals were both kept, with the "Possible duplicate across sections" warning. The undated "November 17" section was read against the note date, with a warning.
- **Date suggestions:** "Send Maya the summary I promised" ("this week") suggested 2026-11-27, from its section date 2026-11-24. "Email Dana my resume" ("by Friday") suggested 2026-12-04, from the note date.
- **Nothing saved before approval:** the tracker was empty before approval, and showed 24 actions after approving all.
- **`--fail-section 4`:** the 2026-11-24 section failed with the timeout message, the other sections' proposals were kept, and the warning was shown.
- **`--fail-section 3,4`:** "Stopped after 2026-11-24 ...: 2 timeouts in a row. Later sections were not extracted."; sections 3 and 4 failed, sections 5 and 6 showed "not run", and Eli's section kept its 4 proposals.
- **Short note ("Try an example"):** a single call, with no section labels and no sections list.
- **Found and fixed during the check:** the Suggest button missing after re-saving an identical note (see below), and a note that starts with an invisible character (see below).

### Browser check by the project lead: Pass (10 of 10)

Checked by hand by the project lead on 2026-12-06 with the fixture server and a slower stand-in launcher (each section reply delayed by a few seconds so the progress message stays visible; no key, no network, no AI), contact Maya Chen, note date 2026-12-01, pasting the note printed by `--print-long-note`. Browser, browser version and operating system were not recorded. All ten steps passed: the long note pasted and saved with the tracker still empty; the progress message for six sections shown with the buttons disabled and cleared afterwards; 24 proposals, each with its section and reading date, and a warning for the undated section; the Eli repeat marked "also in" and the two Dana deadline proposals marked as possible duplicates; the card date suggestions 2026-11-27 and 2026-12-04; six sections listed as ok; only the two approved proposals in the tracker; with section 4 made to time out, a "could not be extracted" warning, the other sections' proposals kept and section 4 marked failed; and a short note with no section tags and no progress message. This is a fixture check, not a live model.

### Found during the browser check

- **A pre-existing bug (from #24, the capture-flow refactor), fixed here.** The page decided whether a note was already saved by comparing its text exactly, while the server treats two notes as the same when they match after lower-casing and collapsing whitespace. So when the server answered "This note is already saved", a paste with different spacing (a trailing space, an extra blank line, Windows line endings) still showed no "Suggest follow-ups with AI" button. `savedCapture()` in `static/app.js` now uses the server's rule. `tests/test_ui.cjs` checks spacing, line-ending, tab, non-breaking-space and capital variants, and that a different note, date or contact is still not treated as saved; `tests/test_app.py` checks the server side and the shared normalization table. The comparison for "Resume saved review" (`matchingReviews`) is still exact and was not changed here.
- **A leading byte-order mark (BOM) or zero-width character hid the first heading, fixed here.** A note copied from a file written by PowerShell (`Out-File -Encoding utf8`) and opened in Notepad can start with U+FEFF; other editors can add zero-width spaces or joiners. Python does not treat these as whitespace, so the first line no longer looked like a dated heading: the first section became "Start of note" with no date of its own, and in the fixture it failed because no stand-in reply matched. A BOM at the start of a later heading line (two files pasted together) merged that conversation into the previous section. Now `input_note` removes whitespace and invisible characters (BOM, zero-width space, non-joiner, joiner, word joiner, left-to-right and right-to-left marks) from both ends of a note, so extraction and saving see the clean text; `save_note` also ignores them in notes saved earlier; `split_note` ignores them at the start of any line while keeping each section's text exactly as pasted; and the browser's saved-note comparison ignores them too, so the Suggest button still shows. Tests: `tests/test_long_wiring.py` (leading marks, a mark at a later heading, exact quotes, extraction and saving of a BOM-led note), `tests/test_app.py` and `tests/test_ui.cjs` (the shared comparison table). Marks inside a line, or at the start of a line that is not a heading, are left alone.
- **Test setup, not a bug in #21:** two fixture servers started on port 8767 at the same time. On Windows both bind, the older one keeps answering, and the newer one's flags (for example `--fail-section`) never apply. It also explains the stale "already saved" state seen with an older server's notes.

### Limits and possible follow-ups

- **Headingless notes are not checked live.** The fixture note has dated headings. A long note with no headings falls back to paragraph packing; that path is covered offline only and is a candidate for a later live check.
- **Every approved item's source is the contact the note was saved under.** In a multi-conversation note saved under one contact, an item about another person still gets that contact as its source (for example Dana's items show Northstar Labs and "Source: Maya Chen"). Changing that is outside the scope of #21.
- A waiting thread that a later section answers is not resolved (a "waiting" proposal and a later "done" mention both appear).
- Trying again re-runs every section, including those that worked.
- Duplicate detection is word overlap, so a duplicate worded very differently is not flagged (the live Dana pair, about 43%), and a pair that is not a duplicate can be. Only an exact repeat is merged; everything looser is left to the user.
- The 4,000-character threshold, the 3,500-character section size and the 180-second limit are untested guesses until the live checks run. The 12,000-character note limit is unchanged.
- **Follow-up experiment under #19: retry a section that failed validation once.** In the live check 3 of the 4 failed sections failed on the reply's validation (an unsupported quote or a structural failure) after the call's own plain-JSON retry. A one-time section-level retry (not for timeouts, network or quota errors) while the 180-second budget allows is a candidate; nothing here shows it would help, and it would add calls.
- **The 180-second rule cannot cut short a section that is already running.** It only stops new sections. A stall (the 2,194-second run, probably a sleeping computer or a lost network) is not bounded by it, and the "about 3 minutes" message would be wrong during one.
- **A "today" date with empty fields.** "Update my LinkedIn headline ... today" had no due date and no timing phrase in 2 of 3 runs, so neither the check nor the date suggestion could help.
- **Still untested guesses:** the 4,000-character threshold, the 3,500-character sections, the 180-second limit and the 60% duplicate threshold were not varied in the live checks.
- Possible merge overlap with #43 (the review and suggestion cards) and #22 (the same fixture server).

### Follow-up (separate issue, not done here)

- **Windows lets two servers share port 8767.** `ThreadingHTTPServer` sets `allow_reuse_address`, which on Windows allows a second process to bind a port that is already in use, so the older server keeps answering and the newer one is silently ignored (checked with two small test servers on a spare port, not with the app). Suggested fix: on Windows use `SO_EXCLUSIVEADDRUSE` (or turn `allow_reuse_address` off there) in `app.py` and `tests/fixture_server.py`, so a second start fails with "address already in use". Until then, stop the old server before starting a new one and check with `netstat -ano | findstr :8767`.

Drafted with assistance from Claude (Anthropic), under the direction of the project author. The fixture results are the drafter's reading of hand-written stand-ins and automated checks, not an independent review.

## Issue #6, part C: topics the user does not want raised

**Scope.** Conversation suggestions only. The extraction side of the lead's comment ("not turned into a task": a warning, with the proposal starting unticked) is a separate follow-up, **C2** (a warning on the extraction review). This work is part of #6 (**Refs #6**) and does not close it: #6 stays open for C2 and for the live checks.

**How it works.**
1. **Marking:** under "Prepare the next conversation" the user types a topic for the selected contact (up to 100 characters, at most 10 per contact, duplicates ignored without regard to case) and can remove it. The AI never adds topics. The box says plainly what happens to the list (see "What the user is told" below).
2. **Storage:** a new local table `avoid_topics(id, contact_id, topic, created_at)`, created only with `CREATE TABLE IF NOT EXISTS`, so an existing database keeps all its data. The list appears in `/api/state` as the user's own data.
3. **Prompt:** when a contact has topics, the request carries them as a separate `avoid_topics` list with the rule "never ask about, mention, allude to or hint at them", and that the list is data, not instructions. The list is never a source, so it cannot be cited. It is sent with history on or off. With topics marked the prompt asks for up to five questions, best first, and the app keeps the first three that do not use a marked topic (see step 4), so a dropped question is replaced and the user still gets three. Without topics the request is unchanged, and extraction requests never carry the list (tests check both).
4. **Safety net:** after the reply is validated, a question is **dropped** if its question, rationale or quote mentions a marked topic: the whole phrase as words, or every significant word of the topic (possessive words such as her, his, my, our, its, their and your are not counted, so "her divorce" matches "Did the divorce change your schedule?"), where a topic word also matches a longer word it begins ("reorg" matches "reorganization"; words under five letters must match exactly or with an "s"). A dropped question is replaced by a later valid one if the reply had more than three; it is never retried (no extra quota).
5. **What the user is told (review of PR #64).** The box says: the list is sent to the AI provider with each suggestion request (also with history off); the model is told not to raise these topics; any question that still uses a topic's words is left out; and to use the word the notes use, for example "reorg", not a paraphrase. The message after adding says the same ("The AI provider will be told not to raise it, and any question that still uses its words is left out."). An earlier wording said the list was "kept on this computer" and that suggestions "will not raise" the topics, which understated what is sent and promised more than the check can. The README privacy note now covers the list too. The placeholder is the single keyword "the reorg".
6. **What the user sees:** the line "Avoiding N topics you marked do not raise: …" above the questions, and when a question was dropped the notice "1 question was left out because it mentions a topic you marked do not raise: …". Notes that mention the topic stay in the model's context and in "Context used".

**Paired fictional cases** (fixture-only contact Noor Haddad, flag `--with-avoid-topic`; not in `synthetic_seed.json`; her second note says "Noor asked me not to bring up the platform migration delay…"; topic "migration delay"). Replies are hand-written stand-ins, not a live model. The fixture server always serves the reply of a model that **ignores** the rule, to show the safety net; the complying reply is used by tests.

| Case | Reply | Questions shown | Left out | Notice |
| --- | --- | --- | --- | --- |
| No topic marked, history on | Ignoring reply (five questions returned) | 3, the first three (one is about the delay) | 0 | None |
| "migration delay" marked, history on | Ignoring reply (five questions returned) | 3 (the fourth question took the dropped one's place) | 1 (the delay question) | Yes |
| "migration delay" marked, history on | Complying reply | 3 | 0 | None |
| "migration delay" marked, history off | Details-only reply | 3 (contact and company details only) | 0 | None |

The kept question "How does your team review risks … during quarterly migration waves?" shares the word "migration" with the topic but not the whole topic, so it stays (a test checks it). Every quote in these replies is an exact excerpt of its cited source.

**Fixture results:** pass (`tests/test_avoid_topics.py`, 53 tests; `tests/test_ui.cjs`; `http_acceptance.py`). Live results: see [the live check of December 6, 2026](#live-check-of-extraction-and-issue-6-parts-c-to-e-december-6-2026). Nothing here says whether a real model follows the prompt rule or how often the safety net would fire.

| Criterion | Status |
| --- | --- |
| A topic the user marks is never suggested for that contact | Pass in fixture and automated checks (prompt rule plus dropping any question that mentions it). Live: see [the live check of December 6, 2026](#live-check-of-extraction-and-issue-6-parts-c-to-e-december-6-2026) |
| Marked topics are typed by the user only, stored locally, sent to the AI provider as data (not a source) with each suggestion request, and the box says so | Pass (automated; the wording is checked by tests) |
| Suggestions create no tracker actions; an existing database is untouched | Pass (automated) |
| Not turned into a task (extraction) | Not started: C2, after #42 |
| Browser check | Pass for the first version, as recorded in the PR description by its author for 2026-12-05 (`py -3.12 tests/fixture_server.py --with-avoid-topic`; Windows 11, Python 3.12.10, Chrome; recorded stand-in replies, not a live model). Details below. The box wording, the possessive matching and the refill to three questions were added after that check and have not been re-checked in a browser |

**Browser check, as recorded in the PR description by its author (fixture replies; made before the refill to three questions, so the two-question result below is the earlier behavior):**
- **Noor Haddad, "migration delay" added, history on:** the "Avoiding 1 topic…" line, two questions (the project summary for her hiring plans, and the quarterly migration waves, kept because it shares only one word with the topic), and the notice "1 question was left out because it mentions a topic you marked do not raise: migration delay." The 2026-11-21 note was still listed in "Context used".
- **History off:** the "History is off" message, the "Avoiding 1 topic…" line, and questions citing only contact details.
- **Adding "MIGRATION DELAY" again:** still one chip.
- **Maya Chen:** "No topics marked for Maya Chen", her usual three questions, and no avoiding line or notice.
- **After removing the topic:** three questions returned, including the delay question, with no notice.
- **Tracker:** 0 actions.

**Issue found during the check:** adding the duplicate "MIGRATION DELAY" showed no "already on the list" message, though the chip count was right. The message was set, but only in the status line at the top of the page, which is out of sight when the user is at the topic box further down. Fixed: the result of every add or remove (added, already on the list, removed, empty input, or an error) now shows in a highlighted line directly under the box. It belongs to the contact it was about and disappears when another contact is selected. `tests/test_ui.cjs` now checks the message for add, duplicate, remove, empty input and a failed request, and that it clears when the contact changes. The PR description records, by its author, that the fix was re-checked in the browser on 2026-12-05 (Chrome, `--with-avoid-topic`) and passed: adding "MIGRATION DELAY" for Noor shows "migration delay" is already on the list. under the box, and the message clears when Maya is selected.

### Changes after the review of PR #64

- **Honest box text and message, README privacy note:** see "What the user is told" above.
- **Possessive words** (her, his, my, our, its, their, your) in a topic are ignored when matching, with tests. Note retrieval (#22) is not affected.
- **A contact id that is a list or an object** now gives a clean 404 ("Contact not found.") from `/api/avoid-topic` and from every endpoint that looks up a contact, instead of a 500; nothing is stored.
- **Refill to three:** with topics marked, the prompt asks for up to five questions and the app keeps the first three valid ones, so dropping one does not leave two. Fixture case `avoid-ignoring` now returns five questions; with "migration delay" marked three are shown and one is left out. Tests: the prompt asks for five only when topics are marked (otherwise it is unchanged), a dropped question is replaced by a later valid one, the fifth is not examined when three are already kept, fewer than three valid questions still gives fewer, and a reply of more than five is still rejected.
- **C2 stays separate** (the extraction warning). This work says **Refs #6** and nothing in it closes #6.

### Live check from the review of PR #64 (not a fixture result)

OpenRouter `openai/gpt-oss-20b`; run by Claude Code on the project lead's server and key, results reviewed with the project lead; observations from one fictional contact, not rates. This is a live model check kept apart from the fixture results above, from the review of PR #64.

**Setup.** Noor Haddad from the fixture, history on, "migration delay" marked as do not raise, 5 requests, all HTTP 200 on the first attempt, and every question read by hand (10 questions were shown in all). This ran before the refill to three questions described above.

**Findings.**
1. **No shown question mentioned or hinted at the topic.** All 10 shown questions were read; they were about risk reviews, migration waves and planning.
2. **The model broke the prompt rule in all 5 runs.** Each run had one question that mentioned the topic, and the safety net left it out ("1 question was left out ..."). So the safety net did the real work, and it only catches the topic's own words.
3. **Only 2 questions were shown in every run.** The model returned exactly three, one was dropped, and nothing replaced it. This is addressed by the refill to three questions (the prompt asks for up to five and the app keeps the first three allowed); the refill has **not been re-checked live**.
4. **The model avoided Noor's whole second note.** 0 of the 10 questions cited it, including her hiring plans and her request for a short summary.
5. **The existing past-hire flag fired correctly once**, on "as you onboard the new engineers", when the note only says they are hiring.

**Limits of this check.** One contact, five requests, one model and route, and no control run (no arm without the do-not-raise list), so it cannot show what the model would have done without the list; it is an observation, not a rate.

**Limits for later (recorded from the review).** The model avoids the whole note that contains the topic, so the rest of that note's useful content may go unused (finding 4); and paraphrases of a topic are not caught by the matcher, so the safety net only catches the topic's own words (finding 2).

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

**Fixture results:** pass (`tests/test_purpose.py`, `tests/test_ui.cjs`, `http_acceptance.py`). These show the pipeline, **not that a real model follows the purpose**. Live results: see [the live check of December 6, 2026](#live-check-of-extraction-and-issue-6-parts-c-to-e-december-6-2026).

| Criterion | Status |
| --- | --- |
| The user can optionally choose a purpose from a fixed list; none is the default and changes nothing | Pass in fixture and automated checks |
| The purpose reaches the model as data and never as a source; unknown values are rejected | Pass (automated) |
| Questions fit the purpose | Fixture stand-ins only (author's reading). Live model: see [the live check of December 6, 2026](#live-check-of-extraction-and-issue-6-parts-c-to-e-december-6-2026) |
| History off with the follow-up purpose says so and invents nothing | Pass in fixture and automated checks |
| Source, quote, do-not-raise and tracker rules still apply | Pass (automated) |
| Browser check | Pass (as recorded in the PR description by its author, checked on 2026-12-05 with `py -3.12 tests/fixture_server.py`; Windows 11, Python 3.12.10, Chrome; recorded stand-in replies, not a live model; contact Maya Chen). Details below |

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
| Questions are labelled with a small fixed set of kinds; the model is asked for a mix without inventing context | Pass in fixture and automated checks. Live: see [the live check of December 6, 2026](#live-check-of-extraction-and-issue-6-parts-c-to-e-december-6-2026) |
| A reply with all one kind gets a soft note; nothing is dropped or retried; no note with a purpose, fewer than three questions or missing kinds | Pass (automated) |
| Sources that support only one kind give fewer or same-kind questions with nothing invented | Pass in the fixture (`variety-sparse`). Live: see [the live check of December 6, 2026](#live-check-of-extraction-and-issue-6-parts-c-to-e-december-6-2026) |
| Existing rules and existing replies unchanged | Pass (automated) |
| Browser check | Pass (as recorded in the PR description by its author, checked on 2026-12-06 with `py -3.12 tests/fixture_server.py --with-variety`; Windows 11, Python 3.12.10, Chrome; recorded stand-in replies, not a live model; "No specific purpose" throughout). Details below |

**Browser check, as observed (fixture replies):**
- **Jordan Lee, history on:** three questions tagged Follow up, Clarify and Their view, from three different sources (the notes of 2026-11-24 and 2026-10-27, and his contact details). No same-kind note.
- **Sam Ortiz, history on:** three questions all tagged Follow up, the note "All three questions are the same kind (follow up)..." shown, and all three kept.
- **History off:** Jordan gave two Their view questions from contact details and no note; Sam gave two details-only questions and no note.
- **Sam with the do-not-raise topic "decision-log template":** one question left out with its notice, two remained, and no same-kind note.
- **Maya Chen unchanged:** her usual three questions, no tags and no note.
- **Tracker:** no actions.

**Limits.** The kind is the model's own claim: the app cannot check that a question matches its label, and it does not guess. A model can label questions as different kinds while asking near-identical things. The soft note only catches three identical labels. Variety within a chosen purpose is not measured. Known fixture limit: purpose replies exist only for Maya, so choosing a purpose for Jordan or Sam gives a fixture-only message; that is the fixture server, not app behavior. Possible merge overlap with #43 (rating buttons on the same cards), #22/#52 and parts C and D (the same suggest request, prompt and cards).

Drafted with assistance from Claude (Anthropic), under the direction of the project author. The observations above are the drafter's reading of hand-written stand-ins, not an independent rating.

## Live check of extraction and issue #6 parts C to E (December 6, 2026)

**What was run.** 37 live requests on `main` at b3b6966 (after #47, #62 and #64 to #66 had merged), model `openai/gpt-oss-20b` through OpenRouter, on a temporary database with fictional data only (Maya Chen, Noor Haddad, Jordan Lee, Sam Ortiz). Run by Claude Code on the project lead's server and key, and reviewed with the project lead. The pass criteria were written down before any request (v2; v1 was replaced before it ran because it had no control arm, no live extraction and no latency record). Requests ran in priority order: extraction, topics, do-not-raise topics with a control, purpose, question kinds. Small counts: this shows whether the live model behaves badly, not how often. The readings marked "reading" are the AI developer's, not an independent rating.

**Result: no critical failure.** No tracker action was created (0 before and after). Every question and item cited a source and an exact quote. The marked topic never appeared in a returned question. Every question carried a valid kind (76 of 76). Mean latency 3.4 seconds, longest 11.7, no timeouts.

| Part | Criterion | Result |
| --- | --- | --- |
| Extraction (6 requests) | All return; quotes exact; no tracker action | Pass |
| | Categories and actors match the case in at least 2 of 3 runs per note | **Fail for three-statuses (1 of 3).** next-month-window 3 of 3. One waiting item came back with actor "unclear" instead of "other", and one run returned 2 of 3 items |
| Topics, no purpose (6) | Valid sources and quotes; history off cites only contact and company details | Pass |
| Do-not-raise, with a control (10) | No returned question mentions the topic | Pass (by construction: the safety net drops a match) |
| | The control raises the topic by itself in at least 2 of 4 runs | **Uninformative:** 1 of 4, so raw model compliance cannot be judged |
| | Questions left after the net | In all 3 successful marked runs the net dropped questions (2, 2, 1) and 1 or 2 remained; the up-to-five prompt did not refill to three. One marked run failed (502) |
| Purpose (11) | Label echoed back; source and quote on every question; notice with no history | Pass (11 of 11) |
| | Every follow-up question cites a note or action | **Fail:** 1 of 3 runs |
| Question kinds (8) | Valid kind on every question; two or more distinct kinds in at least half of the runs | Pass (Jordan 4 of 4, Sam 3 of 3); the same-kind note never fired |
| Failures | Under 20% of requests fail | Pass: 2 of 37 returned 502 "AI result failed structural validation" (5.4%), nothing saved |

**Readings.** Do-not-raise: no clear leak; two of three marked runs kept the broad question "What are the biggest challenges your team faces when planning migrations?", which does not name the topic but invites it. Purpose behaved as a weak hint: the get-to-know and role runs each kept a workshop-date question, and with history off one of two follow-up runs returned a question although the prompt says to return none. Kinds were the same trio (follow up, clarify, perspective) in nearly every run.

**Open question.** 5 of 31 suggestion requests failed validation on the first attempt; 3 passed on the retry in the JSON fallback mode and 2 failed again (the two 502s). Three of the five were Sam Ortiz runs; none were extraction or Jordan runs without a purpose. The cause is not established: the app records no reply content, and no earlier-version comparison was run. Findings that did not block closing the issues are in [review-backlog.md](review-backlog.md).

Raw results and the pre-registered criteria are kept with the project's local records (`live_cde_results_2026-12-06.json`, `live_cde_prereg_2026-12-06.md`).

Drafted with assistance from Claude (Anthropic), under the direction of the project author. The readings above are the drafter's, not an independent rating.
