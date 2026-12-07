"use strict";

// Shared DOM helpers and local UI state.
const $ = id => document.getElementById(id);
let state,
    draft = null,
    reviewRows = [],
    reviewDirty = false,
    noteDirty = false,
    requestGeneration = 0;
const node = (tag, text, cls) => {
    const el = document.createElement(tag);
    if (text !== undefined)
        el.textContent = text;
    if (cls)
        el.className = cls;
    return el;
};

function status(text, error = false) {
    $("status").textContent = text;
    $("status").className = error ? "error" : "";
}

async function api(path, body) {
    const response = await fetch(
        path,
        body === undefined
            ? {}
            : {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-Local-Token": state.token
                },
                body: JSON.stringify(body)
            }
    );
    let data;
    try {
        data = await response.json();
    }
    catch (e) {
        throw Error("Unreadable server response. Restart the updated server and reload.");
    }
    if (!response.ok)
        throw Error(data.error || "Request failed.");
    return data;
}

async function busy(button, task) {
    button.disabled = true;
    status("Working…");
    try {
        await task();
    }
    catch (e) {
        status(e.message, true);
    }
    finally {
        button.disabled = false;
    }
}

function options(select, rows, first) {
    const previous = select.value;
    select.replaceChildren();
    if (first) {
        const o = node("option", first);
        o.value = "";
        select.append(o);
    }
    for (const row of rows) {
        const o = node("option", row.name);
        o.value = row.id;
        select.append(o);
    }
    if ([...select.options].some(o => o.value === previous))
        select.value = previous;
}

function currentContact() {
    return state.contacts.find(c => c.id === $("contact").value);
}

// Note capture: saving enables AI; an open review locks its source note.
let captureBusy = false;

