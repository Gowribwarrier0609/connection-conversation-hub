# Process records: where to find what

This folder holds the project's brainstorming, decision and evidence records for **Connection and conversation hub** (repository `Gowribwarrier0609/connection-conversation-hub`, private). It was added on 2026-12-07 so that all three team members can read it. The working code and the maintained documents are elsewhere in this repository (see the last section).

## What this is, in short
A local, single-user tool (Python 3.12 standard library, SQLite, local HTML/CSS/JS). A student saves conversation notes; an AI (`openai/gpt-oss-20b` through OpenRouter) proposes follow-up actions and next-conversation questions; the student reviews and approves before anything reaches the tracker. It is a local feasibility pilot, not a production application.

## Which file to use for what
| Need | File (path from the repository root) |
| --- | --- |
| Full chronological record of work, decisions, what worked, what failed, and corrections of mistakes | `process/ai_generated/brainstorming_log.md` (append-only; this copy is a snapshot taken on 2026-12-07) |
| What the student asked for, in the student's own words | `process/human_inputs/student_instructions.md`, `process/human_inputs/interview_responses.md` |
| The chosen project description (the Q3 idea that was selected) | `process/project_brainstorming.md` |
| AI summary of the interview decisions and retained requirements | `process/ai_generated/interview_summary.md` |
| The earliest brainstorming: original Q3 notes, the first log, the Copilot chat export (frozen, do not edit) | `process/reference_materials/q3_snapshot/` and `process/reference_materials/source_manifest.json` |
| What the earlier prototype did, how it failed and how it was repaired | `process/ai_generated/live_regression_results.md`, `prototype_critical_issues.md`, `repair_recommendation.md`, `repair_verification.md`, `prototype_test_guide.md` |
| Early technical research and the implemented-versus-deferred proposal | `process/ai_generated/research_notes.md`, `technical_proposal.md`, `setup_notes.md` |
| Raw results of earlier checks (JSON) | `process/ai_generated/*.json` |
| The live check of 2026-12-06 (criteria written first, then raw results) | `process/ai_generated/live_cde_prereg_2026-12-06.md`, `live_cde_results_2026-12-06.json` |
| The earlier prototype's code and data (superseded by the code at the repository root) | `process/ai_generated/prototype/` |
| Earlier versions of documents before they were rewritten | `process/ai_generated/documentation_history/` |

## How to read these files
- **Human direction versus AI work.** `human_inputs/` is the authority for what the student asked. Everything in `ai_generated/` is AI-authored, and those files say so. Log entries marked "(student decisions; AI-recorded)" are decisions the student made, recorded by the AI. The AI's own recommendations and mistakes are labelled as such.
- **Historical entries are not current instructions.** Earlier "pending", "no key" or "documentation only" statements describe their time. For the current state, use `handover.md` and `docs/progress.md`.
- **Paths that did not work** are in the log and in `docs/evaluation.md` as results such as "not kept", "rejected" or "not adopted".
- **Prioritisation for the MVP.** See the MVP issues on GitHub (#2 to #8 and #10), `process/ai_generated/interview_summary.md` (retained requirements and later scope), `docs/product.md` and `handover.md`.
- **Course concepts.** No file maps course lecture concepts to the project. The closest records are the Q3 description in `process/project_brainstorming.md` (information extraction and retrieval), `AGENTS.md` (no model training or vector database is implemented), and the development, test and held-out evaluation practice in `docs/evaluation.md`.

## Not included, and why
- The two SQLite databases in the old prototype (fictional contacts only) and Python build files: the repository's own `.gitignore` keeps databases and backups out. They remain on the student's machine.
- The local copies of `AGENTS.md`, `README.md` and `handover.md` from the records folder: they are older than the maintained versions at the repository root.
- `reference_materials/q3_snapshot/chat_history/copilot_brainstorming_history.json` is included unchanged; it contains local file paths from the original export.

## Maintained project documents (repository root and `docs/`)
`AGENTS.md`, `README.md`, `handover.md`, `CONTRIBUTING.md`; `docs/decisions.md`, `docs/progress.md`, `docs/product.md`, `docs/architecture.md`, `docs/evaluation.md` (all pre-registered experiments and results), `docs/review-findings.md`, `docs/review-backlog.md`, `docs/background-research.md`, `docs/local-feedback.md`, `docs/due-date-suggestions.md`, `docs/coursework.md`. Decisions, reviews and live-check results are also in the GitHub issues and pull requests.

*Drafted with assistance from Claude (Anthropic), under the direction of the project author.*
