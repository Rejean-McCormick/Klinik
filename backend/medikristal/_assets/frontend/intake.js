"use strict";

const choices = document.querySelector("#choices");
const selection = document.querySelector("#selection");
const shortcut = document.querySelector("#recueil-raccourci");
const feedback = document.querySelector("#feedback");
const legacyId = /^#[0-9a-f-]{36}$/i.test(location.hash) ? location.hash : null;
const tokenKey = "medikristalEpisodeToken";
const statuses = {draft: "Summary ready", submitted: "Awaiting receipt", received: "Received",
                  claimed: "Accepted for review", open: "Simulation in progress", closed: "Episode closed"};
let catalogue;
let session = {};
let record;
let current = {screen: "home"};
let trail = [];
let chosen = new Set();
let unspecified = false;
let busy = false;
let pending;

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, char =>
    ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[char]));
}

function button(action, label, value = "", pressed) {
  const state = pressed === undefined ? "" : ` aria-pressed="${pressed}"`;
  return `<button type="button" data-action="${action}" data-value="${esc(value)}"${state}>${esc(label)}</button>`;
}

const options = (...items) => `<div class="intake-options">${items.join("")}</div>`;
const toolbar = (...items) => `<div class="actions">${items.join("")}</div>`;
const family = (id) => catalogue.families.find((item) => item.id === id);
const label = (id) => record?.motifs.find((item) => item.id === id)?.label ?? catalogue.motifs[id];

function notice(message = "") {
  feedback.hidden = !message;
  feedback.textContent = message;
}

async function request(path, method = "GET", body, revision) {
  const headers = {};
  const token = sessionStorage.getItem(tokenKey);
  if (token) headers.Authorization = `Bearer ${token}`;
  if (method !== "GET") {
    headers["Content-Type"] = "application/json";
    const signature = JSON.stringify([token, path, method, body, revision]);
    pending ??= {signature, key: crypto.randomUUID(), path, method, body, revision};
    if (pending.signature !== signature) throw new Error("The previous request is still awaiting confirmation.");
    headers["Idempotency-Key"] = pending.key;
    if (revision !== undefined) headers["If-Match"] = `"${revision}"`;
  }
  const response = await fetch("/api/v2/intake" + path, {method, headers, body: JSON.stringify(body), cache: "no-store"});
  const data = await response.json();
  if (method !== "GET" && response.status < 500) pending = undefined;
  if (!response.ok) {
    const error = new Error(data.detail || "Action unavailable.");
    error.status = response.status;
    throw error;
  }
  return data;
}

function move(next) {
  trail.push(current);
  current = next;
  render();
}

function openFamilies(list) {
  move(list.length === 1 ? {screen: "family", id: list[0]} : {screen: "all", list});
}

function renderSelection() {
  const count = chosen.size + symptomBoard.size() + Number(unspecified);
  const collecting = ["home", "legacy", "all", "family", "guide"].includes(current.screen);
  selection.hidden = !collecting || count === 0;
  shortcut.hidden = selection.hidden;
  if (selection.hidden) return;
  shortcut.innerHTML = button("show-selection", count === 1 ? "View my selection · 1" : `View my selection · ${count}`)
    + button("save", record ? "Save changes" : "Prepare summary");
  shortcut.querySelector('[data-action="save"]').classList.add("primary");
  selection.innerHTML = `<h2 id="selection-heading" tabindex="-1">Your selection</h2>
    <ul class="intake-selection">
    ${[...chosen].map(id => `<li>${button("remove", "Remove · " + label(id), id)}</li>`).join("")}
    ${unspecified ? `<li>${button("unset", "Remove · Unspecified concern")}</li>` : ""}</ul>
    ${symptomBoard.size() ? `<ul class="finding-list">${symptomBoard.rows()}</ul>` : ""}
    ${current.screen !== "home" ? toolbar(button("home", "Add a concern")) : ""}`;
}

