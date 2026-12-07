# Q3 Project Descriptions — Final Review

## Canonical project names

These student-confirmed names apply throughout current work. Older informal names in original responses, interview questions, and historical entries refer to the same ideas; they are retained for provenance, not used as alternative current titles.

| Idea | Canonical name | Historical shorthand |
| --- | --- | --- |
| #1 | Connection and conversation hub | Networking; networking follow-through; networking companion |
| #2 | Personalized study and skill-learning partner | Study; study support; study and skill learning |
| #3 | Everyday wellbeing companion | Wellness; wellbeing follow-through; wellness follow-through |

Lending remains a deprioritized backup; its notes are retained. Connection and conversation hub is confirmed for Q4. Folder setup and AGENTS.md creation are authorized; interview, project research, and implementation remain deferred.

**Status and provenance (2026-11-02):** The student has confirmed the final Q3 trio and numbering: #1 Connection and conversation hub, #2 Personalized study and skill-learning partner, #3 Everyday wellbeing companion. Lending is deprioritized and retained as a backup; its original inputs and discussion remain intact. The descriptions below are AI-authored syntheses of student inputs. Technique wording remains proposed for exploration rather than a validated architecture. This confirmation settles project selection; it does not authorize Q4 or separately establish approval of every sentence or technical choice. This section supersedes historical selection/status wording below.

## Idea #1 — Connection and conversation hub

**What:** A simple assistant for students recruiting would turn user-entered conversation notes or uploaded transcripts into proposed follow-up actions and personalized conversation topics, connecting contacts, company-linked roles, user-assigned company priorities, and deadlines through company and contact views. **Why:** Disconnected spreadsheets and scattered notes make it easy to miss actions, overlook companies where networking has not started, or lose the context needed for meaningful relationships. **How:** Explore large-language-model information extraction and retrieval-augmented generation (RAG) over user-provided conversation, company, and profile context to suggest relevant actions and topics. AI suits interpreting unstructured notes and connecting prior context; ordinary rules can handle reminders. Sending messages, adding contacts, and setting deadlines require user review, and no automated LinkedIn access is assumed.

## Idea #2 — Personalized study and skill-learning partner

**What:** A study partner for students and personal upskillers would retain learning preferences, accept progressively added materials, and generate multiple-choice, conceptual short-answer, and calculation practice with explanations and difficulty adapted to repeated errors and stated confidence. **Why:** Repeating instructions across chats creates friction, while generic quizzes may miss weak areas or fail to match the supplied material and desired study style. **How:** Explore an LLM with RAG over user-supplied notes, slides, readings, or other supplied sources, plus performance-based adaptive question selection. AI suits generating varied source-grounded questions, explaining mistakes, and interpreting answers; stored preferences provide continuity without model retraining. Aim for source fidelity, exam-style alignment where examples are available, and broad concept coverage. Learning goals remain optional; suggestions beyond supplied topics require a user-defined upskilling goal. Accuracy and learning benefits would need evaluation.

## Idea #3 — Everyday wellbeing companion

**What:** An assistant would help people facing everyday, non-clinical challenges such as difficulty focusing, stress, or low motivation create small, achievable, measurable action plans tailored to their preferences. Users would journal about their experiences, and AI would suggest plan adjustments for their approval. **Why:** Knowing what might help does not always translate into consistent action; concrete goals and reflection could support follow-through. **How:** Explore an LLM with RAG over curated credible research and authoritative publications to produce source-linked plans and interpret journal feedback. AI suits working with open-ended concerns and reflections and tailoring suggested actions to individual context. All proposed actions should be grounded in appropriate credible sources; retrieval alone does not establish appropriateness or effectiveness. The scope excludes diagnosis and treatment.

## Final review checklist