// The server treats two notes as the same when their text matches after lower-casing and collapsing whitespace
// (normalized() and save_note in app.py). Use the same rule here, so a note the server reports as already saved always
// shows the "Suggest follow-ups with AI" button, even if this paste differs in spacing. NOTE_SPACE is Python's whitespace
// set (not the BOM, which Python does not split on).
const NOTE_SPACE = /[\t\n\v\f\r \x1c-\x1f\x85\xa0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+/;

// NOTE_ENDS: whitespace and invisible characters (a BOM, zero-width characters) at either end are ignored, as clean_note_text does in app.py.
const NOTE_ENDS = /^[\ufeff\u200b-\u200f\u2060\s\x1c-\x1f\x85]+|[\ufeff\u200b-\u200f\u2060\s\x1c-\x1f\x85]+$/g;

function normalizeNote(text) {
    return text.replace(NOTE_ENDS, "").toLowerCase().replace(/\u00df/g, "ss").split(NOTE_SPACE).filter(Boolean).join(" ");
}

// A note of more than this many characters may be extracted in several sections (LONG_NOTE_CHARS in app.py); the server decides.
const LONG_NOTE_CHARS = 4000;

function savedCapture() {
    const input = capture(),
        wanted = normalizeNote(input.text);
    return state?.notes.some(n => n.contact_id === input.contact_id && n.date === input.date && normalizeNote(n.text) === wanted);
}

function updateCaptureFlow() {
    const saved = savedCapture(), reviewing = !!draft;
    $("saved-note-next").hidden = !saved || reviewing;
    $("save-note").disabled = captureBusy || reviewing || !!saved;
    $("extract").disabled = captureBusy || reviewing || !saved;
    $("manual-review").disabled = captureBusy || reviewing;
    $("load-example").disabled = captureBusy || reviewing;
    $("contact").disabled = captureBusy;
    $("add-contact").disabled = captureBusy;
    $("edit-contact").disabled = captureBusy;
    for (const id of ["note-text", "note-date"])
        $(id).disabled = captureBusy || reviewing;
    $("capture-guidance").textContent = reviewing
        ? "Review the proposals below. Save and close the review before capturing another note."
        : saved
            ? "Note saved. Next, suggest follow-ups with AI or add an action manually."
            : "Save your note first. Then ask AI to suggest follow-ups for your review.";
}

async function captureTask(task) {
    if (captureBusy)
        return;
    captureBusy = true;
    updateCaptureFlow();
    status("Working…");
    try {
        await task();
    }
    catch (e) {
        status(e.message, true);
    }
    finally {
        captureBusy = false;
        updateCaptureFlow();
    }
}

// Saved notes and review restoration for the selected contact.

function matchingReviews(note) {
    return state.pending_drafts.filter(d => d.contact_id === note.contact_id && d.input.date === note.date && d.input.text === note.text);
}

function resumeReview(d) {
    if (captureBusy) {
        status("Wait for the current capture request to finish.", true);
        return;
    }
    if (noteDirty && !confirm("Replace unsaved note changes? Save the note first to keep them."))
        return;
    if (reviewDirty && !confirm("Replace unsaved review changes? Save review progress first to keep them."))
        return;
    showReview(d);
    $("review").scrollIntoView({
        behavior: "smooth"
    });
    status("Saved review restored. Check your edits and selections before approving.");
}

function openNote(note) {
    if (captureBusy) {
        status("Wait for the current capture request to finish.", true);
        return;
    }
    if (draft) {
        status("Save and close, approve, or discard the open review before opening a note.", true);
        return;
    }
    if (noteDirty && !confirm("Replace unsaved note changes? Save the note first to keep them."))
        return;
    noteDirty = false;
    $("contact").value = note.contact_id;
    $("note-date").value = note.date;
    $("note-text").value = note.text;
    context();
    $("note-text").scrollIntoView({
        behavior: "smooth"
    });
    status(matchingReviews(note).length
        ? "Saved note opened. Resume its saved review from conversation history."
        : "Saved note opened. No actions were created. Saving unchanged text reuses this note.");
}

// Topics the user never wants raised with this contact (typed by the user only; kept in the local database).
// The result of the last add or remove is shown beside the box (the page-top status line is out of sight down here).
let avoidMessage = null;

function showAvoidMessage(contactId, text, error = false) {
    avoidMessage = {contactId, text, error};
    paintAvoidMessage(contactId);
}

function paintAvoidMessage(contactId) {
    const m = avoidMessage && avoidMessage.contactId === contactId ? avoidMessage : null;
    $("avoid-status").textContent = m ? m.text : "";
    $("avoid-status").className = m && m.error ? "small error-text" : "small";
}

function renderAvoidTopics(c) {
    paintAvoidMessage(c.id);
    const topics = (state.avoid_topics || []).filter(t => t.contact_id === c.id);
    $("avoid-list").replaceChildren();
    if (!topics.length)
        $("avoid-list").append(node("span", `No topics marked for ${c.name}.`, "small muted"));
    for (const t of topics) {
        const chip = node("span", undefined, "avoid-topic"),
            remove = node("button", "Remove", "secondary");
        remove.type = "button";
        remove.setAttribute("aria-label", `Remove the topic ${t.topic}`);
        remove.addEventListener(
            "click",
            () => busy(remove, async () => {
                try {
                    await api("/api/avoid-topic/remove", {id: t.id});
                    await refresh();
                }
                catch (e) {
                    showAvoidMessage(c.id, e.message, true);
                    throw e;
                }
                showAvoidMessage(c.id, `Removed "${t.topic}". Suggestions may raise it again.`);
                status("Topic removed. Suggestions may raise it again.");
            })
        );
        chip.append(node("span", t.topic), remove);
        $("avoid-list").append(chip);
    }
}

$("avoid-add").addEventListener(
    "click",
    () => busy($("avoid-add"), async () => {
        const topic = $("avoid-input").value.trim(),
            contactId = $("contact").value;
        if (!topic) {
            showAvoidMessage(contactId, "Type a topic first.", true);
            status("Type a topic first.", true);
            return;
        }
        let result;
        try {
            result = await api("/api/avoid-topic", {contact_id: contactId, topic});
            $("avoid-input").value = "";
            await refresh();
        }
        catch (e) {
            showAvoidMessage(contactId, e.message, true);
            throw e;
        }
        const text = result.added
            ? `Added "${topic}". The AI provider will be told not to raise it, and any question that still uses its words is left out.`
            : `"${result.topic}" is already on the list.`;
        showAvoidMessage(contactId, text);
        status(text);
    })
);

// Refresh contact context and invalidate outstanding topic suggestions.

function context() {
    requestGeneration++;
    const c = currentContact();
    if (!c)
        return;
    const company = state.companies.find(x => x.id === c.company_id);
    $("contact-summary").replaceChildren(
        node("strong", company.name),
        node("div", c.role, "small"),
        node("div", c.context, "small muted")
    );
    renderAvoidTopics(c);
    $("history").replaceChildren();
    for (const n of state.notes.filter(x => x.contact_id === c.id)) {
        const item = node("div", undefined, "history-note");
        item.append(node("strong", `${n.date} · ${c.name}`));
        // Issue #47: the company the note is credited to, which stays the old one after the contact moves.
        if (n.company_name)
            item.append(node("div", `Credited to ${n.company_name}`, "small muted"));
        item.append(node("div", n.text));
        const open = node("button", "Open note", "secondary");
        open.addEventListener("click", () => openNote(n));
        item.append(open);
        for (const d of matchingReviews(n)) {
            const resume = node("button", "Resume saved review", "secondary");
            resume.addEventListener("click", () => resumeReview(d));
            item.append(resume);
        }
        $("history").append(item);
    }
    if (!$("history").children.length)
        $("history").append(node("p", "No saved conversations for this contact. Enter a date and note, then choose Save note.", "small muted"));
    renderPending();
    updateCaptureFlow();
    $("suggestions").replaceChildren(node("div", "Choose Suggest conversation topics to prepare questions for this contact. Each suggestion includes supporting context; check it before using it.", "empty"));
}

// Approved tracker: independent filters and per-action status saves.
const trackerSaves = new Set();

function trackerMessage(text, error = false) {
    $("tracker-status").textContent = text;
    $("tracker-status").className = error ? "error" : "";
}

function renderTracker() {
    const company = $("filter-company").value, contact = $("filter-contact").value;
    const progress = $("filter-status").value, search = $("filter-search").value.trim().toLowerCase();
    const rows = state.actions.filter(a => (!company || a.company_id === company) &&
        (!contact || (contact.startsWith("name:")
            ? !a.target_contact_id && a.target_name === contact.slice(5)
            : a.target_contact_id === contact)) &&
        (!progress || a.status === progress) &&
        (!search || [a.text, a.target_contact_name, a.target_name, a.company_name, a.source_contact_name].join(" ").toLowerCase().includes(search)));
    $("tracker-count").textContent = `Showing ${rows.length} of ${state.actions.length} approved items${company || contact || progress || search ? " · filters active" : " · no filters"}`;
    const table = node("table"), head = node("thead"), tr = node("tr");
    for (const title of ["Action / thread", "Company", "Target connection", "Status", "Due / follow-up", "Source conversation"]) {
        const th = node("th", title);
        th.setAttribute("scope", "col");
        tr.append(th);
    }
    head.append(tr);
    table.append(head);
    const tbody = node("tbody");
    for (const a of rows) {
        const row = node("tr"), task = node("td");
        task.append(
            node("strong", a.text),
            node(
                "div",
                a.provenance === "manual"
                    ? "Manually added"
                    : a.provenance === "legacy_source_tags"
                        ? "Legacy item · target inherited from source contact"
                        : "AI proposal · user approved",
                "small muted"
            )
        );
        const companyCell = node("td", a.company_name || "Unassigned");
        const linkedCompany = state.companies.find(c => c.id === a.company_id);
        if (linkedCompany)
            companyCell.append(node("div", `Your priority: ${linkedCompany.priority}`, "small muted"));
        const target = node("td", a.target_contact_name || a.target_name || "Company-level / unresolved");
        if (!a.target_contact_id && a.target_name)
            target.append(node("div", "Unlinked mention · no contact created", "small muted"));
        row.append(task, companyCell, target);
        const statusCell = node("td"), select = node("select");
        select.setAttribute("aria-label", `Status for ${a.text}`);
        const statuses = [["open", "To do"], ["waiting", "Waiting for response"], ["done", "Done"]];
        for (const [value, title] of statuses) {
            const option = node("option", title);
            option.value = value;
            select.append(option);
        }
        select.value = a.status;
        select.disabled = trackerSaves.has(a.id);
        select.addEventListener(
            "change",
            async () => {
                if (trackerSaves.has(a.id))
                    return;
                const nextStatus = select.value;
                trackerSaves.add(a.id);
                select.disabled = true;
                trackerMessage(`Saving status for “${a.text}”…`);
                try {
                    await api(
                        "/api/action-status",
                        {
                            id: a.id,
                            status: nextStatus
                        }
                    );
                    const current = state.actions.find(item => item.id === a.id);
                    if (current)
                        current.status = nextStatus;
                    const hidden = $("filter-status").value && $("filter-status").value !== nextStatus;
                    trackerMessage(`Saved “${a.text}” as ${statuses.find(([value]) => value === nextStatus)[1]}.${hidden ? " This item no longer matches the status filter. Clear filters to see it." : ""}`);
                }
                catch (e) {
                    trackerMessage(`Status was not saved. ${e.message}`, true);
                }
                finally {
                    trackerSaves.delete(a.id);
                    renderTracker();
                }
            }
        );
        statusCell.append(select);
        const due = node("td", a.due_date || (a.time_window ? "No exact date" : "Not specified"));
        if (a.time_window)
            due.append(node("div", `Timing as written: ${a.time_window}`, "small muted"));
        const source = node("td");
        source.append(
            node("div", `Source: ${a.source_contact_name || "Unknown contact"}`),
            node("div", a.source_date || "Date unavailable", "small muted")
        );
        const details = node("details");
        details.append(
            node("summary", "View note & evidence"),
            node("blockquote", a.evidence),
            ...(a.uncertainty ? [node("p", a.uncertainty, "uncertainty")] : []),
            node("p", a.source_note || "Original source note unavailable.", "small muted")
        );
        source.append(details);
        row.append(statusCell, due, source);
        tbody.append(row);
    }
    if (!rows.length) {
        const row = node("tr"),
            cell = node(
                "td",
                state.actions.length
                    ? "No items match these filters. Clear filters to see everything."
                    : "No approved actions yet. In Conversation workspace, save a note, suggest follow-ups, then review and approve selected items. You can also add an action manually and approve it."
            );
        cell.colSpan = 6;
        row.append(cell);
        tbody.append(row);
    }
    table.append(tbody);
    $("approved").replaceChildren(table);
}

// Saved review list and server-state refresh.

function renderPending() {
    const box = $("pending");
    box.replaceChildren();
    const c = currentContact();
    if (!c)
        return;
    const pending = state.pending_drafts.filter(d => d.contact_id === c.id);
    box.append(node("h4", `Saved reviews for ${c.name}`));
    if (!pending.length)
        box.append(node("p", "No saved reviews for this contact. After saving a note, suggest follow-ups or add an action manually. Use Save & close review to return later.", "small muted"));
    for (const d of pending) {
        const item = node("div", undefined, "history-note");
        item.append(node("p", d.input.text.slice(0, 160), "small muted"));
        const button = node("button", `Resume: ${c.name} · ${d.input.date}`, "secondary");
        button.addEventListener("click", () => resumeReview(d));
        item.append(button);
        box.append(item);
    }
    const other = state.pending_drafts.length - pending.length;
    if (other)
        box.append(node("p", `${other} saved review(s) for other contacts. Select a contact above to find them.`, "small muted"));
}

async function refresh() {
    const selected = $("contact").value;
    state = await api(`/api/state?deadline=${encodeURIComponent($("deadline-window").value)}&stale=${encodeURIComponent($("stale-window").value)}`);
    if (state.version !== 2)
        throw Error("The old server is still running. Stop it with Control-C and restart python3 app.py --port 8766, then reload.");
    options($("contact"), state.contacts);
    if (selected)
        $("contact").value = selected;
    options($("filter-company"), state.companies, "All companies");
    const targets = [...state.contacts];
    for (const a of state.actions)
        if (!a.target_contact_id && a.target_name && !targets.some(c => c.id === "name:" + a.target_name))
            targets.push({
                id: "name:" + a.target_name,
                name: a.target_name + " (unlinked)"
            });
    options($("filter-contact"), targets, "All connections");
    $("ai-status").textContent = state.ai_ready ? "Live AI configured" : "Live AI · key needed";
    $("ai-status").className = "badge" + (state.ai_ready ? " ready" : "");
    $("access-notice").textContent = state.ai_ready
        ? "Review proposed tasks, waiting threads, target connections, and dates before approval. Notes and manual actions work independently of AI."
        : "Live AI needs a server-side OPENROUTER_API_KEY. You can still save notes, add manual actions, and use the tracker.";
    if (!$("note-date").value)
        $("note-date").value = state.today;
    $("companies").replaceChildren(...state.companies.map(c => {
        const tr = node("tr", undefined, c.reasons.length ? "attention" : ""),
            name = node("td"),
            link = node("button", c.name, "secondary");
        link.addEventListener(
            "click",
            () => {
                $("filter-company").value = c.id;
                renderTracker();
                $("actions").scrollIntoView({
                    behavior: "smooth"
                });
            }
        );
        const edit = node("button", "Edit", "secondary");
        edit.addEventListener("click", () => openCompanyForm(c));
        name.append(link, edit);
        tr.append(name, node("td", `Priority ${c.priority}`), node("td", c.deadline || "No date set"));
        const flags = node("td");
        for (const r of c.reasons)
            flags.append(node("span", "● " + r, "flag"));
        if (!c.reasons.length)
            flags.append(node("span", "No reminders for these settings", "muted"));
        tr.append(flags);
        return tr;
    }));
    renderTracker();
    context();
}

// Review editor: proposals stay local until the user explicitly approves.

function reviewInput(label, value, type, onchange) {
    const wrap = node("label", label),
        input = document.createElement(type === "textarea" ? "textarea" : "input");
    if (type !== "textarea")
        input.type = type;
    else
        input.rows = 2;
    input.value = value || "";
    input.addEventListener("input", () => {
        onchange(input.value);
        reviewDirty = true;
    });
    wrap.append(input);
    return wrap;
}

function selectField(label, rows, value, onchange, first) {
    const wrap = node("label", label), select = node("select");
    options(select, rows, first);
    select.value = value || "";
    select.addEventListener("change", () => {
        onchange(select.value);
        reviewDirty = true;
    });
    wrap.append(select);
    return wrap;
}

function showReview(d) {
    noteDirty = false;
    draft = d;
    reviewRows = structuredClone(d.review);
    reviewDirty = false;
    $("contact").value = d.contact_id;
    context();
    $("note-text").value = d.input.text;
    $("note-date").value = d.input.date;
    renderReview();
}

function renderReview() {
    updateCaptureFlow();
    const box = $("review");
    box.replaceChildren();
    if (!draft)
        return;
    const source = state.contacts.find(c => c.id === draft.contact_id);
    box.append(
        node("h4", `Review for ${source.name} · ${draft.input.date}`),
        node(
            "p",
            `Source: ${draft.result.model || "manual"}. Approval saves selected items and reuses any identical saved note.`,
            "small muted"
        )
    );
    if (draft.result.complete === false)
        box.append(node(
            "div",
            "Extraction is incomplete. Add missing items manually or split the note before relying on it.",
            "notice"
        ));
    for (const w of draft.result.warnings || [])
        box.append(node("p", w, "uncertainty"));
    // A long note was read section by section (issue #21): say what happened to each section.
    if ((draft.result.sections || []).length) {
        const panel = node("details");
        panel.append(node("summary", `Sections of this note (${draft.result.sections.length})`));
        for (const s of draft.result.sections)
            panel.append(node(
                "p",
                `${s.label} · ${s.status === "ok" ? `${s.items} proposal${s.items === 1 ? "" : "s"}` : s.status}`
                    + (s.reference_date ? ` · read against ${s.reference_date}` : "")
                    + (s.message ? ` · ${s.message}` : ""),
                s.status === "ok" ? "small muted" : "small uncertainty"
            ));
        box.append(panel);
    }
    if (!reviewRows.length && draft.result.mode !== "manual")
        box.append(node(
            "p",
            draft.result.complete === false
                ? "No follow-ups returned. Extraction is incomplete; check the note and add any missing actions."
                : draft.result.items.length
                    ? "No items left in this review. Add an action manually or close this review."
                    : "No follow-ups found. You can add an action manually or close this review.",
            "empty"
        ));
    reviewRows.forEach((item, pos) => {
        const card = node("div", undefined, "item"),
            label = node("label", undefined, "check"),
            check = document.createElement("input");
        check.type = "checkbox";
        check.checked = item.selected !== false;
        check.addEventListener(
            "change",
            () => {
                item.selected = check.checked;
                reviewDirty = true;
            }
        );
        label.append(check, document.createTextNode("Include in approved tracker"));
        if (item.section)
            card.append(node("p", `From: ${item.section}` + (item.reference_date ? ` · timing read against ${item.reference_date}` : ""), "small muted section-tag"));
        if (item.possible_duplicate_of)
            card.append(node("p", `Possible duplicate of: ${item.possible_duplicate_of}`, "uncertainty"));
        card.append(label, reviewInput("Action / waiting thread", item.text, "textarea", v => item.text = v));
        card.append(selectField(
            "Status",
            [{
                id: "open",
                name: "To do"
            }, {
                id: "waiting",
                name: "Waiting for response"
            }, {
                id: "done",
                name: "Done"
            }],
            item.status,
            v => item.status = v
        ));
        card.append(selectField(
            "Company tag",
            state.companies,
            item.company_id,
            v => {
                item.company_id = v;
                item.target_contact_id = null;
                item.create_contact = false;
                renderReview();
            }
        ));
        card.append(selectField(
            "Target connection (different from source if needed)",
            state.contacts.filter(c => c.company_id === item.company_id),
            item.target_contact_id,
            v => {
                item.target_contact_id = v || null;
                item.create_contact = false;
                item.target_name = v ? state.contacts.find(c => c.id === v).name : "";
                renderReview();
            },
            "Unlinked mention / company-level item"
        ));
        if (!item.target_contact_id) {
            card.append(reviewInput("Connection name / mention (optional)", item.target_name, "text", v => item.target_name = v));
            const createLabel = node("label", undefined, "check"), create = document.createElement("input");
            create.type = "checkbox";
            create.checked = !!item.create_contact;
            create.addEventListener(
                "change",
                () => {
                    item.create_contact = create.checked;
                    reviewDirty = true;
                }
            );
            createLabel.append(
                create,
                document.createTextNode("Also create this contact when I approve (explicit consent)")
            );
            card.append(createLabel);
        }
        // Issue #20: a rule-based suggestion for vague timing. It is only a proposal; the due
        // date stays blank (and nothing is saved as a deadline) until the user clicks Use this date.
        const suggestionBox = node("p", undefined, "suggestion small");
        let dateTaken = false, suggestionRequest = 0, suggestionTimer = null;
        const renderSuggestion = () => {
            suggestionBox.replaceChildren();
            const found = item.suggestion;
            let shown = true;
            if (dateTaken && item.due_date && found && item.due_date === found.date) {
                suggestionBox.append(document.createTextNode(`Date taken from the suggestion for "${found.phrase}". Edit or clear it if it is wrong.`));
            }
            else if (!item.due_date && found) {
                const use = node("button", "Use this date", "secondary");
                use.type = "button";
                use.addEventListener("click", () => {
                    // A suggestion about an earlier timing phrase must never be accepted (stale button).
                    if (item.suggestion !== found || item.due_date)
                        return;
                    item.due_date = found.date;
                    dateTaken = true;
                    reviewDirty = true;
                    dateField.children[dateField.children.length - 1].value = found.date;
                    renderSuggestion();
                });
                suggestionBox.append(
                    document.createTextNode(`Suggested from "${found.phrase}": ${found.date}. ${found.explanation}. Not saved unless you use it. `),
                    use
                );
            }
            else
                shown = false;
            suggestionBox.hidden = !shown;
        };
        const dateField = reviewInput(
            "Due / follow-up date (optional, user reviewed)",
            item.due_date,
            "date",
            v => {
                item.due_date = v || null;
                renderSuggestion();
            }
        );
        card.append(dateField, suggestionBox);
        const original = item.index === null ? null : draft.result.items[item.index];
        card.append(reviewInput(
            "Timing as written (optional; keep the date blank if no exact day was agreed)",
            item.time_window,
            "text",
            v => {
                item.time_window = v;
                dateTaken = false;
                // Withdraw the old suggestion at once; the new one arrives after the pause. A date the user
                // already accepted or typed stays in the due date field.
                item.suggestion = null;
                renderSuggestion();
                clearTimeout(suggestionTimer);
                const request = ++suggestionRequest;
                suggestionTimer = setTimeout(async () => {
                    let found = null;
                    try {
                        found = (await api("/api/suggest-date", {time_window: v, date: item.reference_date || draft.input.date})).suggestion;
                    }
                    catch (e) {
                        found = null;
                    }
                    if (request === suggestionRequest) {
                        item.suggestion = found;
                        renderSuggestion();
                    }
                }, 400);
            }
        ));
        renderSuggestion();
        card.append(reviewInput("Uncertainty or condition to keep", item.uncertainty, "textarea", v => item.uncertainty = v));
        if (original) {
            card.append(node("blockquote", original.quote));
        }
        else
            card.append(node("p", "Manual correction/addition — not an AI-extracted item.", "small muted"));
        const remove = node("button", "Remove from review", "secondary");
        remove.addEventListener(
            "click",
            () => {
                reviewRows.splice(pos, 1);
                reviewDirty = true;
                renderReview();
            }
        );
        card.append(remove);
        box.append(card);
    });
    const buttons = node("div", undefined, "button-row"),
        add = node("button", "Add missed item manually", "secondary"),
        save = node("button", "Save review progress", "secondary"),
        approve = node("button", "Approve selected & save"),
        discard = node("button", "Discard draft", "secondary");
    add.addEventListener(
        "click",
        () => {
            reviewRows.push({
                index: null,
                text: "",
                due_date: null,
                status: "open",
                company_id: source.company_id,
                target_contact_id: null,
                target_name: "",
                create_contact: false,
                selected: true,
                actor: "user",
                time_window: "",
                uncertainty: ""
            });
            reviewDirty = true;
            renderReview();
        }
    );
    save.addEventListener(
        "click",
        () => busy(
            save,
            async () => {
                await api("/api/draft/save", {
                    draft_id: draft.id,
                    items: reviewRows
                });
                reviewDirty = false;
                await refresh();
                status("Review progress saved. Reload and resume it; no actions approved yet.");
            }
        )
    );
    approve.addEventListener(
        "click",
        () => busy(
            approve,
            async () => {
                const items = reviewRows.filter(i => i.selected !== false);
                const result = await api(
                    "/api/approve",
                    {
                        draft_id: draft.id,
                        items,
                        review_items: reviewRows,
                        allow_duplicate: $("allow-duplicate").checked
                    }
                );
                draft = null;
                reviewDirty = false;
                box.replaceChildren();
                await refresh();
                $("actions").scrollIntoView({
                    behavior: "smooth"
                });
                status(`Saved ${result.saved} approved item(s) to the action tracker.${result.note_reused ? " Existing source note reused." : " Source note saved."} Clear active filters if needed to see every item.`);
            }
        )
    );
    discard.addEventListener(
        "click",
        () => busy(
            discard,
            async () => {
                await api("/api/discard", {
                    draft_id: draft.id
                });
                draft = null;
                reviewDirty = false;
                box.replaceChildren();
                await refresh();
                status("Draft discarded. No actions or notes added by this draft.");
            }
        )
    );
    const close = node("button", "Save & close review", "secondary");
    close.addEventListener(
        "click",
        () => busy(
            close,
            async () => {
                await api("/api/draft/save", {
                    draft_id: draft.id,
                    items: reviewRows
                });
                draft = null;
                reviewDirty = false;
                box.replaceChildren();
                await refresh();
                status("Review saved and closed. Resume it from pending reviews when ready.");
            }
        )
    );
    const duplicateLabel = node("label", undefined, "check"),
        duplicate = document.createElement("input");
    duplicate.type = "checkbox";
    duplicate.id = "allow-duplicate";
    duplicateLabel.append(
        duplicate,
        document.createTextNode("Allow an intentional duplicate action (normally blocked)")
    );
    buttons.append(add, save, close, approve, discard);
    box.append(duplicateLabel, buttons);
}

// Capture actions: saving a note and requesting AI are separate requests.

function capture() {
    return {
        contact_id: $("contact").value,
        date: $("note-date").value,
        text: $("note-text").value
    };
}
$("extract").addEventListener(
    "click",
    () => captureTask(async () => {
        if (draft)
            throw Error("Save and close or finish the current review first.");
        if (!savedCapture())
            throw Error("Save this note before requesting AI follow-ups.");
        const input = capture(),
            progress = $("extract-progress");
        try {
            // Only a long note is told how it will be read; a short note goes straight to the one request, as before.
            if (input.text.replace(NOTE_ENDS, "").length > LONG_NOTE_CHARS) {
                let plan = null;
                try {
                    plan = await api("/api/note-plan", input);
                }
                catch (e) {
                    plan = {long: true, sections: [], seconds_limit: 180};
                }
                if (plan.long) {
                    const minutes = Math.ceil((plan.seconds_limit || 180) / 60);
                    progress.textContent = plan.sections.length
                        ? `This note is long: extracting it in ${plan.sections.length} sections. This can take up to about ${minutes} minutes. Keep this page open; nothing is saved until you approve.`
                        : `This note is long and may be extracted in several sections. This can take up to about ${minutes} minutes. Keep this page open; nothing is saved until you approve.`;
                    progress.hidden = false;
                }
            }
            const result = await api("/api/extract", input);
            showReview(result.draft);
            await refresh();
            status("Review the AI proposals below. No actions have been approved.");
        }
        finally {
            progress.hidden = true;
            progress.textContent = "";
        }
    })
);
$("manual-review").addEventListener(
    "click",
    () => captureTask(async () => {
        if (draft)
            throw Error("Use Add missed item manually inside the current review.");
        const input = capture();
        if (!input.text.trim())
            input.text = "Manual action entry (user created).";
        const result = await api("/api/manual-draft", input);
        showReview(result.draft);
        reviewRows.push({
            index: null,
            text: "",
            due_date: null,
            status: "open",
            company_id: currentContact().company_id,
            target_contact_id: null,
            target_name: "",
            create_contact: false,
            selected: true
        });
        reviewDirty = true;
        renderReview();
        status("Enter your manual action below, then approve it to add it to the tracker.");
    })
);
$("save-note").addEventListener(
    "click",
    () => captureTask(async () => {
        if (draft)
            throw Error("Save and close or finish the current review first.");
        const result = await api("/api/save-note", capture());
        noteDirty = false;
        await refresh();
        status(result.reused
            ? "This note is already saved. You can now suggest follow-ups with AI."
            : "Note saved. Next, suggest follow-ups with AI or add an action manually.");
    })
);

// Question kinds (issue #6, part E): the label is the model's own claim, shown as a small tag; replies without one show no tag.
const KIND_LABELS = {follow_up: "Follow up", clarify: "Clarify", perspective: "Their view", next_step: "Next step"};

// Readable name for a retrieved source (contact:<id>, company:<id>, note:<id>, action:<id>).
const SOURCE_KINDS = {contact: "Contact details", company: "Company details", note: "Conversation note"};
const ACTION_STATUS_LABELS = {waiting: "Waiting for response", open: "To do"};
function sourceLabel(source) {
    if (source.id.startsWith("action:"))
        return `${ACTION_STATUS_LABELS[source.status] || "Action"} · tracker action` + (source.date ? ` · from note ${source.date}` : "");
    return (SOURCE_KINDS[source.id.split(":")[0]] || source.id) + (source.date ? ` · ${source.date}` : "");
}

// Conversation topics: ignore responses made stale by a context change.
$("suggest").addEventListener(
    "click",
    () => busy(
        $("suggest"),
        async () => {
            const contactId = $("contact").value,
                history = $("use-history").checked,
                generation = ++requestGeneration;
            const purpose = $("purpose").value;
            const result = await api("/api/suggest", {
                contact_id: contactId,
                history,
                ...(purpose ? {purpose} : {})
            });
            if (generation !== requestGeneration || contactId !== $("contact").value) {
                status("Contact/context changed while generating. Previous results were not displayed.");
                return;
            }
            const container = $("suggestions"),
                cited = new Set(result.items.map(item => item.source_id)),
                hasNotes = result.sources.some(s => s.id.startsWith("note:")),
                actionCount = result.sources.filter(s => s.id.startsWith("action:")).length;
            container.replaceChildren(node(
                "p",
                `${result.model} · ${result.seconds}s · ${history ? "With history" : "Without history"} · ${result.attempts || 1} attempt(s)`,
                "small muted"
            ));
            if (result.purpose_label)
                container.append(node("p", `Purpose: ${result.purpose_label}.`, "small muted"));
            if ((result.avoided_topics || []).length)
                container.append(node("p", `Avoiding ${result.avoided_topics.length} topic${result.avoided_topics.length === 1 ? "" : "s"} you marked do not raise: ${result.avoided_topics.join(", ")}.`, "small muted"));
            if (!hasNotes)
                container.append(node("p", history
                    ? (actionCount
                        ? "No conversation notes are recorded for this contact. Using contact and company details and your tracker actions."
                        : "No conversation history is recorded for this contact. Using contact and company details only.")
                    : "History is off. Using contact and company details only.", "notice"));
            if (actionCount)
                container.append(node("p", `Including ${actionCount} open or waiting action${actionCount === 1 ? "" : "s"} from your tracker.`, "small muted"));
            for (const w of result.warnings || [])
                container.append(node("p", w, "uncertainty"));
            for (const item of result.items) {
                const card = node("div", undefined, "item"),
                    source = result.sources.find(s => s.id === item.source_id) || {id: item.source_id},
                    sourceLink = node("a", sourceLabel(source), "source");
                sourceLink.href = "#evidence-" + item.source_id;
                if (KIND_LABELS[item.kind])
                    card.append(node("span", KIND_LABELS[item.kind], "kind-tag"));
                card.append(
                    node("h4", item.question),
                    node("p", item.rationale, "small muted"),
                    sourceLink,
                    node("blockquote", item.quote)
                );
                // Ratings are optional, local feedback, independent of generation and actions.
                if (item.feedback_id) {
                    const ratingRow = node("div", undefined, "button-row");
                    const ratingStatus = node("span", "Optional: was this question useful?", "small muted");
                    ratingStatus.setAttribute("role", "status");
                    const useful = node("button", "Useful", "secondary");
                    const notUseful = node("button", "Not useful", "secondary");
                    for (const [button, rating] of [[useful, "useful"], [notUseful, "not_useful"]]) {
                        button.type = "button";
                        button.setAttribute("aria-pressed", "false");
                        button.addEventListener("click", async () => {
                            useful.disabled = notUseful.disabled = true;
                            try {
                                await api("/api/topic-feedback", {feedback_id: item.feedback_id, rating});
                                useful.setAttribute("aria-pressed", String(rating === "useful"));
                                notUseful.setAttribute("aria-pressed", String(rating === "not_useful"));
                                ratingStatus.textContent = `Saved locally: ${rating === "useful" ? "Useful" : "Not useful"}. You can change your rating.`;
                            } catch (error) {
                                ratingStatus.textContent = `Rating was not saved. ${error.message}`;
                            } finally {
                                useful.disabled = notUseful.disabled = false;
                            }
                        });
                    }
                    ratingRow.append(useful, notUseful, ratingStatus);
                    card.append(ratingRow);
                }
                container.append(card);
            }
            const evidence = node("details");
            evidence.open = true;
            evidence.append(node("summary", "Context used"));
            for (const s of result.sources) {
                const entry = node("div", undefined, "history-note");
                entry.id = "evidence-" + s.id;
                entry.append(node("strong", `${sourceLabel(s)} · ${cited.has(s.id) ? "used by a question" : "not cited"}`));
                // Older notes added beyond the newest six say why (display only; the model is never sent this).
                if (s.reason)
                    entry.append(node("div", `Why this older note was included: ${s.reason}`, "small muted"));
                entry.append(node("div", s.text));
                evidence.append(entry);
            }
            container.append(evidence);
            if (!result.items.length)
                container.append(node("div", "Not enough saved context to suggest questions. Save a conversation note for this contact, include prior conversation history, and try again.", "empty"));
            status("Conversation questions generated. No tracker changes.");
        }
    )
);

// Example, contact, filter, and dirty-state event handlers.
$("load-example").addEventListener(
    "click",
    () => {
        if (draft) {
            status("Resolve the active review before loading another example.", true);
            return;
        }
        if (noteDirty && !confirm("Replace unsaved note changes with an example?"))
            return;
        noteDirty = true;
        const c = currentContact();
        $("note-text").value = `I agreed to send ${c.name} a one-page outline by ${state.today}. I asked ${c.name} how the team measures project impact and have not received a response yet. No follow-up date was set for that question.`;
        updateCaptureFlow();
        status("Example loaded. Save the note to continue.");
    }
);
$("contact").addEventListener(
    "change",
    () => {
        context();
        status(draft
            ? "The open review remains attached to its original source contact, shown in its heading. Tracker filters are unchanged."
            : "");
    }
);
$("use-history").addEventListener(
    "change",
    () => {
        requestGeneration++;
        $("suggestions").replaceChildren(node("div", "Context setting changed. Generate again to compare.", "empty"));
    }
);
$("update-windows").addEventListener(
    "click",
    () => busy(
        $("update-windows"),
        async () => {
            await refresh();
            status("Reminder settings applied. Tracker filters unchanged.");
        }
    )
);
for (const id of ["filter-company", "filter-contact", "filter-status", "filter-search"])
    $(id).addEventListener(id === "filter-search" ? "input" : "change", renderTracker);
$("clear-filters").addEventListener(
    "click",
    () => {
        for (const id of ["filter-company", "filter-contact", "filter-status", "filter-search"])
            $(id).value = "";
        renderTracker();
    }
);
for (const id of ["note-text", "note-date"])
    $(id).addEventListener("input", () => {
        noteDirty = true;
        updateCaptureFlow();
    });
window.addEventListener(
    "beforeunload",
    event => {
        if (reviewDirty || noteDirty) {
            event.preventDefault();
            event.returnValue = "";
        }
    }
);

// People: add and edit contacts and companies (issue #38). Nothing is created or changed until the user clicks Save.
const PRIVACY_NOTE = "AI features send a contact's details and notes to the AI provider when you use them. Use fictional data unless you are comfortable with that.";
const PRIORITY_CHOICES = [{id: "1", name: "1 (highest)"}, {id: "2", name: "2"}, {id: "3", name: "3"}];

function openPeopleForm(box, title, specs, values, submit, intro) {
    box.replaceChildren();
    box.hidden = false;
    const form = node("div", undefined, "card people-form"),
        fields = {},
        decision = node("div"),
        message = node("p", undefined, "small"),
        close = () => {
            box.replaceChildren();
            box.hidden = true;
        };
    form.append(node("h4", title));
    if (intro)
        form.append(node("p", intro, "small muted"));
    for (const spec of specs) {
        const wrap = node("label", spec.label);
        let input;
        if (spec.type === "textarea") {
            input = document.createElement("textarea");
            input.rows = 2;
        }
        else if (spec.type === "select") {
            input = node("select");
            options(input, spec.options);
        }
        else {
            input = document.createElement("input");
            input.type = spec.type || "text";
        }
        input.value = values[spec.key] ?? "";
        fields[spec.key] = input;
        wrap.append(input);
        form.append(wrap);
    }
    form.append(node("p", PRIVACY_NOTE, "small muted"), decision, message);
    const save = node("button", "Save"),
        cancel = node("button", "Cancel", "secondary"),
        row = node("div", undefined, "button-row"),
        ui = {
            fields,
            close,
            decision,
            say: (text, error = false) => {
                message.textContent = text;
                message.className = error ? "small error" : "small";
            }
        };
    cancel.addEventListener("click", close);
    save.addEventListener(
        "click",
        async () => {
            save.disabled = true;
            decision.replaceChildren();
            ui.say("Saving…");
            try {
                await submit(Object.fromEntries(Object.entries(fields).map(([k, el]) => [k, el.value])), ui);
            }
            catch (e) {
                ui.say(e.message, true);
            }
            finally {
                save.disabled = false;
            }
        }
    );
    row.append(save, cancel);
    form.append(row);
    box.append(form);
}

// Switch the picker to a contact only when no note or review would be left attached to the wrong person.
function selectContactIfSafe(id, name) {
    if (noteDirty || draft || $("note-text").value.trim()) {
        status(`${name} is ready, but the picker stays on ${currentContact().name} because you have an unsaved note or review. Select ${name} when you are ready.`);
        return false;
    }
    $("contact").value = id;
    context();
    status(`Now showing ${name}.`);
    return true;
}

async function afterPeopleChange() {
    await refresh();
    if (draft)
        renderReview();
}

function duplicatePanel(ui, result, onSame, onDifferent, move) {
    const label = result.kind === "company" ? "company" : "person";
    ui.decision.replaceChildren(node(
        "p",
        `A ${result.kind} named "${result.existing[0].name}" already exists. Is this the same ${label}?`,
        "uncertainty"
    ));
    for (const found of result.existing.slice(0, 3)) {
        const where = [found.company_name, found.role].filter(Boolean).join(" · "),
            same = node("button", `Yes, use ${found.name}${where ? " (" + where + ")" : ""}`, "secondary");
        same.addEventListener("click", () => onSame(found));
        ui.decision.append(same);
        // Issue #47: the same person added under another company can be moved there instead of duplicated.
        if (move && found.company_id && found.company_id !== move.company.id) {
            const moveButton = node("button", `Move ${found.name} to ${move.company.name}`, "secondary");
            moveButton.addEventListener("click", () => move.run(found));
            ui.decision.append(moveButton);
        }
    }
    const different = node("button", `No, add a different ${label}`, "secondary");
    different.addEventListener("click", () => {
        ui.decision.replaceChildren(node(
            "p",
            `Add a detail to the name so they can be told apart, for example "${result.existing[0].name} (${result.kind === "company" ? "West office" : "Cedar Impact"})", then Save.`,
            "small"
        ));
        onDifferent();
    });
    ui.decision.append(different);
}

// Issue #47: moving a contact to another company needs a confirmation that says what stays and what changes.
function confirmMove(ui, request, result) {
    const count = result.notes,
        stays = count ? `${count} saved ${count === 1 ? "note stays" : "notes stay"} credited to ${result.from.name}. ` : "";
    ui.say("");
    ui.decision.replaceChildren(node(
        "p",
        `Move ${result.contact.name} from ${result.from.name} to ${result.to.name}? ${stays}New notes count for ${result.to.name}, and existing actions keep their company tag.`,
        "uncertainty"
    ));
    const confirm = node("button", `Confirm move to ${result.to.name}`, "secondary");
    confirm.addEventListener("click", async () => {
        confirm.disabled = true;
        try {
            const done = await api("/api/contact/update", {...request, confirm_move: true});
            ui.close();
            await afterPeopleChange();
            status(`${done.contact.name} now belongs to ${result.to.name}. ${count ? `Their ${count} saved ${count === 1 ? "note stays" : "notes stay"} credited to ${result.from.name}.` : ""}`.trim());
        }
        catch (e) {
            ui.say(e.message, true);
            confirm.disabled = false;
        }
    });
    ui.decision.append(confirm);
}

async function moveExistingContact(ui, found, company) {
    const current = state.contacts.find(x => x.id === found.id) || found,
        request = {contact_id: found.id, name: current.name, role: current.role || "", context: current.context || "", company_id: company.id};
    try {
        const result = await api("/api/contact/update", request);
        if (result.needs_decision === "move_company")
            confirmMove(ui, request, result);
        else {
            ui.close();
            await afterPeopleChange();
        }
    }
    catch (e) {
        ui.say(e.message, true);
    }
}

function openNewContactForm() {
    let confirmNew = false;
    openPeopleForm(
        $("contact-form"),
        "Add a contact",
        [
            {key: "name", label: "Name"},
            {key: "company_id", label: "Company", type: "select", options: state.companies},
            {key: "role", label: "Role (optional)"},
            {key: "context", label: "Context (optional)", type: "textarea"}
        ],
        {company_id: currentContact()?.company_id},
        async (body, ui) => {
            const result = await api("/api/contact/create", {...body, confirm_new: confirmNew});
            if (result.needs_decision) {
                ui.say("");
                const chosen = state.companies.find(x => x.id === body.company_id);
                duplicatePanel(
                    ui,
                    result,
                    found => {
                        ui.close();
                        if (found.id === currentContact()?.id)
                            status(`Using the existing contact ${found.name}.`);
                        else
                            selectContactIfSafe(found.id, found.name);
                    },
                    () => {
                        confirmNew = true;
                    },
                    chosen ? {company: chosen, run: found => moveExistingContact(ui, found, chosen)} : undefined
                );
                return;
            }
            const added = result.contact;
            ui.close();
            await afterPeopleChange();
            if (!selectContactIfSafe(added.id, added.name))
                status(`Contact added: ${added.name}. The picker stays on ${currentContact().name} because you have an unsaved note or review. Select ${added.name} when you are ready.`);
            else
                status(`Contact added: ${added.name}.`);
        }
    );
}

function openEditContactForm() {
    const c = currentContact();
    if (!c)
        return;
    const company = state.companies.find(x => x.id === c.company_id);
    openPeopleForm(
        $("contact-form"),
        `Edit ${c.name}`,
        [
            {key: "name", label: "Name"},
            {key: "company_id", label: "Company", type: "select", options: state.companies},
            {key: "role", label: "Role (optional)"},
            {key: "context", label: "Context (optional)", type: "textarea"}
        ],
        c,
        async (body, ui) => {
            const request = {...body, contact_id: c.id},
                result = await api("/api/contact/update", request);
            if (result.needs_decision === "move_company") {
                confirmMove(ui, request, result);
                return;
            }
            ui.close();
            await afterPeopleChange();
            status(`Saved changes to ${result.contact.name}. Saved notes and actions are unchanged.`);
        },
        `Currently at ${company.name}. Choosing another company asks you to confirm first; saved notes stay with the company they were saved under.`
    );
}

function openNewCompanyForm() {
    let confirmNew = false;
    openPeopleForm(
        $("company-form"),
        "Add a company",
        [
            {key: "name", label: "Company name"},
            {key: "priority", label: "Your priority", type: "select", options: PRIORITY_CHOICES},
            {key: "deadline", label: "Application deadline (optional)", type: "date"},
            {key: "context", label: "Context (optional)", type: "textarea"}
        ],
        {priority: "2"},
        async (body, ui) => {
            const result = await api("/api/company/create", {...body, priority: Number(body.priority), confirm_new: confirmNew});
            if (result.needs_decision) {
                ui.say("");
                duplicatePanel(
                    ui,
                    result,
                    found => {
                        ui.close();
                        status(`Using the existing company ${found.name}. Nothing was added.`);
                    },
                    () => {
                        confirmNew = true;
                    }
                );
                return;
            }
            ui.close();
            await afterPeopleChange();
            status(`Company added: ${result.company.name}.`);
        }
    );
}

function openCompanyForm(company) {
    openPeopleForm(
        $("company-form"),
        `Edit ${company.name}`,
        [
            {key: "name", label: "Company name"},
            {key: "priority", label: "Your priority", type: "select", options: PRIORITY_CHOICES},
            {key: "deadline", label: "Application deadline (optional; clear it to remove)", type: "date"},
            {key: "context", label: "Context (optional)", type: "textarea"}
        ],
        {...company, priority: String(company.priority), deadline: company.deadline || ""},
        async (body, ui) => {
            const result = await api("/api/company/update", {...body, priority: Number(body.priority), company_id: company.id});
            ui.close();
            await afterPeopleChange();
            status(`Saved changes to ${result.company.name}. Reminders now use the new values.`);
        }
    );
    $("company-form").scrollIntoView?.({behavior: "smooth"});
}

$("add-contact").addEventListener("click", openNewContactForm);
$("edit-contact").addEventListener("click", openEditContactForm);
$("add-company").addEventListener("click", openNewCompanyForm);

// Initial load.
refresh().catch(e => status(e.message, true));