function renderSummary() {
  const primary = record.can_simulate ? button("simulate", "Continue to questionnaire")
    : record.in_simulation ? `<a href="/episodes?atelier=1#${esc(record.id)}">Resume workflow</a>`
    : current.reviewer && record.status === "submitted" ? button("receive", "Confirm receipt")
    : current.reviewer && record.status === "received" ? button("claim", "Accept for review")
    : !current.reviewer && record.editable && session.submit && record.status === "draft"
      ? button("submit", "Send to the team") : "";
  const explanation = record.can_simulate ? "The workspace questionnaire uses concerns covered by its fictional scenarios."
    : record.simulation_uncovered ? "No fictional exercise matches this intake."
    : record.in_simulation ? "Return to the questionnaire and results for the same episode."
    : "A professional assessment is still needed to determine next steps.";
  return `<h2>${esc(statuses[record.status])}</h2><p>${esc(explanation)}</p>
    <h3>What you reported</h3><ul>
    ${record.motifs.map(item => `<li>${esc(item.label)}</li>`).join("")}
    ${record.unspecified ? "<li>Unspecified concern</li>" : ""}</ul>
    ${symptomBoard.readout(record.reported_symptoms)}
    ${primary ? `<div class="actions intake-primary">${primary}</div>` : ""}
    ${toolbar(
      record.editable && !current.reviewer && !record.in_simulation ? button("edit", "Edit concerns") : "",
      record.can_export ? button("casefile", "Private episode record") : "",
      current.reviewer ? button("queue", "Back to queue") : record.status !== "draft" && !record.in_simulation
        ? button("refresh", "Refresh status") : "")}
    <p><a href="https://sante.quebec/aide-et-ressources/services/811/">Québec · Info-Santé et Info-Social 811</a></p>`;
}

const eventNames = {intake_created: "Intake saved", motifs_updated: "Concerns updated",
  symptoms_updated: "Reported symptoms updated", handoff_changed: "Handoff to team",
  simulation_started: "Fictional questionnaire started", answer_recorded: "Answer saved",
  order_requested: "Investigation requested", task_accepted: "Request accepted", task_completed: "Task completed",
  order_cancelled: "Request canceled", result_received: "Result received", result_corrected: "Result corrected",
  decision_signed: "Decision signed", decision_review_required: "Decision requires review"};
const resultNames = {positive: "Positive", negative: "Negative", indeterminate: "Indeterminate",
  unusable: "Unusable sample", not_performed: "Not performed"};

function renderFile() {
  const file = current.file;
  const date = item => esc(new Date(item.recorded_at).toLocaleString("en-CA"));
  const history = file.timeline.flatMap(item => (item.events || []).map(event =>
    `<li><strong>${esc(eventNames[event.kind])}</strong>${event.label ? " · " + esc(event.label) : ""}
    ${event.value ? " · " + esc(event.kind === "handoff_changed" ? statuses[event.value] : resultNames[event.value]) : ""}
    <span class="meta"> · ${date(item)}</span></li>`));
  return `<p>Private access</p>
  <h2>Reported concerns and observations</h2><ul>${file.observations.map(item => `<li>${esc(item.label)}</li>`).join("")}</ul>
  ${symptomBoard.readout(file.reported_symptoms)}
  ${file.workflow.review_required ? '<p class="next"><strong>Decision requires review after a new result.</strong></p>' : ""}
  <h2>Timeline</h2><ol class="rows">${history.join("")}</ol>
  <details><summary>Revision details</summary><ol class="rows">${file.timeline.map(item =>
    `<li>Revision ${item.revision} · ${date(item)}</li>`).join("")}</ol></details>
  ${toolbar(button("back", "Back to summary"), button("download", "Download private record"))}`;
}

function render(focus = true) {
  const back = trail.length ? button("back", "Back") : "";
  let title;
  let content;
  if (current.screen === "home") {
    title = "What brings you here today?";
    content = symptomBoard.render();
  } else if (current.screen === "legacy" || current.screen === "all") {
    const home = current.screen === "legacy";
    const groups = home ? catalogue.families.filter(item => item.shortcut)
      : current.list ? current.list.map(family) : catalogue.families;
    title = home ? "Other concerns" : "Categories";
    content = options(...groups.map(item => button("family", item.label, item.id)))
      + toolbar(back, home ? button("all", "All categories") : "", button("guide", "Help me choose"));
  } else if (current.screen === "family") {
    const group = family(current.id);
    title = group.label;
    content = options(...group.motifs.map(id => button("add", catalogue.motifs[id], id, chosen.has(id))))
      + toolbar(back, button("guide", "I cannot find my concern"));
  } else if (current.screen === "guide") {
    title = "What best describes the situation?";
    content = options(...catalogue.guide.map(([name], index) => button("guided", name, index)))
      + toolbar(back, button("unknown", "I am still unsure"));
  } else if (current.screen === "summary") {
    title = "Your next step";
    content = renderSummary();
  } else if (current.screen === "casefile") {
    title = "Private episode record";
    content = renderFile();
  } else {
    title = current.screen === "queue" ? "Review queue" : "My intakes";
    content = current.rows.length ? options(...current.rows.map(item => button("open",
      new Date(item.updated_at).toLocaleString("en-CA") + " · " + statuses[item.status], item.id)))
      : "<p>No intakes in this workspace.</p>";
  }
  choices.innerHTML = `<h1 id="heading" tabindex="-1">${esc(title)}</h1>${content}`;
  renderSelection();
  const primary = choices.querySelector(".intake-primary button");
  primary?.classList.add("primary");
  if (focus) choices.querySelector("h1").focus();
}