| Requirement | Status | Review finding |
| --- | --- | --- |
| Exactly three concise project descriptions | Met | Three paragraphs above; lending remains preserved as an alternative. |
| Exactly three student-confirmed final selections | Met | Student confirmed #1 Connection and conversation hub, #2 Personalized study and skill-learning partner, #3 Everyday wellbeing companion; lending is a retained backup. |
| What, Why, AI suitability, named AI/ML approach for each | Met for review | Each paragraph includes all four elements. LLM extraction, RAG, and adaptive question selection are proposed techniques awaiting acceptance with the text. |
| Faithful to student needs and boundaries | Met | User priorities, simple networking workflow, optional study goals, credible wellbeing sources, and approval boundaries retained. |
| Current status consistent across files | Corrected | This review supersedes earlier unassigned-slot and pending-feedback entries; those remain as historical records. |
| Original inputs and alternatives preserved | Met | All 24 answered Copilot carousels reviewed; every free-text answer is present in human_notes.md after trimming trailing whitespace. JSON remains unchanged. |
| Human/AI provenance clear | Corrected | Final paragraphs and technical proposals labeled AI-authored; stale no-AI-proposals wording in human_notes.md marked historical. |
| Future-session context accessible | Met for Q3 handoff | Source map, unresolved decisions, and Q4-only questions below. No pilot selected. |
| Evidence of efficacy, originality, or comparative advantage | Not established; not required for Q3 | Descriptions are proposals, not validated claims. Detailed research/evaluation remains future work. |
| Q4 not started | Met | No implementation files or pilot activity created. |

## Material caveats and future-session handoff

- **Confirmed selection:** #1 Connection and conversation hub, #2 Personalized study and skill-learning partner, #3 Everyday wellbeing companion. Lending is deprioritized and retained as a backup, not deleted. Exact paragraph wording and technical approaches remain AI-authored proposals for review. The historical preference to try networking note-to-approved-action is not a Q4 pilot selection.
- **Connection and conversation hub:** Extraction errors and generic suggestions are the main quality risks. User-provided context avoids assuming integrations. Reminders are ordinary automation rather than evidence of AI sophistication.
- **Personalized study and skill-learning partner:** RAG does not guarantee correct answers/calculations or complete coverage. Exam-style matching needs relevant examples; wrong answers and low confidence are imperfect signals of weak understanding. Adaptive practice does not imply model-weight training or require reinforcement learning. Peer testing is possible, but study materials, permissions, and evaluation arrangements are not confirmed.
- **Everyday wellbeing companion:** Credible-source selection and evidence-to-action matching remain unresolved. Citations do not by themselves validate a recommendation for an individual. The Pomodoro example is student-provided and has not been verified as an evidence-backed intervention here. No clinical or efficacy claim is made.
- **Q4-only questions, if authorized:** Choose a pilot and small test slice, verify permitted inputs/source access, define quality checks and progress measures, and address storage/privacy and detailed design. These are not missing Q3 What/Why/How elements.
- **Source map:** human_notes.md preserves original responses and labeled summaries; brainstorming_log.md preserves chronology, alternatives, challenges, and decisions; chat_history/copilot_brainstorming_history.json is the original Copilot export. The exact pre-review project document is separately archived at chat_history/project_brainstorming_before_q3_review_2026-11-02.md. The historical content below is retained unchanged for traceability.
- **Resume instruction:** Read this review section first, then the latest log and raw notes. The final trio is confirmed. Wait for further student direction before Q4; no pilot has been selected. Do not restart brainstorming or discard lending.

---

# Historical project notes — retained unchanged below

# Q3 Project Brainstorming

This document tracks three possible projects for Homework 6, Q3. Student-authored ideas and feedback must be labeled as such; AI-generated suggestions must remain visibly labeled and are not student decisions unless the student explicitly adopts them.

## Student-Provided Exploration Guidance

