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

**Live model results** (OpenRouter, `openai/gpt-oss-20b` by default): the #3 evaluation is not run; a provider check on these notes is recorded below. To record them, use a disposable seed-only workspace with a configured key and explicit authorization: `py -3.12 test_live_server.py --port 8766 --cases data/heldout_cases.json`, then compare each observed proposal with the expected column and note misses and corrections here. Live behavior can vary between runs.

### OpenRouter live provider check for #8 (2026-12-01)

Single run by the project lead's privately configured OpenRouter key through `test_live_server.py --cases data/heldout_cases.json`: model `openai/gpt-oss-20b`, synthetic notes only, no drafts approved and the tracker unchanged. These are live model results, kept separate from the fixture results above. One run shows provider compatibility, not model quality; live output varies between runs. #3's own live evaluation is still to be recorded separately.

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

**Browser check without a key:** `py -3.12 tests/fixture_server.py` serves these four notes from recorded replies on a temporary database. It checks display, review and approval only.

**Windows note:** `with connect() as db` does not close SQLite connections, so on Windows the existing database tests error while deleting their temporary folder (unrelated to this issue; the assertions themselves pass when connections are collected first). `tests/test_heldout.py` forces collection; the older test files do not.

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
| All | 46 of 95 (48%) | 131 of 147 (89%) | 15 | 22 (20) | 69 |
| Development (18 notes) | 35 of 54 (64%) | 73 of 78 (93%) | 4 | 12 (12) | 23 |
| Test (14 notes) | 11 of 41 (26%) | 58 of 69 (84%) | 11 | 10 (8) | 46 |

Field problems across all runs: timing phrase lost 10, uncertainty note missing 9, condition lost 4, condition not in the uncertainty note 3, wrong category 2, wrong date 1, wrong target 1, "must not" hit 1. No proposal that reached review carried an invented due date for a vague phrase (the app clears dates the note does not support, and did so in some runs).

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
| Scorer strictness: a timing phrase counts as lost when the field is empty even if it is in the action text | 2 to 4 of 10 | this set; the scorer now also reports "timing in the text only" |

What-if on the saved responses (no new calls): dropping completed items lifts development perfect runs from 35 of 54 (64%) to 43 of 54 (79%) and test from 11 of 41 (26%) to 12 of 41 (29%). The test failures that remain are mostly missed tentative items, lost timing, and missing uncertainty notes, which are prompt work.

Targets proposed for #19, measured on this set with at least 3 live runs per note: test split at least 70% perfect runs, development at least 85%, zero invented dates, zero "must not" hits, zero listed completed items, and no truncation errors. Tune on the development notes only and look at the test notes once per prompt version.

Limits: one model, one prompt, one day, three runs per note; the matching keywords are a helper, so reworded items can still pass; the labels were written by one person.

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