function signIn() {
  choices.innerHTML = '<h1 id="heading">Access Klinik</h1><form id="token-form" class="fields">'
    + '<label>Access token<input name="token" type="password" autocomplete="off" required></label>'
    + '<button type="submit">Open</button></form>';
  choices.querySelector("input").focus();
}

function download() {
  const file = current.file;
  const link = document.createElement("a");
  const url = URL.createObjectURL(new Blob([JSON.stringify(file, null, 2)], {type: "application/json"}));
  link.href = url;
  link.download = `episode-${file.episode.id}-r${file.episode.revision}.json`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function openRecord(id, reviewer = false) {
  record = await request("/episodes/" + id);
  current = {screen: "summary", reviewer};
  trail = [];
  render();
}

function reset() {
  chosen = new Set();
  symptomBoard.load();
  unspecified = false;
  record = undefined;
  current = {screen: "home"};
  trail = [];
  history.replaceState(null, "", "/episodes");
  render();
}

async function perform(action, value, target) {
  if (action === "new") return reset();
  if (action === "auth") {
    if (sessionStorage.getItem(tokenKey) && session.read) {
      sessionStorage.removeItem(tokenKey);
      reset();
      return init();
    }
    return signIn();
  }
  if (action === "show-selection") {
    document.querySelector("#selection-heading")?.focus();
    document.querySelector("#selection-heading")?.scrollIntoView({block: "start"});
    return;
  }
  if (action.startsWith("finding-")) {
    symptomBoard.action(action, value);
    if (action === "finding-edit" && current.screen !== "home") move({screen: "home"});
    else render(false);
    if (action === "finding-edit") document.querySelector("#finding-title")?.focus();
    else if (action === "finding-remove") {
      (selection.querySelector("button") ?? choices.querySelector("h1"))?.focus({preventScroll: true});
    } else {
      document.querySelector(`[data-action="${CSS.escape(action)}"][data-value="${CSS.escape(value)}"]`)?.focus({preventScroll: true});
    }
    return;
  }
  if (["home", "legacy", "all", "guide"].includes(action)) return move({screen: action});
  if (action === "family") return move({screen: "family", id: value});
  if (action === "guided") return openFamilies(catalogue.guide[Number(value)][1]);
  if (action === "back") {
    current = trail.pop() ?? {screen: "home"};
    return render();
  }
  if (action === "add") {
    chosen.add(value);
    target.setAttribute("aria-pressed", "true");
    notice(label(value) + " is among the reported concerns.");
    return renderSelection();
  }
  if (action === "remove" || action === "unset") {
    if (action === "remove") chosen.delete(value);
    else unspecified = false;
    return render();
  }
  if (action === "unknown") {
    unspecified = true;
    renderSelection();
    return shortcut.querySelector('[data-action="save"]').focus();
  }
  if (action === "list" || action === "queue") {
    current = {screen: action, rows: await request(action === "queue" ? "/episodes?queue=true" : "/episodes")};
    return render();
  }
  if (action === "open") return openRecord(value, current.screen === "queue");
  if (action === "refresh") return openRecord(record.id, current.reviewer);
  if (action === "edit") {
    chosen = new Set(record.motifs.map(item => item.id));
    symptomBoard.load(record.reported_symptoms);
    unspecified = record.unspecified;
    return move({screen: "home"});
  }
  if (action === "casefile") {
    const file = await request(`/episodes/${record.id}/casefile?version=2&revision=${record.revision}`);
    return move({screen: "casefile", file});
  }
  if (action === "download") return download();
  if (action === "save") {
    if (!session.collect) return signIn();
    const body = {motifs: [...chosen], unspecified, reported_symptoms: symptomBoard.payload()};
    record = record ? await request("/episodes/" + record.id, "PUT", body, record.revision)
      : await request("/episodes", "POST", body);
    current = {screen: "summary"};
    return render();
  }
  if (["simulate", "submit", "receive", "claim"].includes(action)) {
    const path = ["receive", "claim"].includes(action) ? "review/" + action : action;
    record = await request(`/episodes/${record.id}/${path}`, "POST", undefined, record.revision);
    if (action === "simulate") location.assign(`/episodes?atelier=1#${record.id}`);
    else render();
  }
}

async function init() {
  if (!catalogue) {
    const [legacy, symptoms] = await Promise.all([request("/catalog"), request("/symptom-catalog")]);
    symptomBoard.configure(symptoms);
    catalogue = legacy;
  }
  try { session = await request("/session"); }
  catch (error) { if (error.status !== 401) throw error; session = {}; }
  document.querySelector('[data-action="list"]').hidden = !session.read;
  document.querySelector('[data-action="queue"]').hidden = !session.review;
  document.querySelector("#practice").hidden = !session.local;
  document.querySelector('[data-action="auth"]').textContent =
    sessionStorage.getItem(tokenKey) && session.read ? "Sign out" : "Sign in";
  render(false);
  const params = new URLSearchParams(location.search);
  const id = params.get("recueil");
  // Presets only preselect declared motifs in the local fictitious atelier.
  // No request writes an episode until the person explicitly saves the summary.
  const presets = {"multi":["abdpain","cough"],"uncertain":["headache"],"correction":["backpain"]};
  const scenario = params.get("scenario");
  if (!id && session.local && scenario && Object.hasOwn(presets,scenario)
      && !record && !chosen.size && !symptomBoard.size() && presets[scenario].every(k=>Object.hasOwn(catalogue.motifs,k))) {
    chosen = new Set(presets[scenario]);
    render(false);
    const instruction = {multi:"Simulation : répondre aux fiches fictives Ventre et Toux; voir les choix d’examens.",
      uncertain:"Simulation : choisir « Incertain » au signal prioritaire pour observer l’abstention.",
      correction:"Simulation : terminer les examens fictifs, signer puis corriger un résultat."};
    notice(instruction[scenario]+" Aucun épisode n’est encore enregistré.");
    params.delete("scenario");
    history.replaceState(null,"",location.pathname+(params.size?"?"+params:"")+location.hash);
  }
  if (id && session.read) {
    await openRecord(id);
    if (params.get("dossier") === "1" && record.can_export) await perform("casefile");
  }
}

document.addEventListener("change", event => {
  if (event.target.id !== "body-zone" || busy || pending) return;
  symptomBoard.action("finding-zone", event.target.value);
  render(false);
  document.querySelector("#body-zone")?.focus({preventScroll: true});
});

document.addEventListener("click", async event => {
  const target = event.target.closest("button[data-action]");
  if (!catalogue || !target || busy) return;
  busy = true;
  try {
    notice();
    if (target.dataset.action === "retry" && pending) {
      const {path, method, body, revision} = pending;
      record = await request(path, method, body, revision);
      if (path.endsWith("/simulate")) location.assign(`/episodes?atelier=1#${record.id}`);
      else {
        current = {screen: "summary", reviewer: current.reviewer};
        render();
      }
    } else if (!pending) {
      await perform(target.dataset.action, target.dataset.value, target);
    }
  } catch (error) {
    if (error.status === 401) signIn();
    if (error.status === 412 && record) await openRecord(record.id, current.reviewer).catch(() => {});
    notice(error.message);
  } finally {
    busy = false;
    if (pending) {
      notice("The save is still awaiting confirmation.");
      feedback.insertAdjacentHTML("beforeend", " " + button("retry", "Retry the same request"));
    }
  }
});

document.addEventListener("submit", async event => {
  if (event.target.id !== "token-form") return;
  event.preventDefault();
  sessionStorage.setItem(tokenKey, String(new FormData(event.target).get("token")).trim());
  try { await init(); if (!session.read && !session.collect) { signIn(); notice("Access unavailable."); } }
  catch (error) { notice(error.message); }
});

if (legacyId) location.replace("/episodes?atelier=1" + legacyId);
else init().catch(error => notice(error.message));