- **Source:** Student interview response; the complete raw response is preserved verbatim in `human_notes.md`.
- The student wants a problem-first brainstorm that is not limited to their professional background or to the topics checked in the interview.
- Areas named as examples include mental health and emotional wellbeing, education, personal development, healthcare, social impact, accessibility, creative applications, and everyday challenges. The student explicitly said these are not a fixed list and wants to remain open to unexpected and emerging problem areas.
- The student wants to identify problems that feel genuinely interesting and meaningful before choosing an AI technology.
- The student describes a meaningful project as one that helps reduce friction a user is facing currently. Potential users can be individuals or businesses.
- Audiences selected as worth considering include students or educators; people navigating mental health or wellbeing; people with disabilities or access needs; families or local communities; workers or small organizations; and people facing everyday life challenges. The student also selected "no particular group yet," so the audience remains open.
- **Student-identified candidate area, not a project decision:** Difficulty consistently following through on therapy learnings; the student finds measurable or tangible, achievable goals helpful as a frame of reference. The student also mentioned motivation, self-doubt, and limited recruiter traction amid recruiting and visa sponsorship uncertainties affecting the student and peers. Raw wording is preserved in `human_notes.md`. Discuss boundaries and scope before treating this as a project direction.
- **Student-identified candidate area, not a project decision:** Micro- and small-enterprise lending in India, where lack of digital transaction history and formal income proof can make it hard to assess risk and leave potentially good businesses underserved. The student wondered whether regional data points, on-ground staff observations, alternative data, and historical market trends could contribute to risk assessment. Raw wording is preserved in `human_notes.md`.
- **Student-provided feasibility constraint:** The student does not expect to interview small businesses or access actual financial statements this semester; a synthetic dataset based on credible research or public datasets may be necessary. This makes provenance, realism, and limits on what conclusions can be drawn central questions. Raw wording is preserved in `human_notes.md`.
- **Student-identified candidate area, not a project decision:** Relationship-building outside usual circles can support learning and recruiting, but conversation themes, next steps, follow-ups, role deadlines, and future openings can be hard to track. The student described interest in tracking those details and intelligent suggestions for the next networking action. Raw wording is preserved in `human_notes.md`.
- **Student-provided existing-workflow gap:** Current process uses manually managed Excel; conversation notes are not captured systematically in one place, next steps are identified and entered manually, and company application deadlines are kept in a separate unlinked spreadsheet. The student identifies intelligent reminders and next-step suggestions as missing. Raw wording is preserved in `human_notes.md`.
- **Student-described candidate AI tasks and usability constraint:** Extract concrete follow-up actions from conversation notes; remind users about actions; surface past conversation themes to support natural, personalized callbacks; and connect company priorities, contacts, and target roles. The student wants setup and regular usage to be very simple, with little maneuvering. Raw wording is preserved in `human_notes.md`. Whether all tasks need AI remains open; reminders and linking may be ordinary workflow logic, while language-based extraction or summarization may be a more direct AI use.
- **Student-described lending prototype concept (not approved or validated):** On-ground evaluators enter parameters in natural language; background analysis informed by past industry datasets and research papers gives lenders indicators. The student mentioned social-media or e-commerce footprint as possible alternative data in recommended risk scoring. Raw wording is preserved in `human_notes.md`.
- **AI-authored lending risk questions:** Because lender-facing indicators may affect access to credit, investigate consent, lawful use, data provenance, representativeness, proxy discrimination, error consequences, uncertainty, human oversight, and whether affected people can challenge inputs or outcomes. Synthetic data can demonstrate a pipeline but cannot by itself establish real-world predictive validity. No real lending decision system is being proposed or implemented here.
- **Student-identified candidate area, not a project decision:** A study partner that creates multiple-choice, conceptual short-answer, or calculation questions from class readings, professor slides, or student notes; lets students progressively add materials and choose quiz formats; supports personal learning goals and sources such as YouTube videos or public research papers; and potentially suggests further learning areas for a target skill. Raw wording is preserved in `human_notes.md`.
- **Student-stated prototype success criteria:** Time saved, better follow-through, ease of use, and comprehensive insights.
- **AI-authored learning evaluation questions (open):** How do current tools and study habits handle these sources? What distinct unmet need remains? How could answers and calculations be grounded and checked against supplied sources? What is the smallest source/quiz-type scope that tests the need without promising broad tutor capability? These are questions, not conclusions.
- **Student-provided current workflow and gap:** The student uses source materials for class, assignments, exams, and personal skill development, and reports having to restate desired learning behavior across chats/subjects because prompts or preferences may not transfer. Raw wording is preserved in `human_notes.md`.
- **Student clarification:** "Train the model again" referred to repeating instructions/context, not actual model training. The technical scope should reflect this distinction.
- **Student-provided evaluation access:** The student may be able to gather feedback from Yale SOM peers/students on ease of use, quiz relevance, suggested learning paths, and overall helpfulness. This is potential access, not yet a commitment or confirmed recruitment.
- **Candidate pool vs. Q3 requirement:** Four candidate areas have surfaced: wellbeing follow-through under recruiting uncertainty; small-enterprise credit assessment; networking relationship/follow-through support; and study/skill quiz support. Q3 requires three ideas, but no three have been chosen. At that point, the Idea 1–3 sections were unassigned. Update: the student has now designated wellbeing follow-through as Idea #3; the other two slots remain unassigned.
- **Student-selected exploration priority (not final selection):** Explore networking follow-through and study/skill learning in more depth next. Wellbeing and lending remain open candidate areas.
- **Student-prioritized subproblems (not final scope):** Networking: remembering actions, including initiating company-specific relationship building, and tracking roles/deadlines by company. Study: generating accurate questions from source materials and adapting practice to weak areas. Raw wording is preserved in `human_notes.md`.
- **AI-authored evaluation distinction:** The networking reminder/deadline portion may need reliable workflow automation more than ML; AI value may depend on extracting actions or connecting conversational context. The study candidate needs source-faithfulness and adaptation-quality evaluation, not just fluent question generation. Test these assumptions before settling on a technique.
- **Student-identified networking tool gap:** Missing automatic alerts and links to networking status (including lack of activity) or next steps. Raw wording is preserved in `human_notes.md`. Whether status can be captured with simple structured fields or needs language processing remains open.
- **Potential study evaluation access:** The student said it may be possible to access answer keys, instructor-approved materials, or knowledgeable peers to check quality; this access is not confirmed. Raw response is preserved in `human_notes.md`.
- **Student-defined study adaptation signals:** Repeated wrong answers and low confidence stated by the user. Raw response is preserved in `human_notes.md`; how to combine or validate these signals remains open.
- **Student-defined networking example workflow:** For a top-priority company or one with an application deadline, alert if no networking has happened. If a conversation suggests another person to contact, AI should identify and suggest that addition as a next step, then obtain permission before adding it to the tracker. Raw response is preserved in `human_notes.md`.
- **Student-stated control requirement:** Suggested additions to the networking tracker require user permission before they are added. This is a proposed interaction constraint, not permission to access contacts or communications.
- **Student-provided input workflows:** Study materials would be added progressively from each session, regardless of source type; networking would initially use manually entered notes, with transcript upload as an option. Raw wording is preserved in `human_notes.md`.
- **AI-authored feasibility/privacy note:** Manual note entry and user-provided uploads are feasible without account integrations, but transcript and learning-material permissions, storage, and privacy should be checked. No integration or storage design has been chosen.
- **Student-provided testing access:** The student expects to be able to ask a few SOM peers to test a prototype; exact wording is preserved in `human_notes.md`. Number, timing, and consent process remain unconfirmed.
- **Student-defined trust boundaries:** No sending messages, adding contacts to the tracker, or setting deadlines without user review. Do not suggest learning areas unless the user has defined an upskilling target/goal. Raw wording is preserved in `human_notes.md`.
- **Student-identified networking differentiator:** Intelligent next-step or conversation-topic/question suggestions informed by company details, a connection's LinkedIn profile details, and past conversation notes. Raw response is preserved in `human_notes.md`. Data availability, permissions, and quality expectations remain to be explored; no LinkedIn integration is assumed.
- **Student-stated networking impact:** More seamless follow-through, timely awareness of which companies need more networking, and richer personalized discussions about the student's skills/role aspirations, the connection's experience, and prior conversations. Raw response is preserved in `human_notes.md`.
- **Student-identified study differentiator:** Learning methods tailored to preferences, learning-path guidance, and dynamically working on weak-point areas. Raw wording is preserved in `human_notes.md`. Clarify whether "training" here means adaptive practice/content selection, not model-weight training, consistent with the earlier clarification.
- **Student-stated study impact:** Identify and improve knowledge weak spots and understand what to learn next toward an overall skill target. Raw wording is preserved in `human_notes.md`.
- **AI-authored evaluation question:** Self-reported helpfulness and question relevance are useful usability signals but do not alone demonstrate learning. Consider whether a small pre/post or repeated-error measure is practical and fair; no test design or claim of learning efficacy has been made.
- **Student-provided baseline and possible evaluation:** The student currently uses ChatGPT or Claude with study instructions and agreed that a short before/after quiz is a reasonable test idea. Raw tool description is preserved in `human_notes.md`; the evaluation is tentative and should not be presented as evidence of long-term learning gains.
- **Student-provided likely material access:** User's own notes and instructor slides; public papers/videos only if provided by the user. Raw wording is preserved in `human_notes.md`. Permission and handling still need checking for any actual test materials.
- **Student-stated personalization requirement:** The student said the app should ask each user about their goals because goals differ. Raw wording is preserved in `human_notes.md`; the exact form and use of goals remain open.
- **Student clarification:** The goal question should be optional. The student also selected prompting/RAG, evaluation/data analysis, workflow automation, and interface design as technical areas they are interested in learning; these do not commit them to the study idea or any architecture.
- **Student-defined company-priority meaning:** User-assigned company ranking (example: Google priority 1, PwC priority 2), not AI ranking. Student sees potential AI value in extracting actions from notes and connecting prior context to a suggested topic. Raw response is preserved in `human_notes.md`.
- **Student-identified study AI value:** Generate source-grounded questions, explain errors, and adapt difficulty. Raw response is preserved in `human_notes.md`.
- **AI-authored comparison hypothesis:** The networking candidate can compare LLM extraction/topic suggestions with deterministic reminders and user-entered priorities. The study candidate can compare grounded generation/adaptation with ordinary flashcards/checklists. Evaluate error rates and usefulness; AI output should be reviewable. These are possible evaluation comparisons, not project decisions.
- **Student-provided target users:** Networking: any students recruiting. Study: any learners, including active students and people pursuing personal upskilling. Raw wording is preserved in `human_notes.md`; the student has not narrowed to a first subject or cohort.
- **Student-selected slice to explore (not project selection):** Networking note-to-approved-action. No Q4 pilot has been selected, and this does not finalize any of the Q3 ideas.
- **Student-described networking extraction fields:** Person, company, current role, network relationship, accumulated conversation context, suggested action, and action due date. A role/application is linked to the company rather than one contact. The student initially asked whether the tracker should center on companies or connections and suggested toggled views; the subsequent response below resolves this as a working preference. Raw wording is preserved in `human_notes.md`.
- **AI-authored tracker alternative (subsequently adopted as a working preference):** A single linked set of company, person, role, conversation, and action records could support both company and contact views. Initially an AI suggestion; the student subsequently preferred one linked dataset with company and contact views, as recorded below. This does not approve an implementation.
- **Student's current preference:** One linked dataset with both company and contact views. Context could come from user-entered information, user-pasted profile/company text, and profile PDFs (e.g., LinkedIn profiles). This is a working preference for exploration, not a finalized system design. Third-party personal-data permission and retention remain questions.
- **Student-described study test flow:** Quiz from one class session's notes/slides, then progressively add multiple sessions' course content. Raw wording is preserved in `human_notes.md`.
- **Early evaluation questions (AI-authored, not conclusions):** For the lending area, what data could be lawfully and reliably accessed, and how could potential bias or harm from incorrect risk assessments be evaluated? For the networking area, which parts are already well served by calendars, CRMs, or notes, and what specific gap remains? For the wellbeing area, what would distinguish supportive follow-through from therapy or clinical advice? These need discussion and research.
- **AI-value question (AI-authored, unresolved):** Could the networking gap be sufficiently addressed by a well-designed tracker, calendar integration, and deterministic reminders, or is there a specific judgment task (such as extracting conversation themes or proposing follow-ups) where AI materially helps? Could a lending model trained/evaluated only on synthetic data demonstrate useful technical depth without implying real-world credit validity? Discuss rather than assume.
- **Student decision:** Keep the wellbeing friction as one candidate and explore unrelated areas too. No candidate has been selected as a Q3 idea. What, Why, and How (including AI/ML technique) remain open for all three.

