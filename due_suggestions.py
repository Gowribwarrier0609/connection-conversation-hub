"""Suggest a due date from vague timing such as "next week" (issue #20).

The rules are plain code, never the AI model. A suggestion is only a proposal for the
review card: it is not a due date until the user accepts it, and phrases without a rule
(for example "sometime", "soon", "in the new year", "January or February") get none.

The reference date is the date of the conversation note, not today, so a note written
on 2 Nov saying "next month" suggests 2 Dec.
"""
import calendar
import datetime as dt
import re

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
NUMBERS = {"a": 1, "an": 1, "one": 1, "a couple of": 2, "couple of": 2, "two": 2, "three": 3, "four": 4,
           "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12}
LEAD_WORDS = r"^(?:(?:by|on|around|about|roughly|probably|maybe|sometime)\s+)+"
COUNT = r"(\d{1,2}|a couple of|couple of|an|a|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)"

# One documented rule per phrase family (shown to the user as the basis of a suggestion).
RULES = {
    "tomorrow": "tomorrow = the day after the conversation date",
    "day_after_tomorrow": "day after tomorrow = two days after the conversation date",
    "offset": "an offset such as 'in two weeks' = that many days, weeks or months after the conversation date",
    "next_week": "next week = 7 days after the conversation date",
    "next_month": "next month = one month after the conversation date (clamped to the month's last day)",
    "this_week": "this week / end of the week = the Friday on or after the conversation date",
    "end_of_month": "end of the month = the last day of the conversation date's month",
    "end_of_next_month": "end of next month = the last day of the month after the conversation date",
    "weekday": "a named weekday = the next such day after the conversation date (the same weekday means a week later)",
    "next_weekday": "'next <weekday>' = that weekday in the following calendar week",
    "christmas": "before Christmas = 23 December",
    "new_year": "before New Year = 30 December",
}


def add_months(day, months):
    index = day.year * 12 + day.month - 1 + months
    year, month = divmod(index, 12)
    month += 1
    return dt.date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def month_end(day, months_ahead=0):
    first = add_months(day.replace(day=1), months_ahead)
    return first.replace(day=calendar.monthrange(first.year, first.month)[1])


def next_weekday(day, weekday, following_week=False):
    """The next given weekday strictly after day; 'following week' skips one in the same Mon-Sun week."""
    found = day + dt.timedelta(days=(weekday - day.weekday() - 1) % 7 + 1)
    if following_week and found - dt.timedelta(days=found.weekday()) == day - dt.timedelta(days=day.weekday()):
        found += dt.timedelta(days=7)
    return found


def yearly(day, month, month_day):
    """The date this year, or next year once it has passed."""
    found = dt.date(day.year, month, month_day)
    return found if found >= day else dt.date(day.year + 1, month, month_day)


def normalize(phrase):
    text = re.sub(r"[^a-z0-9' ]+", " ", phrase.lower().replace("’", "'"))
    text = re.sub(r"\s+", " ", text).strip()
    return re.sub(LEAD_WORDS, "", text).strip()


def match_rule(text, day):
    """Return (rule name, date) or None. Full-phrase matches only, so anything ambiguous gets no rule."""
    if text == "tomorrow":
        return "tomorrow", day + dt.timedelta(days=1)
    if text == "day after tomorrow":
        return "day_after_tomorrow", day + dt.timedelta(days=2)
    offset = re.fullmatch(rf"in {COUNT} (day|week|month)s?(?: time)?", text)
    if offset:
        n = int(offset.group(1)) if offset.group(1).isdigit() else NUMBERS[offset.group(1)]
        unit = offset.group(2)
        if n < 1:
            return None
        if unit == "month":
            return "offset", add_months(day, n)
        return "offset", day + dt.timedelta(days=n * (7 if unit == "week" else 1))
    if text == "next week":
        return "next_week", day + dt.timedelta(days=7)
    if text == "next month":
        return "next_month", add_months(day, 1)
    if text in ("this week", "the end of the week", "end of the week", "end of this week", "end of week"):
        return "this_week", day + dt.timedelta(days=(4 - day.weekday()) % 7)
    if text in ("the end of the month", "end of the month", "end of this month", "month end", "end of month"):
        return "end_of_month", month_end(day)
    if text in ("the end of next month", "end of next month"):
        return "end_of_next_month", month_end(day, 1)
    named = re.fullmatch(rf"(next |this )?({'|'.join(WEEKDAYS)})", text)
    if named:
        weekday = WEEKDAYS.index(named.group(2))
        if named.group(1) == "next ":
            return "next_weekday", next_weekday(day, weekday, following_week=True)
        return "weekday", next_weekday(day, weekday)
    if re.fullmatch(r"before (?:the )?christmas(?: holidays| break| holiday)?", text):
        return "christmas", yearly(day, 12, 23)
    if re.fullmatch(r"before (?:the )?new year(?:'s|s)?(?: day| eve)?", text):
        return "new_year", yearly(day, 12, 30)
    return None


def suggest_due_date(phrase, note_date):
    """Suggest {date, rule, phrase, explanation} for a timing phrase, or None when there is no rule."""
    if not isinstance(phrase, str) or not phrase.strip() or len(phrase) > 200:
        return None
    try:
        day = dt.date.fromisoformat(note_date)
    except (TypeError, ValueError):
        return None
    found = match_rule(normalize(phrase), day)
    if not found:
        return None
    rule, date = found
    return {"date": date.isoformat(), "rule": rule, "phrase": phrase.strip(),
            "explanation": f"{RULES[rule]} ({day.isoformat()})"}
