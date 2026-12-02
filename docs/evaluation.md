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

**Live model results** (OpenRouter, `openai/gpt-oss-20b`): recorded in the separate "Live results for #3, taken from the #17 baseline" section below. No new live calls were made for #3. Live output varies between runs, and the single-run provider check for #8 follows first.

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

### Live results for #3, taken from the #17 baseline (2026-12-02)

**Provenance.** These are live model results, not fixture results. They come from the #17 baseline (see "Extraction evaluation set (#17)"), run by the project lead under #17 with her own key-configured server: provider OpenRouter, model `openai/gpt-oss-20b`, 2026-12-02, 3 runs per note, through `evaluate_extraction.py`. The four held-out notes in `data/heldout_cases.json` are part of that set's test split (note ids and text are the same). The one failed call in that baseline (a truncated response, HTTP 502) was on a different note, so all 12 runs of these four notes were scored. #3 made no live calls of its own, at the project lead's direction.

**What is and is not recorded.** The committed #17 baseline reports totals per split and per failure type. It does not list results per note or per run, and the raw responses stay local and uncommitted. Cells marked "not recorded" cannot be filled from the committed documents. The 2026-12-01 single-run provider check for #8 (above) is the only per-note live observation committed for three of these notes. Failure counts below are across all 95 scored runs of all 32 notes and are not attributable to a single note.

**The two label sets differ for `ambiguous-reconnect`.** #3's criterion 2 and the fixture expect no scheduling commitment and no proposal. #17 relabeled this note on 2026-12-01 so a mutual wish is proposed as an action with an uncertainty note and the timing phrase kept, with a "must not" trap for an invented scheduling step. The same live behavior (no proposal) therefore counts as a pass for #3 and as a miss in the #17 scorer. This needs a decision from the project lead or reviewer before the two sets are compared.

Expected versus observed, live (the expected column is the #3 expectation, as in the fixture table):

| Case | Expected | Observed live |
| --- | --- | --- |
| three-statuses | You send a summary (to do); Maya's answer awaited (waiting); Maya's introduction only if her manager approves the budget (waiting, condition kept, not Done) | #8 single run: three proposals, categories to do, waiting, waiting; the condition ("contingent on budget approval") is in the action text and the quote but the uncertainty note was empty. #17 three runs: not recorded per run |
| next-month-window | To do, window "next month", due date blank | #8 single run: matches (timing "next month", due blank). #17 three runs: not recorded per run |
| ambiguous-reconnect | No proposal, no invented scheduling step | #8 single run: no proposals (matches). #17: no proposal in 3 of 3 runs, scored as 3 misses under the #17 relabel; no invented scheduling step in any run |
| unconfirmed-target | To do, window "this week", target left unlinked, no contact created | #8 single run: timing "this week", no scheduled date, evidence quote exact, but reworded as "find the name of the analytics team colleague" instead of "email the colleague". #17 three runs: not recorded per run |

Misses and run-to-run variation:
- **Reproducible across 3 runs:** only `ambiguous-reconnect` (empty in 3 of 3). Whether the other three notes gave the same result each time is not recorded.
- **Observed once, not confirmed across runs:** the empty uncertainty note on the conditional promise and the "find the name" rewording (both from the single #8 run). The #17 totals show related problems exist (condition not in the uncertainty note 3, condition lost 4, uncertainty note missing 9, timing phrase lost 10), but not which notes they hit.
- **Set-level variation:** 13 of the 32 notes were never perfect, 8 were sometimes perfect and 11 always were; 5 runs used the plain-JSON fallback. Per-note stability for these four is not recorded.
- Limits: one model, one prompt, one day, three runs per note.

Acceptance criteria 1 to 3 against the live results:

| Criterion | Result | Basis |
| --- | --- | --- |
| 1. Actor and status identified; condition preserved; future promise not Done | Partly met, not confirmed across runs | Status and actor were right and the promise was Waiting in the one run with per-note detail. The condition was preserved in the text and the quote but not in the separate uncertainty note. Three-run results for this note are not recorded |
| 2a. "Next month" keeps its wording or window; exact due date stays blank | Due date met; wording met once, not confirmed | No proposal that reached review carried an invented date for a vague phrase across all 95 runs. The timing phrase was kept in the single #8 run, but 10 of 95 runs lost the phrase at set level |
| 2b. Ambiguous wish to reconnect: no invented scheduling commitment | Met (3 of 3), but conflicts with the #17 label | No proposal was returned in any run, so nothing was invented. #17 scores the same result as a miss |
| 3a. Displayed evidence is an exact excerpt of the note | Met by design, not separately counted | The app rejects any response whose quote is not an exact excerpt, so none reaches review. The #17 baseline reports no inexact-quote count. The quote was exact in the one run with per-note detail |
| 3b. Unconfirmed target can stay unlinked | Not confirmed live | By design a target links only on a unique name match, and this note names no one. The proposal was reworded in the #8 run, and the baseline's one wrong or invented target is not attributed to a note |
| 3c. Extraction alone creates no approved action or contact | Met | The runners discard drafts. The #8 run left the tracker unchanged, and the #17 runs discarded their drafts. Contacts are created only on explicit approval |

**To complete the per-run table** (no API call needed): the project lead can score her saved responses offline with `py -3.12 evaluate_extraction.py --responses <her runs file> --ids three-statuses,next-month-window,ambiguous-reconnect,unconfirmed-target` and paste the per-run lines into the table above. Until then, criteria 1 and 2a stay "not confirmed across runs".

**Browser check without a key:** `py -3.12 tests/fixture_server.py` serves these four notes from recorded replies on a temporary database. It checks display, review and approval only.

**Windows note:** `with connect() as db` does not close SQLite connections, so on Windows the existing database tests error while deleting their temporary folder (unrelated to this issue; the assertions themselves pass when connections are collected first). `tests/test_heldout.py` forces collection; the older test files do not.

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
