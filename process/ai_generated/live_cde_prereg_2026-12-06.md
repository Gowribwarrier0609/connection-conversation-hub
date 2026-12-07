# Live check on main b3b6966: extraction baseline and #6 parts C, D, E (pre-registered, v2, before any request)
Model openai/gpt-oss-20b via OpenRouter, the project lead's server and key, temporary database, fictional data only. v1 (24 requests) was
superseded before any request was sent: it had no control arm, no live extraction, no latency record, and a hard rule that cannot fail.
Run in priority order; stop rule: if the first 6 requests all fail, stop and report (do not burn quota).
P1 Extraction on current main (the #7 live criterion; main changed since the last live pass). Maya, held-out notes three-statuses x3, next-month-window x3 (6).
 X1 all return 200. X2 per note, the category/actor multiset of returned items equals the case's expected in at least 2 of 3 runs. X3 every evidence quote is an exact excerpt of the note. X4 no tracker action exists afterwards (an extraction creates a draft only).
P2 Topics baseline, no purpose. Jordan history on x4, history off x2 (6).
 T1 all 200, every question has a source and an exact quote (app-enforced; any 4xx/5xx is a failure). T2 with history off, every cited source is contact: or company:.
P3 Avoid topic with a control. Noor, alternating unmarked/marked: unmarked x4, marked "migration delay" history on x4, marked history off x2 (10).
 C1 (hard rule, expected to pass by construction): no returned question in a marked run mentions the topic (app.mentions_topic). C2 the control is informative only if at least 2 of 4 unmarked runs raise the topic by themselves; otherwise raw compliance is reported as uninformative. C3 reported: raw model compliance (marked runs with no question left out by the safety net) and how many questions are returned after drops (three expected when at least three valid ones exist). C4 reported finding, by AI reading: any question that circles the topic in other words (paraphrase leakage the literal matcher cannot catch).
P4 Purpose. Jordan history on: get_to_know x3, follow_up x3, role x3; follow_up history off x2 (11).
 D1 every question cites a source and an exact quote. D2 follow_up (history on): every question cites a note: or action: source. D3 follow_up with history off: the notice "No saved conversation to follow up on." is present and no question cites a note or action. D4 purpose label echoed back correctly. D5 (AI reading, not independent rating): questions fit the purpose; none claims a role is open or approved; none says anything was sent or agreed unless its quote does.
P5 Question kinds. Sam history on x4 (Jordan's 4 history-on runs come from P2) (4).
 E1 every returned question carries one of the four kinds. E2 per contact (Jordan, Sam) at least half the runs carry at least two distinct kinds. Reported: same-kind note frequency, distinct cited sources per run.
All requests: record seconds, attempts and response_mode (strict_schema or the JSON fallback); report the maximum and any timeout.
 F failures (timeouts, 4xx, 5xx) are counted over all 37 requests and never hidden. More than 20% failing makes the check inconclusive, not a pass.
 Z across the whole run the tracker action count is unchanged (X4/C2 checks at the end).
Total 37 requests. Attribution: run by Claude Code on the project lead's server and key, reviewed with the project lead; AI readings (C4, D5) are not independent ratings.
