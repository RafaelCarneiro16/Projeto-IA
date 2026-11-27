const { test } = require("node:test");
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const vm = require("node:vm");
const source = readFileSync("static/js/theme-init.js", "utf8");
const registry = readFileSync("static/themes/registry.json", "utf8");

function setup({ saved = null, dark = false, blocked = false, account = "" } = {}) {
  const dataset = { accountTheme: account };
  const storage = new Map(saved === null ? [] : [["studyagent:theme:v1", saved]]);
  const handlers = {};
  const media = { matches: dark, addEventListener: (name, callback) => { handlers.media = callback; } };
  const window = { matchMedia: () => media, dispatchEvent() {}, addEventListener: (name, callback) => { handlers[name] = callback; } };
  vm.runInNewContext(source, {
    window, document: { documentElement: { dataset }, getElementById: () => ({ textContent: registry }) },
    localStorage: { getItem: key => { if (blocked) throw Error(); return storage.get(key); }, setItem: (key, value) => { if (blocked) throw Error(); storage.set(key, value); } },
    CustomEvent: class { constructor(type, options) { this.type = type; this.detail = options.detail; } },
  });
  return { dataset, storage, media, handlers, theme: window.StudyAgentTheme };
}

test("automatic mode follows OS and reacts to changes", () => {
  const env = setup({ dark: true });
  assert.equal(env.dataset.theme, "dark");
  assert.equal(env.theme.get(), "system");
  env.media.matches = false; env.handlers.media();
  assert.equal(env.dataset.theme, "light");
});

test("explicit theme is applied before rendering, persisted and survives reload", () => {
  const env = setup(); env.theme.set("dark");
  assert.equal(env.storage.get("studyagent:theme:v1"), "dark");
  const reload = setup({ saved: "dark", dark: false });
  assert.equal(reload.dataset.theme, "dark");
  reload.handlers.media(); assert.equal(reload.dataset.theme, "dark");
});

test("account preference is used on a new browser; explicit local choice has priority", () => {
  assert.equal(setup({ account: "dark" }).dataset.theme, "dark");
  assert.equal(setup({ account: "dark", saved: "light" }).dataset.theme, "light");
});

test("invalid or unavailable storage does not break the theme", () => {
  const env = setup({ blocked: true, dark: true });
  assert.equal(env.dataset.theme, "dark");
  env.theme.set("light"); assert.equal(env.dataset.theme, "light");
  assert.equal(setup({ saved: "injected" }).theme.get(), "system");
});

test("appearance changes synchronize across tabs", () => {
  const env = setup(); env.handlers.storage({ key: "studyagent:theme:v1", newValue: "dark" });
  assert.equal(env.dataset.theme, "dark");
});

test("registered themes meet WCAG AA text and control contrast", () => {
  const sections = JSON.parse(registry).filter(theme => theme.css).map(theme => readFileSync(`static/${theme.css}`, "utf8"));
  function luminance(hex) {
    const channels = hex.match(/[0-9a-f]{2}/gi).map(value => parseInt(value, 16) / 255).map(value => value <= .04045 ? value / 12.92 : ((value + .055) / 1.055) ** 2.4);
    return channels[0] * .2126 + channels[1] * .7152 + channels[2] * .0722;
  }
  for (const section of sections) {
    const tokens = Object.fromEntries([...section.matchAll(/--([\w-]+):\s*(#[0-9a-f]{6});/gi)].map(match => [match[1], match[2]]));
    for (const [front, back] of [["text", "canvas"], ["muted", "surface"], ["on-primary", "primary"], ["primary-text", "primary-soft"], ["danger", "danger-soft"], ["success", "success-soft"], ["warning", "warning-soft"], ["info", "info-soft"]]) {
      const a = luminance(tokens[front]), b = luminance(tokens[back]);
      assert.ok((Math.max(a, b) + .05) / (Math.min(a, b) + .05) >= 4.5, `${front}/${back} contrast below AA`);
    }
    for (const front of ["input-border", "focus"]) {
      const a = luminance(tokens[front]), b = luminance(tokens.surface);
      assert.ok((Math.max(a,b) + .05) / (Math.min(a,b) + .05) >= 3, `${front} non-text contrast below AA`);
    }
    if (tokens["sidebar-text"]) {
      for (const [front, back] of [["sidebar-text", "sidebar"], ["sidebar-muted", "sidebar"], ["sidebar-active-text", "sidebar-active"]]) {
        const a = luminance(tokens[front]), b = luminance(tokens[back]);
        assert.ok((Math.max(a,b) + .05) / (Math.min(a,b) + .05) >= 4.5, `${front}/${back} sidebar contrast below AA`);
      }
    }
  }
});

test("New Horizon persists, synchronizes tabs and ignores OS changes", () => {
  const env = setup(); env.theme.set("new-horizon");
  assert.equal(setup({ saved: env.storage.get("studyagent:theme:v1"), dark: true }).dataset.theme, "new-horizon");
  assert.equal(setup({ account: "new-horizon" }).dataset.theme, "new-horizon");
  env.media.matches = true; env.handlers.media();
  assert.equal(env.dataset.theme, "new-horizon");
  env.handlers.storage({key: "studyagent:theme:v1", newValue: "new-horizon"});
  assert.equal(env.theme.get(), "new-horizon");
});
