"use strict";
import {layoutConstellation, splitLabel} from "./konstellation-layout.mjs";

const screen = document.querySelector("#screen");
const message = document.querySelector("#message");
const labels = {present: "Present", absent: "Absent", unknown: "Uncertain", not_assessed: "Not assessed"};
const testNames = {screen: "the rapid test", direct: "the direct investigation", confirm: "the confirmatory investigation"};
const resultNames = {screen: "du test rapide", direct: "de the direct investigation", confirm: "de the confirmatory investigation"};
const reviewLabels = {
  confirmed: "Fictional syndrome A retained", excluded: "Fictional syndrome A excluded",
  no_indication: "No indication in this scenario"
};
const taskLabels = {queued: "Request queued", accepted: "Task accepted", completed: "Task completed"};
const money = new Intl.NumberFormat("en-CA", {style: "currency", currency: "CAD"});
let catalog;
let active;
let view = "home";
let writing = false;
let polling = false;

function escapeHtml(value) {
  const span = document.createElement("span");
  span.textContent = value ?? "";
  return span.innerHTML.replaceAll('"', "&quot;").replaceAll("'", "&#39;");
}
const h = escapeHtml;

function notify(text = "", error = false) {
  message.textContent = text;
  message.hidden = !text;
  message.classList.toggle("error", error);
}

async function api(path, method = "GET", body, revision) {
  const headers = {};
  const token = sessionStorage.getItem("medikristalEpisodeToken");
  if (token) headers.Authorization = `Bearer ${token}`;
  if (method !== "GET") {
    headers["Content-Type"] = "application/json";
    headers["Idempotency-Key"] = crypto.randomUUID();
    if (revision !== undefined) headers["If-Match"] = `"${revision}"`;
  }
  const response = await fetch(`/api/v2${path}`, {method, headers, body: JSON.stringify(body)});
  const value = await response.json();
  if (!response.ok) {
    const error = new Error(value.detail || "Action indisponible.");
    error.status = response.status;
    throw error;
  }
  return value;
}

function errorHandler(error) {
  if (error.status === 401) {
    screen.innerHTML = `<div class="panel"><h2 id="screen-heading">Access episodes</h2>
      <form id="sign-in" class="fields"><label>Jeton professionnel
      <input type="password" name="token" required autocomplete="off"></label>
      <button class="primary">Open</button></form></div>`;
    return;
  }
  notify(error.message || "The action failed.", true);
}

async function home() {
  view = "home";
  active = undefined;
  notify();
  const episodes = await api("/episodes");
  if (view !== "home") return;
  screen.innerHTML = `<div class="panel"><h2 id="screen-heading">My episodes</h2>
    ${catalog.permissions.collect ? `<form id="start" class="fields"><label>Which concern should be investigated?
    <input name="title" required maxlength="120" placeholder="Ex. Inconfort depuis ce matin"></label>
    <button class="primary">Open an episode</button></form>` : ""}
    <ul class="rows">${episodes.map(item => `<li><button type="button" data-open="${h(item.id)}">${h(item.title)}</button>
      <span class="meta">${item.status === "closed" ? "Closed" : "In progress"}</span></li>`).join("")}</ul>
    ${episodes.length ? "" : '<p class="meta">No open episodes.</p>'}
    </div>`;
}

function select(name, options, current) {
  return `<select name="${h(name)}">${Object.entries(options).map(([value, label]) =>
    `<option value="${h(value)}"${current === value ? " selected" : ""}>${h(label)}</option>`).join("")}</select>`;
}

function resultDelay(choice) {
  if (choice.conditional && Object.hasOwn(choice, "initial_minutes")) {
    const first = choice.initial_minutes === null ? "Time to first result unknown"
      : `${choice.initial_minutes} min to first result`;
    const second = choice.confirmation_minutes === null ? "confirmation time unknown"
      : `+${choice.confirmation_minutes} min si une confirmation est requise`;
    return `${first} · ${second}`;
  }
  return choice.minutes === null ? "Unknown delay" : `${choice.minutes} min to result`;
}

