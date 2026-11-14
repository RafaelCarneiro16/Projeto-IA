const { test } = require("node:test");
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const vm = require("node:vm");
const script = readFileSync("static/js/guest-drafts.js", "utf8");

function openDraft(module, storage = new Map(), options = {}) {
  const element = () => ({ disabled: true, value: "", textContent: "", handlers: {},
    addEventListener(event, handler) { this.handlers[event] = handler; } });
  const nodes = Object.fromEntries(["form", "notes", "status", "save", "clear"].map(key => [key, element()]));
  const section = { dataset: { localDraft: module }, querySelector(selector) {
    return nodes[selector.match(/data-draft-(\w+)/)[1]];
  } };
  const localStorage = {
    getItem(key) { if (options.blocked) throw Error("blocked"); return storage.get(key) ?? null; },
    setItem(key, value) { if (options.blocked) throw Error("blocked"); storage.set(key, value); },
    removeItem(key) { if (options.blocked) throw Error("blocked"); storage.delete(key); },
  };
  vm.runInNewContext(script, {
    document: { querySelectorAll: () => [section] }, localStorage,
    window: { confirm: () => options.confirm !== false },
    fetch() { throw Error("Drafts must never be uploaded"); },
  });
  nodes.submit = () => {
    let prevented = false;
    nodes.form.handlers.submit({ preventDefault() { prevented = true; } });
    assert.equal(prevented, true);
  };
  return nodes;
}

test("draft survives a page reload and retains versioned, module-scoped data", () => {
  const storage = new Map();
  const first = openDraft("calendar", storage);
  first.notes.value = "Estudar na terça-feira";
  first.submit();
  const saved = JSON.parse(storage.get("studyagent:guest:v1:calendar"));
  assert.equal(saved.version, 1);
  assert.equal(saved.module, "calendar");
  assert.ok(saved.updated_at);
  assert.equal(openDraft("calendar", storage).notes.value, first.notes.value);
  assert.equal(openDraft("academics", storage).notes.value, "");
});

test("stored markup is treated as text", () => {
  const storage = new Map();
  const page = openDraft("academics", storage);
  page.notes.value = '<script>alert("x")</script>';
  page.submit();
  assert.equal(openDraft("academics", storage).notes.value, page.notes.value);
});

test("corrupt or incompatible data does not crash or silently overwrite storage", () => {
  for (const raw of ["{", "null", '{"version":99}', '{"version":1,"module":"other","notes":"secret"}']) {
    const storage = new Map([["studyagent:guest:v1:calendar", raw]]);
    const page = openDraft("calendar", storage);
    assert.equal(page.notes.value, "");
    assert.equal(page.notes.disabled, false);
    assert.equal(storage.get("studyagent:guest:v1:calendar"), raw);
  }
});

test("blocked storage reports failure and preserves notes in the form", () => {
  const page = openDraft("study_plans", new Map(), { blocked: true });
  page.notes.value = "Keep these notes";
  page.submit();
  assert.match(page.status.textContent, /Não foi possível salvar/);
  assert.equal(page.notes.value, "Keep these notes");
});

test("deletion requires confirmation and only removes this module", () => {
  const storage = new Map();
  for (const module of ["calendar", "academics"]) {
    const page = openDraft(module, storage);
    page.notes.value = module;
    page.submit();
  }
  openDraft("calendar", storage, { confirm: false }).clear.handlers.click();
  assert.equal(storage.size, 2);
  openDraft("calendar", storage).clear.handlers.click();
  assert.equal(storage.size, 1);
  assert.ok(storage.has("studyagent:guest:v1:academics"));
});
