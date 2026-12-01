# Background research and differentiation

This records the preliminary research discussed on November 19, 2026. Product features change; the comparison is based on public documentation, not hands-on comparative testing.

## Existing solutions

- [Teal](https://help.tealhq.com/en/articles/9509581-getting-started-contacts-tracker) links contacts to jobs and records notes, goals, and follow-up dates. Describing it as only a basic contact list understates the overlap.
- [Careerflow](https://www.careerflow.ai/networking-tracker) advertises contact organization, reminders, AI-assisted communication, and networking recommendations.
- [Dex](https://getdex.com/docs/workflows/reminders) supports reminders to maintain relationships.
- [Fireflies](https://fireflies.ai/product/real-time) extracts meeting action items. [Its Notepad](https://guide.fireflies.ai/articles/6653885315-learn-about-the-fireflies-notepad) brings summaries, transcripts, and action items together.

These are established capabilities. Our proposed distinction is the combination of conversation capture, quote-linked proposals, user-reviewed company/contact action tracking, and preparation for the next conversation. A referral can retain its source conversation while targeting another connection. Tasks and unanswered questions have different statuses. This is a workflow and evaluation hypothesis, not proof of market uniqueness or superiority.

## Reusable components and possible resources

The implemented stack uses Python's standard library, SQLite, browser HTML/CSS/JavaScript, and inference routed through OpenRouter. The default model is `openai/gpt-oss-20b`, configurable through `OPENROUTER_MODEL`; a replacement needs compatibility checks and retesting. Only OpenRouter is implemented as a provider; requests ask it to use only providers that honor the JSON schema and do not store or train on prompts. See [OpenRouter's model documentation](https://openrouter.ai/models).

- [dateparser](https://dateparser.readthedocs.io/en/latest/) could interpret relative dates using the conversation date as the reference. Parsing needs explicit rules for ambiguity; an inferred exact date must not silently replace an uncertain time window. This dependency is not installed or integrated.
- [Promptfoo](https://www.promptfoo.dev/docs/configuration/expected-outputs/) and [DeepEval](https://deepeval.com/docs/metrics-contextual-relevancy) could supplement the existing test harness with assertions and relevance/faithfulness rubrics. They do not supply correct task labels or replace human review. Neither is integrated.

The synthetic cases are project-specific evaluation fixtures, not a standardized research benchmark. A literature survey and comparative performance claims have not been established.

## Questions raised by systems thinking

Applying [Meadows' leverage-points framework](https://donellameadows.org/archives/leverage-points-places-to-intervene-in-a-system/) prompted two AI-suggested reconsiderations: evaluate meaningful, reciprocal relationships rather than only activity counts; and investigate whether inactivity alerts encourage unnecessary outreach. Feedback on relevance, responses, and appropriate timing could be more useful than simply increasing reminders. These are discussion points, not approved product changes.

## Claims to avoid

An exact quote establishes that the cited text exists, not that every inference is correct. Timing and identity safeguards reduce unsupported outputs but do not guarantee that nothing is guessed. Approval controls creation of tracker records; pending drafts can already be stored. No recruiting-outcome benefit has been demonstrated.

AI drafting acknowledgment: Codex synthesized the recorded discussion and previously consulted public sources. No new research or competitor testing was conducted for this repository consolidation.