function renderConstellation(a) {
  const model = a.constellation;
  if (!model) return "";
  const live = model.outcomes.filter(n => n.status === "remaining");
  const pruned = model.outcomes.filter(n => n.status === "pruned");
  const cx = 500, cy = 310;
  // Konstellation's original radial layout; only reachable outcomes orbit the focus.
  const nodes = layoutConstellation(live, 1000, 620, cx, cy);
  const centerLabel = model.closed ? "Workflow closed" : a.assessment.phase === "collect" ? "Current question" :
    a.order && a.assessment.phase !== "urgent" ? "Awaiting result" : a.assessment.phase === "investigate" ? "Possible investigations" : "Scenario outcome";
  const count = `${model.remaining_count} / ${model.initial_count}`;
  const links = nodes.map(n => `<line data-orbit-id="${h(n.id)}" x1="${cx}" y1="${cy}" x2="${n.x}" y2="${n.y}" class="orbit-link"/>`).join("");
  const satellites = nodes.map(n => `<g class="orbit-node" data-orbit-id="${h(n.id)}" transform="translate(${n.x} ${n.y})">
    <title>${h(n.label)}</title><circle r="77"/><text text-anchor="middle">${splitLabel(n.label, 19).map((line, i, lines) =>
      `<tspan x="0" y="${(i - (lines.length - 1) / 2) * 22 + 5}">${h(line)}</tspan>`).join("")}</text></g>`).join("");
  const branchRows = model.branches.map(b => {
    const kept = model.outcomes.filter(n => b.outcomes.includes(n.id));
    const removed = live.filter(n => !b.outcomes.includes(n.id));
    return `<details class="orbit-branch" data-preview="${h(b.id)}"><summary>${h(b.label)} · ${b.outcomes.length} reachable outcome(s)${b.available === false ? " · unavailable" : ""}</summary>
      <p>${b.retry ? "Answer requires clarification: no reduction." : `Remaining: ${h(kept.map(n => n.label).join(" · ")) || "None"}`}</p>
      ${removed.length ? `<p>Sortiraient du parcours : ${h(removed.map(n => n.label).join(" · "))}</p>` : ""}
      ${b.reason ? `<p>${h(b.reason)}</p>` : ""}</details>`;
  }).join("");
  return `<section class="constellation panel" aria-labelledby="orbit-heading"><div class="orbit-header"><div>
      <h3 id="orbit-heading">Possibility constellation</h3><p>Reachable outcomes in the fictional scenario, not clinical probabilities.</p></div>
      <strong class="orbit-count">${h(count)}<small>issues accessibles</small></strong></div>
    <svg class="orbit-map" viewBox="0 0 1000 620" role="img" aria-label="${h(`${count} issues accessibles : ${live.map(n => n.label).join(", ")}`)}">
      <ellipse cx="500" cy="310" rx="350" ry="215" class="orbit-ring"/>${links}${satellites}
      <g class="orbit-center" transform="translate(500 310)"><circle r="106"/><circle r="93" class="orbit-inner"/>
        <text text-anchor="middle" y="-22">${h(centerLabel)}</text><text class="orbit-number" text-anchor="middle" y="25">${h(count)}</text>
        <text class="orbit-sub" text-anchor="middle" y="55">${model.closed ? "Final state" : "Reachable outcomes"}</text></g></svg>
    <p class="orbit-preview" role="status" hidden></p>
    <p class="orbit-caption">${model.closed ? "Scenario state at closure; does not replace the signed decision." : "Saved answers and received results recalculate the orbits. Corrections can reopen outcomes."}</p>
    <ul class="orbit-list" aria-label="Reachable outcomes">${live.map(n => `<li>${h(n.label)}</li>`).join("")}</ul>
    ${pruned.length ? `<details class="orbit-pruned"><summary>${pruned.length} issue(s) hors du parcours actuel</summary><ul>${pruned.map(n => `<li>${h(n.label)}</li>`).join("")}</ul></details>` : ""}
    ${branchRows ? `<div class="orbit-branches"><h4>Explore branches without saving an answer</h4>${branchRows}</div>` : ""}
    </section>`;
}

