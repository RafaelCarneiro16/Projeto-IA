const { test } = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const { readFileSync } = require("node:fs");
const source = readFileSync("static/js/calendar.js", "utf8");

function page(storage = new Map()) {
  const nodes = new Map();
  function node(id) {
    if (!nodes.has(id)) nodes.set(id, { dataset: {}, value: "", textContent: "", handlers: {}, hidden: false, open: false,
      addEventListener(type, action) { this.handlers[type] = action; }, setAttribute() {},
      reset() { for (const [key, item] of nodes) if (key.startsWith("event-")) item.value = ""; },
      reportValidity() { return true; }, showModal() { this.open = true; }, close() { this.open = false; },
    });
    return nodes.get(id);
  }
  let calendar;
  class Calendar {
    constructor(element, options) { this.options = options; this.events = options.events; calendar = this; }
    render() {}
    getEventSources() { return [{ remove: () => { this.events = []; } }]; }
    addEventSource(items) { this.events = items; }
  }
  vm.runInNewContext(source, {
    document: { addEventListener: (type, callback) => callback(), getElementById: node },
    window: { FullCalendar: { Calendar } }, FullCalendar: { Calendar },
    localStorage: { getItem: key => storage.get(key), setItem: (key, value) => storage.set(key, value) },
    crypto: { randomUUID: () => "temporary-local-id" }, confirm: () => true,
    fetch: () => { throw Error("A guest calendar must never upload data"); },
  });
  return { node, calendar, storage, submit: () => node("guest-event-form").handlers.submit({ preventDefault() {} }) };
}

test("visitor creates, reloads, edits and removes only local events", () => {
  const env = page(); env.node("guest-event-new").handlers.click();
  env.node("event-title").value = "Revisar matemática";
  env.node("event-start").value = "2026-11-20T09:00";
  env.node("event-end").value = "2026-11-20T10:00";
  env.submit();
  assert.equal(env.calendar.events.length, 1);
  const reload = page(env.storage);
  assert.equal(reload.calendar.events[0].title, "Revisar matemática");
  reload.calendar.options.eventClick({ event: { id: "temporary-local-id" }, jsEvent: { preventDefault() {} } });
  reload.node("event-title").value = "Revisão editada"; reload.submit();
  assert.equal(reload.calendar.events.length, 1);
  assert.equal(reload.calendar.events[0].title, "Revisão editada");
  reload.node("guest-event-delete").handlers.click();
  assert.equal(reload.calendar.events.length, 0);
});

test("invalid event time is rejected without changing storage", () => {
  const env = page(); env.node("guest-event-new").handlers.click();
  env.node("event-title").value = "Inválido";
  env.node("event-start").value = "2026-11-20T10:00";
  env.node("event-end").value = "2026-11-20T09:00";
  env.submit(); assert.equal(env.storage.size, 0);
  assert.match(env.node("event-form-status").textContent, /posterior/);
});

test("calendar exposes month, week and day navigation", () => {
  const env = page();
  assert.match(env.calendar.options.headerToolbar.right, /dayGridMonth,timeGridWeek,timeGridDay/);
  assert.equal(env.calendar.options.locale, "pt-br");
});
