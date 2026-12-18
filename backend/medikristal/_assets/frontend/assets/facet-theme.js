/* Visual preference only; never reads clinical/application state. */
"use strict";
(() => {
  const key = "medikristalFacetTheme";
  const media = matchMedia("(prefers-color-scheme: dark)");
  let choice = null;
  try { choice = localStorage.getItem(key); } catch {}
  if (choice !== "light" && choice !== "dark") choice = null;
  const effective = () => choice || (media.matches ? "dark" : "light");
  const apply = () => {
    const dark = effective() === "dark";
    document.documentElement.dataset.koaTheme = dark ? "dark" : "light";
    document.querySelectorAll("[data-mk-theme-toggle]").forEach(button => {
      button.setAttribute("aria-pressed", String(dark));
    });
  };
  apply();
  document.addEventListener("DOMContentLoaded", () => {
    apply();
    document.querySelectorAll("[data-mk-theme-toggle]").forEach(button => {
      button.disabled = false;
      button.addEventListener("click", () => {
        choice = effective() === "dark" ? "light" : "dark";
        try { localStorage.setItem(key, choice); } catch {}
        apply();
      });
    });
  });
  media.addEventListener("change", () => { if (!choice) apply(); });
})();
