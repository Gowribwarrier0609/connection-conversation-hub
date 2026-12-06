# Due date suggestions from vague timing (issue #20)

Rules in `due_suggestions.py` (code, not the AI model) turn a timing phrase into a **suggested** date for the review card. A suggestion is never saved, and never counts toward deadline flags, unless the user clicks **Use this date** (or types a date) and approves.

**What the model may fill in itself.** The model fills a due date only when the note gives an explicit date (a full date such as 2026-12-04, or "December 4, 2026") or says **today, tomorrow or the day after tomorrow**; the validator (`date_supported` in `app.py`) checks the date against the quoted sentence and the note date, and clears any other date the model returns, with a warning. For every other relative phrase ("next week", "in two weeks", "Friday", "end of the month" and so on) the model leaves the due date blank and copies the phrase into the timing field (the extraction prompt says to use a blank due date unless the note supports it). That phrase is then turned into a suggestion by the rules below, which the user accepts with **Use this date**. If no rule matches the phrase (see "No suggestion"), there is no suggestion and the due date stays blank until the user enters one.

The reference date is the **conversation note's date**, not today. Examples use a note dated Wednesday 2 Dec 2026.

| Phrase (leading "by", "on", "sometime", "about" ignored) | Suggestion | Example |
|---|---|---|
| today, tonight, end of day | the note date | 2 Dec |
| tomorrow / (the) day after tomorrow | +1 / +2 days (a time of day such as "morning" or "at 3pm" is ignored) | 3 Dec / 4 Dec |
| next week | +7 days | 9 Dec |
| in N days / weeks (N = number, a, an, a couple of, one to twelve) | +N days or +7N days | in two weeks → 16 Dec |
| N days / weeks / months from today, now, tomorrow or a weekday ("exactly one week from today", "a week from Friday") | that long after that day (a weekday means its next occurrence) | a week from today → 9 Dec; a week from Friday → 11 Dec |
| within N days / weeks / months, in the next N weeks | a deadline: that long after the note date | within two weeks → 16 Dec |
| later this week | the Friday on or after the note date | 4 Dec |
| end of next week | the Friday of the following Mon–Sun week | 11 Dec |
| early next week, start of next week | the Monday of the following Mon–Sun week | 7 Dec |
| the week after next | +14 days | 16 Dec |
| next month, in N months | +N months, clamped to the month's last day | 2 Jan 2027 |
| this week, end of the week | the Friday on or after the note date (a weekend note gets the coming Friday) | 4 Dec |
| end of the month | last day of the note's month | 31 Dec |
| end of next month | last day of the following month | 31 Jan 2027 |
| Friday, on Monday, this Thursday | next such weekday after the note date; the same weekday means a week later | 4 Dec, 7 Dec |
| next Friday | that weekday in the following Mon–Sun week | 11 Dec |
| before Christmas, before the Christmas break or holidays (the word "Christmas" is required) | 23 December (next year's if already past) | 23 Dec |
| before New Year | 30 December (next year's if already past) | 30 Dec |

**No suggestion:** sometime, at some point, soon, closes soon, in the new year, a bare month or season, ranges ("January or February", "Monday or Tuesday"), "a few days" or "a few weeks" (too vague; "a couple of" is 2), "this weekend", "after the holidays", and event triggers ("when recruiting starts"). Only full-phrase matches get a rule, so anything not listed gets none.

## Review card behaviour
- Under the due date field: *Suggested from "next month": 2027-01-02. <rule>. Not saved unless you use it.* with a **Use this date** button. It shows only while the due date is blank.
- **Accept:** copies the date into the field (saved only on approval). **Edit:** change the field. **Clear:** empty the field and the suggestion returns.
- **No stale suggestion:** the moment the timing text is edited the old suggestion is withdrawn (its button disappears and a stale click does nothing); a late answer for an older phrase is ignored; a date you already accepted or typed is kept.
- **Live recompute:** editing "Timing as written" asks the server (`POST /api/suggest-date`, no data saved) for a fresh suggestion about 0.4 s after typing stops, so the suggestion follows the edited phrase.
- Reopened drafts recompute the suggestion from the saved timing text and note date; it is not stored with saved progress.
- Accepted dates appear as ordinary due dates in the tracker.

How a date was set (suggested, edited, cleared) is not recorded here; that belongs to the feedback capture in #18.

## Coverage test (issue #54)
`tests/test_timing_coverage.py` lists 44 phrases with their expected dates for three note weekdays (Monday, Thursday, Saturday), a list of vague phrases that must stay empty, and a check that every rule can be reached. Phrases that continue past the rule ("tomorrow, maybe next week") get nothing, because only full-phrase matches count.