## Idea 1 - Q3 slot unassigned

- **Source/status:** Candidate pool exists; this Q3 slot has not been assigned.
- **What:** To be developed with the student.
- **Why:** To be developed from the student's interests and rationale.
- **How (AI/ML technique):** To be discussed. Identify what makes the task suitable for AI and a technique to explore.

## Idea 2 - Q3 slot unassigned

- **Source/status:** Candidate pool exists; this Q3 slot has not been assigned.
- **What:** To be developed with the student.
- **Why:** To be developed from the student's interests and rationale.
- **How (AI/ML technique):** To be discussed. Identify what makes the task suitable for AI and a technique to explore.

## Idea 3 - Wellbeing follow-through (Q3 description drafted)

- **Source/status:** Student-originated candidate, explicitly designated Idea #3 by the student after broadly validating the context transfer. This is the sole current brainstorming focus; the overall Q3 trio remains unfinalized.
- **What (existing student input):** Help people consistently act on wellbeing learnings. Tangible, achievable, measurable goals are helpful to the student. The specific target user and support task still need clarification.
- **Why (existing student input):** Temporary relief has not translated into consistent follow-through; recruiting and visa sponsorship uncertainty, self-doubt, and low recruiter traction affect the student and peers.
- **How (AI-proposed):** LLM with RAG over curated credible sources for source-linked personalized plans and interpretation of journal feedback; user approval before plan changes. See the concise Q3 description below. No clinical benefit or effectiveness has been established.
- **Critical Q3 gaps only (AI assessment):** First target users and support boundary; one concrete input-to-helpful-output example explaining value beyond reminders; intended AI technique and a credible semester-level claim.
- **Discussion limit:** At most five focused questions in batches of one or two. Stop once a concise, technically plausible What/Why/How paragraph is available. Defer detailed design and evaluation to Q4, which is not authorized to begin.