function renderEpisode() {
  const a = active;
  const phase = a.assessment;
  const open = a.status === "open";
  const permissions = catalog.permissions;
  const candidates = a.choices.map((choice, i) => `<div class="choice">
    <strong>${h(choice.label)}${choice.conditional ? " then confirmation depending on the result" : ""}</strong>
    <p class="meta">${h(resultDelay(choice))}
      · ${choice.expected_cost_minor === null ? "Unknown cost" : money.format(choice.expected_cost_minor / 100)}
      ${choice.conditional ? " en moyenne" : ""}</p>
    ${choice.reason ? `<p class="meta">${h(choice.reason)}</p>` : ""}
    ${permissions.order && choice.available ? `<button class="${i === 0 ? "primary" : ""}" type="button" data-order="${h(choice.test)}">${a.unified_simulation ? "Authorize " : "Request "}${h(testNames[choice.test])}</button>` : ""}
    </div>`).join("");
  const resultHistory = Object.values(a.reported_orders || {}).map(item => `<li>${h(item.label)} ·
    <strong>${h(catalog.results[item.value])}</strong>${item.result_version > 1 ? " · corrected" : ""}
    ${permissions.lab ? `<details class="no-print"><summary>Correct result</summary>
    <form class="lab fields" data-id="${h(item.id)}" data-version="${item.result_version + 1}">
    <label>New result${select("value", catalog.results, item.value)}</label><button>Submit correction</button></form></details>` : ""}</li>`).join("");
  const canAccept = Object.hasOwn(reviewLabels, phase.review_kind);
  const blocked = a.choices.length > 0 && !a.choices.some((option) => option.available);
  const showDecision = a.decision_needs_review || canAccept || blocked || phase.phase === "urgent" || phase.phase === "review";
  const plansPanel = open && candidates ? `<section class="panel"><h3>Possible investigations</h3>${candidates}</section>` : "";
  const taskStatus = a.order?.task_status;
  const currentQuestion = a.unified_simulation && open && !a.order && phase.phase === "collect" && permissions.collect;
  const questionBox = currentQuestion ? `<section class="panel"><div class="actions" aria-label="Answer">
    <button type="button" data-answer="present">Yes</button>
    <button type="button" data-answer="absent">No</button>
    <button type="button" data-answer="unknown">Je ne sais pas</button></div></section>` : "";
  const tracking = a.unified_simulation && taskStatus ? `<p><strong>Simulated Orgo · ${h(taskLabels[taskStatus])}</strong></p>
    ${taskStatus === "queued" ? '<button type="button" id="reload-episode">Refresh status</button>' : ""}
    ${taskStatus === "accepted" && permissions.lab ? '<button type="button" id="complete-task">Mark simulated task complete</button>' : ""}
    ${taskStatus === "completed" ? "<p>The simulated laboratory must still submit the result.</p>" : ""}` : "";
  const reports = Object.values(a.reported_orders || {});
  const corrected = a.reported_orders?.[a.review_result_id]
    ?? reports.sort((left, right) => right.reported_at.localeCompare(left.reported_at))[0];
  const related = [...(a.motifs || []).map(item => item.label),
    ...(a.reported_symptoms || []).map(item => [item.label, item.region_label].filter(Boolean).join(" · ")),
    ...(a.unspecified ? ["Unspecified concern"] : [])];
  screen.innerHTML = `<h2 id="screen-heading">${h(a.title)}</h2>
    ${a.unified_simulation ? `<p><a href="/episodes?recueil=${h(a.id)}&amp;dossier=1">Return to private episode record</a></p>
      ${related.length ? `<p><strong>Reported during intake</strong> · ${h(related.join(" / "))}</p>` : ""}
      ${a.procedure.covered_motifs?.length
        ? `<p class="meta">Fictional scenarios used · ${h(a.procedure.covered_motifs.join(" / "))}</p>` : ""}` : ""}
    <section class="next ${phase.phase === "urgent" ? "urgent" : ""}" aria-live="polite">
      ${phase.topic ? `<p class="meta">${h(phase.topic)}</p>` : ""}
      <h3>${open ? h(phase.phase === "urgent" ? phase.next : a.order ? (taskStatus === "queued" ? "Request awaiting receipt" : "Result pending") : blocked ? "Review options with the team." : phase.next) : "Episode closed"}</h3>
      <p>${h(open && a.order && phase.phase !== "urgent" ? (a.unified_simulation ? a.order.label : a.order.label + " · request accepted by simulated laboratory.") : phase.reason)}</p>
      ${phase.hypothesis ? `<p><strong>${h(phase.hypothesis)}</strong></p>` : ""}
      ${phase.estimate ? `<p class="meta">Scenario estimate · ${phase.estimate.value_percent} %</p>` : ""}
      ${open && phase.review_kind === "confirmed" ? "<p>Scenario proposal: fictional follow-up A.</p>" : ""}
      ${a.decision_needs_review ? `<div class="review-notice">
        <p><strong>The result has changed since the decision was signed.</strong></p>
        ${corrected ? `<p>${h(corrected.label)} · <strong>${h(catalog.results[corrected.value])}</strong>
        ${corrected.previous_value ? ` (avant : ${h(catalog.results[corrected.previous_value])})` : ""}</p>` : ""}
        <p>Previous decision · ${h(a.decision?.summary)}</p>
        ${open && !a.order && permissions.sign ? '<button type="button" id="review-decision">Review decision</button>' : ""}
        </div>` : ""}
    </section>
    ${renderConstellation(a)}
    <div class="grid"><div>
      ${questionBox}
      ${plansPanel}
      ${a.unified_simulation ? "" : `<section class="panel"><h3>Observations</h3>
      ${open && permissions.collect ? `<form id="observations" class="fields">
        ${Object.entries(catalog.observations).map(([code, name]) =>
          `<label>${h(name)}${select(code, labels, a.observations[code] || "not_assessed")}</label>`).join("")}
        <button class="primary">Save observations</button></form>`
        : `<ul class="rows">${Object.entries(a.observations).map(([code, value]) =>
          `<li>${h(catalog.observations[code])} · ${h(labels[value])}</li>`).join("")}</ul>`}
      </section>`}
      ${resultHistory || a.order ? `<section class="panel"><h3>Results</h3><ul class="rows">${resultHistory}</ul>
        ${tracking}
        ${a.order && permissions.order ? `<details class="no-print"><summary>Cancel request</summary>
        <form class="cancel fields" data-id="${h(a.order.id)}"><label>Motif<input name="reason" maxlength="300" required></label>
        <button>Cancel investigation</button></form></details>` : ""}
        ${a.order && permissions.lab && (!a.unified_simulation || taskStatus === "completed") ? `<details class="no-print"><summary>Simulated laboratory</summary>
        <form class="lab fields" data-id="${h(a.order.id)}" data-version="1">
          <label>Result ${h(resultNames[a.order.test])}${select("value", catalog.results, "positive")}</label>
          <button class="primary">Submit result</button>
        </form></details>` : ""}</section>` : ""}
      ${open && permissions.sign && !a.order ? `<section class="panel">${showDecision ? "<h3>Decision</h3>" : ""}
      ${showDecision ? "" : "<details><summary>Refer for review</summary>"}
      <form id="decision" class="fields">
        <label>Decision${select("disposition", {...(canAccept ? {accept: "Accept proposal"} : {}), escalate: "Refer for review"}, canAccept ? "accept" : "escalate")}</label>
        <label>Reason or note<input name="note" maxlength="500"></label><button>Sign and close</button>
      </form>${showDecision ? "" : "</details>"}</section>` : ""}
      ${a.decision ? `<section class="panel"><h3>${a.decision_needs_review ? "Previous decision" : "Signed decision"}</h3>
        <p>${h(a.decision.summary)} · ${h(a.decision.principal)}</p>
        <p>${h(a.decision.reason)} ${h(a.decision.note)}</p>
        ${open ? "" : '<button type="button" id="print">Print report</button>'}</section>` : ""}
      ${!open && permissions.verify && !a.outcome_verified ? `<details class="panel"><summary>Verify outcome independently</summary>
        <form id="outcome" class="fields"><label>Outcome${select("value", {confirmed: "Confirmed", excluded: "Excluded", unverified: "Unverified"})}</label>
        <label>Evidence reference<input name="evidence" maxlength="300" required></label><button>Save outcome</button></form>
      </details>` : ""}
      </div>
      <aside class="panel no-print"><h3>Episode follow-up</h3>
        ${permissions.share ? `<details><summary>Share with a professional</summary>
        <form id="share"><label>Professional identifier<input name="principal" required maxlength="128"></label><button>Grant access</button></form></details>` : ""}
        ${permissions.collect ? `<details><summary>Statistical contribution</summary>
        <form id="consent" class="fields"><label>Include in simulation statistics${select("include", {no: "No", yes: "Yes"}, a.sharing ? "yes" : "no")}</label><button>Save choice</button></form></details>` : ""}
        <details><summary>Procedure and sources</summary><p>${h(a.procedure.source)} · v${h(a.procedure.version)}</p><p>${h(a.model.source)}</p></details>
      </aside></div>`;
}

