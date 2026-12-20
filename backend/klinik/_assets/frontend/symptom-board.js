"use strict";

const symptomBoard = (() => {
  const shared = ["tete", "cou", "bassin", "bras-gauche", "bras-droit", "main-gauche", "main-droite",
    "jambe-gauche", "jambe-droite", "pied-gauche", "pied-droit"];
  const zones = {face: [...shared, "thorax", "ventre"], dos: [...shared, "dos"]};
  const key = (region, code) => (region || "_") + ":" + code;
  let data;
  let view = "face";
  let region;
  let selected = new Map();
  let active;

  const term = item => data[item.region ? "localized" : "general"][item.symptom];
  const name = item => [item.label ?? term(item)?.label, item.region_label ?? data.regions[item.region]]
    .filter(Boolean).join(" · ");
  const description = item => [
    item.qualifier_label ?? term(item)?.qualifiers?.[item.qualifier],
    item.intensity == null ? "Intensity not specified" :
      `${item.intensity}/4 · ${item.intensity_label ?? data.scale.labels[item.intensity]}`,
  ].filter(Boolean).join(" · ");

  function load(items = []) {
    selected = new Map(items.map(item => [key(item.region, item.symptom), {...item}]));
    view = "face";
    region = active = null;
  }

  function zone(value) {
    region = value || null;
    if (region && !zones[view].includes(region)) view = view === "face" ? "dos" : "face";
    active = null;
  }

  function jumpToFinding(value) {
    const item = selected.get(value);
    if (!item) return;
    if (item.region) zone(item.region);
    active = value;
  }

  function action(code, value) {
    switch (code) {
      case "finding-zone": zone(value); break;
      case "finding-view":
        view = value;
        if (region && !zones[view].includes(region)) zone("");
        break;
      case "finding-open": {
        if (!selected.has(value)) {
          const [regionCode, symptom] = value.split(":");
          selected.set(value, {region: regionCode === "_" ? null : regionCode, symptom, qualifier: null, intensity: null});
        }
        jumpToFinding(value);
        break;
      }
      case "finding-edit": jumpToFinding(value); break;
      case "finding-remove":
        selected.delete(value);
        if (active === value) active = null;
        break;
      case "finding-qualifier":
        if (selected.has(active)) {
          selected.get(active).qualifier = value || null;
          delete selected.get(active).qualifier_label;
        }
        break;
      case "finding-intensity":
        if (selected.has(active)) {
          selected.get(active).intensity = value === "" ? null : Number(value);
          delete selected.get(active).intensity_label;
        }
        break;
    }
  }

  function detail(forRegion) {
    const item = selected.get(active);
    if (!item || item.region !== forRegion) return "";
    const qualifiers = term(item).qualifiers;
    return `<section class="finding-detail" aria-labelledby="finding-title">
      <h3 id="finding-title" tabindex="-1">${esc(name(item))}</h3>
      ${qualifiers ? `<div role="group" aria-label="Details"><h4>Specify</h4><div class="finding-actions">
        ${Object.entries(qualifiers).map(([code, label]) => button("finding-qualifier", label, code, item.qualifier === code)).join("")}
        ${button("finding-qualifier", "No details", "", item.qualifier === null)}</div></div>` : ""}
      <div role="group" aria-label="Perceived intensity"><h4>Perceived intensity</h4><div class="finding-actions">
        ${Object.entries(data.scale.labels).map(([code, label]) =>
          button("finding-intensity", code + " · " + label, code, item.intensity === Number(code))).join("")}
        ${button("finding-intensity", "Not specified", "", item.intensity === null)}</div></div>
    </section>`;
  }

  function buttons(terms, forRegion) {
    return `<div class="finding-actions">${Object.entries(terms).map(([code, {label}]) => {
      const id = key(forRegion, code);
      return button("finding-open", label, id, selected.has(id));
    }).join("")}</div>`;
  }

  function render() {
    const involved = new Set([...selected.values()].map(item => item.region));
    return `<section class="finding-section" aria-labelledby="where">
      <h2 id="where">On the body</h2>
      <div class="finding-layout">
        <div class="body-panel">
          <div class="finding-actions">${button("finding-view", "Front", "face", view === "face")}
          ${button("finding-view", "Back", "dos", view === "dos")}</div>
          <div class="body-map" data-view="${view}">
            <div aria-hidden="true" class="body-figure">${"<i></i>".repeat(8)}</div>
            ${zones[view].map(code => `<button type="button" class="body-spot${involved.has(code) ? " marked" : ""}"
              data-action="finding-zone" data-value="${code}" aria-pressed="${region === code}"
              aria-label="${esc(data.regions[code])}" title="${esc(data.regions[code])}"><i></i></button>`).join("")}
          </div>
        </div>
        <div>
          <label for="body-zone">Body area</label>
          <select id="body-zone"><option value="">Choose an area</option>
            ${Object.entries(data.regions).map(([code, label]) =>
              `<option value="${code}"${region === code ? " selected" : ""}>${esc(label)}</option>`).join("")}</select>
          ${region ? `<h3>${esc(data.regions[region])}</h3>${buttons(data.localized, region)}${detail(region)}` :
            "<p>Click the body or select an area from the list.</p>"}
        </div>
      </div>
    </section>
    <section class="finding-section" aria-labelledby="whole">
      <h2 id="whole">General symptoms</h2>${buttons(data.general, null)}${detail(null)}
    </section>
    <div class="actions">${button("legacy", "Browse other concerns")}</div>`;
  }

  const rows = (items, editable) => items.map(item => {
    const id = key(item.region, item.symptom);
    const control = (action, text) => `<button type="button" data-action="finding-${action}"
      data-value="${esc(id)}" aria-label="${esc(text + " · " + name(item))}">${text}</button>`;
    return `<li class="finding-row"><div><strong>${esc(name(item))}</strong><span>${esc(description(item))}</span></div>
      ${editable ? `<div class="finding-actions">${control("edit", "Specify")}
       ${control("remove", "Remove")}</div>` : ""}</li>`;
  }).join("");

  return {
    configure: value => { data = value; }, load, action, render,
    size: () => selected.size,
    rows: () => rows([...selected.values()], true),
    readout: (items = []) => items.length ? `<ul class="finding-list">${rows(items, false)}</ul>` : "",
    payload: () => [...selected.values()].map(({region, symptom, qualifier, intensity}) => ({region, symptom, qualifier, intensity})),
  };
})();