## Q4 Pilot Selection - Reserved

No Q4 pilot has been selected. Selection is intentionally deferred until the student has discussed the Q3 ideas. Q4 exploration or application development has not started.

## Context-transfer checkpoint - 2026-11-02 (AI-authored; subsequently broadly validated)

This checkpoint supplements the historical entries above; it does not assign the three final Q3 slots.

| Student-originated candidate | Current exploration status | Main unresolved questions |
| --- | --- | --- |
| Wellbeing follow-through | Initial friction identified: tangible, achievable, measurable actions to sustain learnings and motivation amid recruiting/visa uncertainty. Retained while other areas were explored. | Intended user and specific situation; supportive boundaries; alternatives; AI contribution; feasible evaluation. |
| Micro/small-enterprise lending in India | Initial concept plus data constraint: field observations and local/alternative data could inform lender indicators; real financial statements/interviews are unavailable for this semester. | Credible public/synthetic data basis; target outcome; suitable AI technique; fairness; whether meaningful validation is feasible. |
| Networking follow-through | Explored in depth: simple note-to-approved-action workflow, company priorities set by users, linked company/contact views, company-linked roles, contextual follow-ups and conversation preparation. | Minimal semester scope, extraction/suggestion quality, comparison with ordinary tracking, and evaluation details. |
| Study and skill learning | Explored in depth: persistent learning preferences/context, progressively uploaded sources, chosen quiz formats, explanations and weak-area practice. | Reliable source/exam alignment, calculation accuracy, concept coverage, adaptation and learning measurement; technical scope. |