// Read-only preview: a branch never writes an observation or creates an order.
screen.addEventListener("toggle", event => {
  const detail = event.target;
  if (!detail.matches?.("details.orbit-branch") || !screen.contains(detail)) return;
  const section = detail.closest(".constellation");
  if (detail.open) for (const other of section.querySelectorAll("details.orbit-branch[open]")) {
    if (other !== detail) other.open = false;
  }
  const selected = section.querySelector("details.orbit-branch[open]");
  const branch = active?.constellation?.branches.find(b => b.id === selected?.dataset.preview);
  for (const node of section.querySelectorAll("[data-orbit-id]")) {
    node.classList.toggle("orbit-preview-pruned", !!branch && !branch.outcomes.includes(node.dataset.orbitId));
  }
  const status = section.querySelector(".orbit-preview");
  status.hidden = !branch;
  status.textContent = branch ? `Preview · ${branch.label} : ${branch.outcomes.length} reachable outcome(s). No answer saved.` : "";
}, true);

async function openEpisode(id) {
  const next = await api(`/episodes/${id}`);
  view = "episode";
  active = next;
  history.replaceState(null, "", `/episodes?atelier=1#${id}`);
  renderEpisode();
}

async function references() {
  view = "references";
  screen.innerHTML = `<div class="panel"><h2 id="screen-heading">Public references</h2>
    <form id="search" class="fields"><label>Name or code<input name="q" required maxlength="120"></label>
    <button class="primary">Search</button></form><ul class="rows" id="lookup"></ul></div>`;
}

