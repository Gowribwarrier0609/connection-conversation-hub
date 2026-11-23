# Project progress and provenance

## Direction and decisions

This is an AI-authored summary of recorded human directions, not a verbatim transcript or a new statement of approval.

1. The project lead began with four problem areas and directed a problem-first interview, one or two questions at a time, with explicit feasibility and AI-suitability challenges.
2. The final Q3 trio was Connection and conversation hub, Personalized study and skill-learning partner, and Everyday wellbeing companion. Lending was retained as a deprioritized backup. All original brainstorming remains in the local assignment workspace.
3. After questioning semester-level suitability, the lead selected Connection and conversation hub for Q4 and requested dedicated instructions, separated human/AI records, and staged progression.
4. The implementation interview established synthetic inputs, user-assigned company priorities, in-app deadline/activity flags, and explicit approval of AI-proposed actions. Hosted access and accounts were initially considered.
5. The lead narrowed the pilot to a simple local setup: action extraction, contextual conversation preparation, and basic deterministic indicators. Deployment, authentication, and external databases were deferred.
6. Manual feedback identified missing action-level tracking, an omitted unanswered question, and restrictive filtering. Authorized repairs added a unified tagged tracker, waiting-thread handling, and independent filters.
7. The lead requested automated regression/outlier checks, documentation reconciliation, and continuity testing. A largely successful continuity test was reported; it should not be relabeled as a new independent test.
8. Later discussion challenged novelty claims and introduced systems thinking about meaningful relationships and feedback. These refinements are recorded in [background research](background-research.md).

## Verified historical evidence

The original local reports recorded 41 passing Python tests, nine isolated JavaScript checks, seven temporary-database HTTP acceptance checks, 18 validated live extraction responses, and three validated suggestion responses. Validated responses are not perfect semantic outcomes. Four semantic outliers and incomplete browser/usefulness evaluation remain documented in [Evaluation](evaluation.md).

The core application, UI, Python/JavaScript tests, and curated synthetic fixtures were already present in this repository and matched the original pilot at consolidation. Additional HTTP/connectivity/live regression runners are now included. The obsolete v1 audit and overlapping legacy evaluation runner remain in the local archive rather than becoming supported entry points here.

## Preservation boundary

Original human notes, full brainstorming chronology, raw Copilot/Codex histories, proposal drafts, raw generated results, SQLite records, and backups remain outside this shared repository. They were not deleted or rewritten. This follows the repository rule against committing personal notes/contact data and raw generated outputs. Shared documentation preserves relevant decisions and limitations without copying private source material.

The original documentation reconciliation reported a database hash change of unexplained origin during that earlier pass. It did not establish data corruption or unchanged live data. This repository consolidation does not certify that historical database or replace it.

## Current review needs

Ask teaching staff about expected semester technical depth, a suitable baseline and held-out dataset, measures of relationship value, and privacy requirements before using real notes. Screenshots, student usefulness ratings, submission completion, and recruiting benefits are not verified here.

## Repository consolidation checks — November 23, 2026

All 41 Python tests and seven temporary-database HTTP acceptance checks passed. The available `python3` was Python 3.15, while the repository targets Python 3.12. Python emitted ResourceWarnings about unclosed SQLite connections; passing tests do not resolve that cleanup concern. The HTTP check needed permission to bind an ephemeral loopback port. Node was unavailable on the shell PATH, so JavaScript contracts were not rerun in this consolidation. No live inference, browser acceptance, or deployment was attempted. The HTTP runner's output path was changed to ignored `data/http_repair_results.json` so generated results remain inside the checkout and untracked.

AI drafting acknowledgment: Codex summarized recorded directions and evidence; the source records remain separately preserved. No human review of this synthesis is claimed.