**Recovered student study preferences:** Keep course learning and personal upskilling open. Quiz quality means fidelity to sources, exam-style fit, difficulty adjustment, and testing understanding of all concepts in the source files. The earlier one-session-to-quiz flow is a possible test slice, not a decision to limit the overall audience to one course. Exact recovered wording is appended to human_notes.md.

**Settled working preferences, not project finalization:** Networking uses one linked dataset with company/contact views and user-provided notes/transcripts/context/pasted text/profile PDFs. Messages, contact additions, and deadlines require review. Study goals are optional; new learning-area suggestions should wait for a user-defined upskilling target. Repeating instructions/context does not mean model-weight training.

**AI suggestions remain provisional:** LLM extraction/context retrieval, grounded question generation/RAG, adaptive practice, linked record structure, simple-tool comparisons, and preliminary pre/post learning checks were discussed as possibilities. No architecture, AI/ML technique, dataset, efficacy claim, or implementation plan is approved.

**Historical wording:** Earlier “not proposed yet,” “unresolved,” or “feedback pending” lines may predate later student responses. They do not erase the four candidates or the subsequent linked-view preference. Existing text is preserved for review.

**Next authorized step:** Student validates this transfer. Only afterward resume the remaining wellbeing and lending discussions, one or two questions at a time, while remaining open to other domains. Three final What/Why/How write-ups and Q4 remain deferred.

## Current scope after student validation - 2026-11-02