async function operations() {
  view = "operations";
  const resources = await api("/resources");
  if (view !== "operations") return;
  screen.innerHTML = `<h2 id="screen-heading">Simulation resources</h2>${Object.entries(resources).map(([test, row]) => `
    <section class="panel"><h3>${h(row.label)} · ${row.available} available</h3>
    <form class="capacity fields" data-test="${h(test)}" data-revision="${row.revision}">
    <label>Time to result (min)<input type="number" name="minutes" min="1" max="1440" value="${row.minutes ?? ""}"></label>
    <label>Cost in dollars<input type="number" name="cost" min="0" max="1000000" step=".01" value="${row.cost_minor === null ? "" : row.cost_minor / 100}"></label>
    <label>Capacity<input type="number" name="capacity" min="0" max="100" required value="${row.capacity}"></label>
    <button>Update</button></form></section>`).join("")}`;
}

async function statistics() {
  view = "statistics";
  const data = await api("/statistics");
  if (view !== "statistics") return;
  screen.innerHTML = `<section class="panel"><h2 id="screen-heading">Simulation statistics</h2>
  <p>Closed episodes whose creator opted to contribute.</p>
  <ul class="rows">${Object.entries(data.scenario_counts).map(([code, count]) =>
    `<li>${h(reviewLabels[code] || "Other outcome")} · ${count}</li>`).join("") || "<li>No contributions.</li>"}
  </ul><p>Independently verified outcomes · ${data.verified_evaluation.count}
    ${data.verified_evaluation.brier === null ? "" : ` · Brier score ${data.verified_evaluation.brier.toLocaleString("en-CA")}`}</p>
  <p class="meta">${h(data.model.source)} · ${h(data.model.population)}</p></section>`;
}

async function init() {
  catalog = await api("/catalog");
  document.querySelector("#operations").hidden = !catalog.permissions.resources;
  document.querySelector("#statistics").hidden = !catalog.permissions.statistics;
  const id = location.hash.slice(1);
  if (/^[0-9a-f-]{36}$/i.test(id)) {
    await openEpisode(id);
  } else {
    await home();
  }
}

