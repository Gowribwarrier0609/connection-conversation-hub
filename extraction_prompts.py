"""Candidate extraction prompt rules for issue #19, selected by a version setting.

The server reads EXTRACTION_PROMPT_VERSION (default "current"). "current" adds nothing, so the extraction prompt is exactly the one
in app.py; the other versions append rule blocks after it. Each version adds ONE block to the one before it, so a live comparison
changes one thing at a time (see "Issue #19" in docs/evaluation.md). The exception is "v2-timing", added after v1 was not kept: it
is the current prompt plus the timing block (RULES_B) only, so it is compared with the control on one change. A version only changes the instruction text: the schema, the
validator and every safeguard are untouched.

The worked examples inside the quotes are invented for this file. They must not come from any evaluation, guard, long-note or
fixture note; tests/test_prompt_versions.py enforces that. Keep apostrophes out of the examples so the test can find them.
"""

# v1: uncertainty notes and conditions (the most frequent field problems in the recorded baselines).
RULES_A = (
    "Conditions and what is unsettled: when the user states a condition for a step (for example 'only if the board signs off', "
    "'once the lease is renewed', 'unless the grant is cut'), keep the condition in the action text and copy it, in the words the user used, "
    "into uncertainty. The timing of a condition is not the timing of the step: leave time_window empty unless the note also gives "
    "timing for the step itself. When the note says that no date, day or time was set or agreed for a step (for example "
    "'nothing booked yet' or 'no slot was chosen'), say so in uncertainty (for example 'No slot was chosen'). "
)

# v2: the timing phrase belongs in time_window.
RULES_B = (
    "Timing words: when the note gives timing for a step that is not an exact date and not today or tomorrow (for example "
    "'by next Tuesday', 'before the quarter ends', 'sometime this winter'), copy those words exactly as written into time_window every "
    "time and leave due_date null. Do not leave time_window empty when the note states timing. An exact date, or today or tomorrow, "
    "goes in due_date under the rule above, and then time_window stays empty. "
)

# v3: the user's own wording, and next_action against waiting.
RULES_C = (
    "Keep the action the user described: write it with the verb and object the user used (for example 'Send the revised budget to Rosa'), "
    "not a paraphrase (not 'Provide budget documentation'). A step the user says they will take (for example 'I will ask Tom for "
    "the figures') is next_action even though the answer will come from someone else; use waiting only after the user has already "
    "asked, or when another person has already promised something. "
)

PROMPT_VERSIONS = {"current": "", "v1": RULES_A, "v2": RULES_A + RULES_B, "v3": RULES_A + RULES_B + RULES_C,
                   "v2-timing": RULES_B}  # the timing block alone, on top of the current prompt (not v1's block)
DEFAULT_VERSION = "current"


def prompt_version(value):
    """The version named by EXTRACTION_PROMPT_VERSION. Unset or empty means the current prompt. An unknown name is an error, so a typo
    can never silently run the control prompt in a comparison."""
    if value is None or not str(value).strip():
        return DEFAULT_VERSION
    name = str(value).strip()
    if name not in PROMPT_VERSIONS:
        raise ValueError(f"Unknown EXTRACTION_PROMPT_VERSION {name!r}. Choose one of: {', '.join(PROMPT_VERSIONS)}.")
    return name
