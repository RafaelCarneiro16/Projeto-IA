/* Runs synchronously in <head>, before CSS, to avoid an incorrect-theme flash. */
(() => {
  const key = "studyagent:theme:v1";
  const valid = value => ["light", "dark", "system"].includes(value);
  let preference = valid(document.documentElement.dataset.accountTheme) ? document.documentElement.dataset.accountTheme : "system";
  try { const saved = localStorage.getItem(key); if (valid(saved)) preference = saved; } catch {}
  const media = window.matchMedia("(prefers-color-scheme: dark)");
  function apply(value, persist) {
    preference = valid(value) ? value : "system";
    document.documentElement.dataset.theme = preference === "system" ? (media.matches ? "dark" : "light") : preference;
    document.documentElement.dataset.themePreference = preference;
    const browserColor = document.querySelector?.('meta[name="theme-color"]');
    if (browserColor) browserColor.setAttribute("content", browserColor.dataset[document.documentElement.dataset.theme]);
    if (persist) { try { localStorage.setItem(key, preference); } catch {} }
    window.dispatchEvent(new CustomEvent("studyagent:theme", { detail: preference }));
  }
  window.StudyAgentTheme = { set: value => apply(value, true), get: () => preference };
  media.addEventListener("change", () => { if (preference === "system") apply("system", false); });
  window.addEventListener("storage", event => { if (event.key === key) apply(event.newValue, false); });
  apply(preference, false);
})();