document.addEventListener("click", async (event) => {
  const target = event.target.closest("button");
  if (!target || writing) return;
  try {
    if (target.id === "home") {
      history.replaceState(null, "", "/episodes?atelier=1");
      await home();
    } else if (target.id === "references") {
      notify();
      await references();
    } else if (target.id === "statistics") {
      notify();
      await statistics();
    } else if (target.id === "operations") {
      notify();
      await operations();
    } else if (target.id === "reload-episode") {
      await openEpisode(active.id);
    } else if (target.id === "complete-task") {
      writing = true;
      active = await api(`/episodes/${active.id}/orders/${active.order.id}/task-completed`, "POST", undefined, active.revision);
      renderEpisode();
      notify("Simulated task complete. Result still pending.");
    } else if (target.dataset.answer) {
      writing = true;
      const values = {[active.assessment.observation]: target.dataset.answer};
      active = await api(`/episodes/${active.id}/observations`, "POST", {values}, active.revision);
      renderEpisode();
      notify("Answer saved.");
    } else if (target.id === "review-decision") {
      screen.querySelector("#decision select")?.focus();
    } else if (target.id === "print") {
      window.print();
    } else if (target.dataset.open) {
      notify();
      await openEpisode(target.dataset.open);
    } else if (target.dataset.order) {
      writing = true;
      target.disabled = true;
      active = await api(`/episodes/${active.id}/orders`, "POST", {test: target.dataset.order}, active.revision);
      renderEpisode();
      notify(active.unified_simulation ? "Request queued." : "Request sent to simulated laboratory.");
    }
  } catch (error) {
    errorHandler(error);
    if (active && view === "episode" && [409, 412].includes(error.status)) {
      active = await api(`/episodes/${active.id}`).catch(() => active);
      renderEpisode();
    }
  } finally {
    writing = false;
    target.disabled = false;
  }
});

document.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (writing) return;
  const form = event.target;
  const fields = Object.fromEntries(new FormData(form));
  const button = form.querySelector("button");
  writing = true;
  button.disabled = true;
  try {
    if (form.id === "sign-in") {
      sessionStorage.setItem("medikristalEpisodeToken", fields.token);
      await init();
      return;
    }
    if (form.id === "start") {
      const created = await api("/episodes", "POST", fields);
      await openEpisode(created.id);
      return;
    }
    if (form.id === "search") {
      const results = await api(`/references?q=${encodeURIComponent(fields.q)}`);
      const lookup = document.querySelector("#lookup");
      if (lookup) lookup.innerHTML = results.items.map(item =>
        `<li><strong>${h(item.label || item.code)}</strong> · ${h(item.code)}<br>
        <span class="meta">${h(item.source)} · ${h(item.filename)}</span></li>`).join("") || "<li>No results.</li>";
      return;
    }
    if (form.classList.contains("capacity")) {
      await api(`/resources/${form.dataset.test}`, "PUT", {
        minutes: fields.minutes ? Number(fields.minutes) : null,
        cost_minor: fields.cost ? Math.round(Number(fields.cost) * 100) : null,
        capacity: Number(fields.capacity)
      }, Number(form.dataset.revision));
      await operations();
      notify("Availability updated.");
      return;
    }
    let path;
    let payload = fields;
    if (form.classList.contains("lab")) {
      path = `orders/${form.dataset.id}/result`;
      payload = {...fields, version: Number(form.dataset.version)};
    } else if (form.classList.contains("cancel")) {
      path = `orders/${form.dataset.id}/cancel`;
    } else if (form.id === "outcome") {
      path = "verified-outcome";
    } else if (form.id === "observations") {
      path = "observations";
      payload = {values: fields};
    } else if (form.id === "decision") {
      path = "decision";
    } else if (form.id === "share") {
      path = "grants";
    } else if (form.id === "consent") {
      path = "statistics-consent";
      payload = {include: fields.include === "yes"};
    } else {
      return;
    }
    active = await api(`/episodes/${active.id}/${path}`, "POST", payload, active.revision);
    renderEpisode();
    notify("Update saved.");
  } catch (error) {
    errorHandler(error);
    if (active && view === "episode" && [409, 412].includes(error.status)) {
      active = await api(`/episodes/${active.id}`).catch(() => active);
      renderEpisode();
    }
  } finally {
    writing = false;
    button.disabled = false;
  }
});

setInterval(async () => {
  if (view !== "episode" || !active || writing || polling || screen.contains(document.activeElement)) return;
  const {id, revision, choices} = active;
  polling = true;
  try {
    const next = await api(`/episodes/${id}`);
    if (active?.id !== id || active.revision !== revision || view !== "episode" || writing ||
        screen.contains(document.activeElement)) return;
    if (next.revision !== revision || JSON.stringify(next.choices) !== JSON.stringify(choices)) {
      active = next;
      renderEpisode();
      notify("The record has been refreshed.");
    }
  } catch (error) {
    errorHandler(error);
  } finally {
    polling = false;
  }
}, 2500);

init().catch(errorHandler);