The student broadly confirmed the handover and designated wellbeing follow-through as Idea #3. Earlier checkpoint instructions to await validation or explore both remaining candidates are superseded: focus exclusively on wellbeing, with Q3-level depth only. Ideas #1 and #2 are not assigned by inference. No overall Q3 submission or Q4 activity is approved. Missing final Copilot answers are preserved in human_notes.md. Datasets, research, material permissions, and evaluation arrangements remain unverified facts, not documentation errors to fill with assumptions.

## Idea #3 update - Plan and journal flow - 2026-11-02

- **Student-defined What:** Users describe personal/mental wellbeing challenges and preferences for working on them; AI proposes small achievable measurable goals/actions; users report back in daily-journal-style entries.
- **Student-defined grounding requirement:** All suggested goals/actions must be based on credible research papers, journals, or published accredited sources. Source standards have not yet been defined.
- **Student example:** Focus difficulty/mind wandering/phone distraction, with Pomodoro as a possible action. No effectiveness claim is established by this example.
- **AI-proposed How (awaiting confirmation):** An LLM using retrieval-augmented generation (RAG) from curated credible sources to propose source-linked actions tailored to stated preferences. Journal interpretation could support user-reviewed plan adjustments, pending clarification.
- **Two remaining Q3 clarifications:** Everyday non-clinical support boundary, and whether journal feedback informs revised plans or only records follow-through.
- **Deferred to Q4:** Source inclusion/quality criteria, grounding and appropriateness checks, journal-data handling, precise progress measures, and detailed evaluation. No Q4 work has begun.

## Idea #3 - Concise Q3 description - 2026-11-02

**Provenance/status:** AI-authored synthesis of student-defined needs and confirmed boundaries. LLM/RAG is the proposed technical approach. This description is ready for student review; it does not finalize the overall Q3 submission. Brainstorming for this idea stops here after four focused questions.

A wellbeing follow-through assistant would help people facing everyday, non-clinical challenges such as difficulty focusing, stress, or low motivation turn their concerns into small, achievable, measurable actions tailored to their preferences. It addresses the gap between understanding what might help and consistently acting on it, using daily journal entries to reflect on progress and inform suggested plan adjustments that users approve. The proposed approach combines a large language model with retrieval-augmented generation (RAG) over curated credible research and authoritative publications to generate source-linked plans and interpret journal feedback. AI is appropriate for working with open-ended descriptions and reflections and tailoring suggestions to individual context, while reminders and progress tracking can use ordinary application logic. The project would support everyday wellbeing rather than diagnose or treat mental health conditions; source grounding and suggestion quality would require evaluation.

**Student-confirmed decisions:** Everyday non-clinical support only; AI may suggest plan adjustments using experience and journal entries; users approve changes. Small achievable measurable goals, preference-sensitive plans, credible-source grounding, and daily-journal-style feedback come from the student's earlier inputs.

**Questions reserved for Q4, if authorized:** How to select and assess credible sources and match evidence to suggestions; how to check groundedness, appropriateness, and useful progress; privacy and handling of journal entries; detailed scope and interaction design. These do not need to be resolved for the Q3 paragraph. No Q4 activity has begun.

**Current status supersedes earlier open questions:** Support boundary and journal adaptation are now answered. The broader Q3 trio remains unfinalized, and no other candidate is being explored in this discussion.

## Current Q4 checkpoint - 2026-11-02

Q3 is complete per the student. Selection/setup for Q4 is authorized; the earlier blanket Q4 deferral is superseded. No pilot has been selected. AI recommends Connection and conversation hub with a small note-to-approved-action test, building on the student's earlier scope preference. This is a recommendation, not a recorded student choice. Await selection before creating the dedicated folder; do not proceed to agent instructions, implementation interviews, research, or prototyping until the student confirms progression. All three Q3 ideas and the lending backup remain preserved.

## Q4 selection confirmed; dedicated setup created - 2026-11-02

**Student decision:** Connection and conversation hub is selected for Q4. Dedicated working folder: connection_and_conversation_hub/. Q3 descriptions and the lending backup remain preserved here. Folder setup, provenance separation, and AGENTS.md creation are authorized. Interview, project research, and implementation are explicitly deferred. This supersedes earlier pending-selection instructions. Use the dedicated folder for subsequent Q4 records after reviewing its README.md and AGENTS.md.
