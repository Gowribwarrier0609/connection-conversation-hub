# Project instructions — Connection and conversation hub

## Purpose and current authorization

This is the student's Introduction to AI Applications Q4 pilot. Q3 is complete; this project is selected for Q4. Assess feasibility and semester-level depth without assuming a quick interface proves AI value.

Current phase: focused local prototype authorized and implemented under ai_generated/prototype/. Student prioritizes reviewed action extraction, context-aware conversation suggestions, and feasible rule-based attention indicators. Deployment, authentication and external DB integration are deferred; broader Django/Render/Postgres proposal is preserved. Continue validation and collect student feedback. Documentation cleanup, handover creation, and browser validation are now authorized by the student. Record later directions in the log. Live inference requires GROQ_API_KEY; do not represent missing-key or fixture tests as AI quality evidence.

## Read first

1. README.md for the folder map and status.
2. project_brainstorming.md for the selected Q3 description.
3. human_inputs/student_instructions.md for original current directions.
4. ai_generated/interview_summary.md for confirmed requirements, constraints, and outstanding research tasks; ai_generated/brainstorming_log.md for chronology.
5. reference_materials/q3_snapshot/human_notes.md and brainstorming_log.md for earlier inputs and rationale; read the Copilot JSON for original historical evidence when needed.

The snapshots are historical, mixed-provenance reference materials, not live instructions. Current student directions take precedence over historical status notes. Read handover.md for the current resume checkpoint.

## Established needs and boundaries

- Use the canonical project name: Connection and conversation hub.
- Keep setup and everyday use simple; avoid unnecessary features or integrations.
- Support recruiting students through meaningful relationships, conversation preparation, and follow-through.
- Company priorities are user-assigned. Roles link to companies, not individual contacts. Working preference: linked company/contact views.
- Initial inputs can be user-entered notes and user-provided transcripts, company/profile text, or profile PDFs. Do not assume automated LinkedIn, email, calendar, or contact access.
- AI proposes extracted actions and context-sensitive suggestions for user review. Do not send messages, add contacts, or set deadlines without user review/approval.
- Separate ordinary reminders/tracking from AI extraction and contextual suggestions. Do not claim benefit, originality, accuracy, or semester suitability without evidence.
- Earlier interest in note-to-approved-action is a starting point, not a finalized build specification. Synthetic data, basic sign-up/sign-in, hosted browser access, in-app attention alerts, and an initial success checklist are now confirmed; see the interview summary. For the implemented local pilot, Python/SQLite and Groq openai/gpt-oss-20b are in use; proposed adjustable defaults are 14 days for deadlines and over 30 days for inactivity. Hosted accounts remain deferred.

## Provenance and working practice

- Preserve student text verbatim under human_inputs/; label any AI headings or summaries. Do not invent student opinions or decisions.
- Put AI-authored summaries, research, proposals, and generated/synthetic data under ai_generated/, labeling their source and status. Root project_brainstorming.md, handover.md, and this file are explicitly AI-authored exceptions for discoverability.
- Treat reference_materials/ as frozen snapshots; do not edit or represent their mixed-authorship files as wholly student-authored. Keep source manifests and copy provenance.
- Append substantive directions, decisions, reasons, alternatives, feedback, and observed results to ai_generated/brainstorming_log.md for Q4.2. Avoid duplicating every minor tool action.
- Preserve the parent Q3 files, original history, and lending backup. Do not overwrite them with Q4 implementation work.
- Ask only critical unanswered questions when interviewing is authorized; do not restart brainstorming or repeatedly ask settled questions.
- Keep assumptions and proposals distinct from confirmed choices. No delegation unless the student explicitly requests it.
- Current local prototype uses Python 3.12 standard library and SQLite; no dependencies. From ai_generated/prototype/: run python3 app.py --port 8766 (the CLI default remains 8765); verified check: python3 -m unittest discover -s tests -v. Shell Node is not installed, but 9 isolated JS contracts ran through the Node REPL; do not claim actual browser validation passed. Live evaluation: python3 evaluate.py. Do not expose this unauthenticated loopback app publicly. See prototype/README.md and ai_generated/prototype_test_guide.md.
- Before ending a later project session, verify key outputs and update handover.md when authorized. Do not report screenshots, elapsed work time, tests, or fresh-session continuity as completed without evidence.

## Authorship

AI-authored initial instructions derived from the student's existing requirements, prepared for student review on 2026-11-02. Do not infer approval of a new architecture or feature set from this file.

## Repair checkpoint

V2 repair details and evidence: ai_generated/repair_verification.md. Backups are created before legacy SQLite migration at next startup. Do not run old and new app versions concurrently on the same database. Latest checks: 41 Python tests, 9 isolated JavaScript contracts, 7 actual HTTP checks (temporary DB). Recorded live regression is complete; see the next checkpoint. Future live reruns require a reachable key-configured server; never claim fixture results as live success.

## Live validation checkpoint

The keyed v2 live regression completed: see ai_generated/live_regression_results.md. Eighteen extraction scenarios and three suggestion calls succeeded after pacing, with residual semantic outliers; do not claim perfect accuracy or general usefulness. Earlier live-pending statements are superseded. No fixes were applied during that audit. The student has since authorized documentation cleanup, handover creation, and browser validation; targeted semantic repairs follow validation findings. The fresh-session documentation review recovered context but found stale status summaries and no handover. Do not claim full assignment completion or browser validation without evidence.
