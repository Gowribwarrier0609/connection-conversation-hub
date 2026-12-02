# Project decisions

## Start with the local recruiting workflow

Earlier planning considered hosted access and accounts. A local pilot made it possible to focus first on whether pasted notes could yield useful follow-ups and conversation questions. Revisit hosting when users need shared access and the core workflow is stable.

## Require explicit approval

Mistakes in identity, timing, and intent can create incorrect tracker records. A review step gives the user control over corrections and what gets stored. Preserve that control as checks improve.

## Use one tracker with separate source and target contacts

The original workflow made approvals difficult to find. It also needed to handle cases where the person who mentioned a next step differed from the person it concerned. A unified tracker with explicit filters and separate source and target fields addresses both issues.

## Use linked records and rule-based alerts

Existing contact and company links provide a direct way to retrieve recent context for questions. Dates and user-set priorities give alerts clear, testable triggers. Revisit retrieval if useful history becomes hard to find with the existing links and recency rule. Use the [planned comparison](evaluation.md#next-evaluation) to assess the contribution of history.

## Issue #10: save a note before requesting proposals

The project author selected the two-step flow during implementation:

`Dated note → Save note → Suggest follow-ups with AI → Review → Approve selected & save`

**Save note** is the initial primary action and does not call AI. Once the current
contact/date/text is saved, **Suggest follow-ups with AI** becomes available. Editing
those inputs requires saving that version first. **Add an action manually** stays
secondary and works without AI; **Try an example** is a separate text-style button.
Saved reviews and explicit approval remain part of the flow. A complete extraction with
no items says **No follow-ups found**; incomplete output is identified separately.

Codex recorded this user-selected design and implemented it. This decision is not a
claim of browser validation or teammate review.
