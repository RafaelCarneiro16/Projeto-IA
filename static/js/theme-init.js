/* Runs synchronously in <head>, before CSS, to avoid an incorrect-theme flash. */
(() => {
  const key = "studyagent:theme:v1";
  const themes = JSON.parse(document.getElementById("appearance-registry").textContent);
  const valid = value => themes.some(theme => theme.id === value);
  let preference = valid(document.documentElement.dataset.accountTheme) ? document.documentElement.dataset.accountTheme : "system";
  try { const saved = localStorage.getItem(key); if (valid(saved)) preference = saved; } catch {}
  const media = window.matchMedia("(prefers-color-scheme: dark)");
  function apply(value, persist) {
    preference = valid(value) ? value : "system";
    document.documentElement.dataset.theme = preference === "system" ? (media.matches ? "dark" : "light") : preference;
    document.documentElement.dataset.themePreference = preference;
    const browserColor = document.querySelector?.('meta[name="theme-color"]');
    const active = themes.find(theme => theme.id === document.documentElement.dataset.theme);
    if (browserColor) browserColor.setAttribute("content", active.browserColor);
    const favicon = document.querySelector?.('link[rel="icon"]');
    if (favicon) {
      const staticRoot = new URL(favicon.dataset.staticRoot, document.baseURI);
      for (const [selector, asset] of [['link[rel="icon"]', active.favicon], ['link[rel="alternate icon"]', active.faviconPng], ['link[rel="apple-touch-icon"]', active.appIcon], ['link[rel="manifest"]', active.manifest]]) {
        if (asset) document.querySelector(selector)?.setAttribute("href", new URL(asset, staticRoot).href);
      }
    }
    if (persist) { try { localStorage.setItem(key, preference); } catch {} }
    window.dispatchEvent(new CustomEvent("studyagent:theme", { detail: preference }));
  }
  window.StudyAgentTheme = { set: value => apply(value, true), get: () => preference };
  media.addEventListener("change", () => { if (preference === "system") apply("system", false); });
  window.addEventListener("storage", event => { if (event.key === key) apply(event.newValue, false); });
  apply(preference, false);
})();
