const { test } = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const { readFileSync } = require("node:fs");
const source = readFileSync("static/js/calendar.js", "utf8");

function page(storage = new Map(), view) {
  const nodes = new Map();
  const frames = [];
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
  if (view) {
    node("calendar").dataset = { agendaView: view, eventsUrl: "/agenda/eventos/" };
    node("calendar").getBoundingClientRect = () => ({ top: 100 });
    node("calendar").querySelectorAll = () => [];
  }
  vm.runInNewContext(source, {
    document: { addEventListener: (type, callback) => callback(), getElementById: node, createElement: () => ({}) },
    innerHeight: 800,
    requestAnimationFrame: callback => frames.push(callback),
    window: { FullCalendar: { Calendar } }, FullCalendar: { Calendar },
    localStorage: { getItem: key => storage.get(key), setItem: (key, value) => storage.set(key, value) },
    crypto: { randomUUID: () => "temporary-local-id" }, confirm: () => true,
    fetch: () => { throw Error("A guest calendar must never upload data"); },
  });
  return { node, calendar, storage, frames, submit: () => node("guest-event-form").handlers.submit({ preventDefault() {} }) };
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

test("weekly blocks use real times without overlapping minimum heights", () => {
  const { options } = page(new Map(), "week").calendar;
  assert.equal(options.slotEventOverlap, false);
  assert.equal(options.eventMinHeight, 0);
  assert.equal(options.slotDuration.minutes, 15);

  const start = new Date("2026-11-30T13:00:00");
  const pause = options.eventContent({
    event: { start, end: new Date("2026-11-30T13:05:00"), title: "Pausa entre blocos", classNames: ["event-break"] },
    timeText: "13:00 - 13:05",
  });
  assert.equal(pause.domNodes.length, 1);
  assert.equal(pause.domNodes[0].textContent, "Pausa");

  const study = options.eventContent({
    event: { start, end: new Date("2026-11-30T13:30:00"), title: "Árvore de decisão", classNames: ["event-study"] },
    timeText: "13:00 - 13:30",
  });
  assert.equal(study.domNodes[0].textContent, "13:00 - 13:30");
  assert.equal(study.domNodes[1].textContent, "Árvore de decisão");
});

test("weekly gaps shrink within an occupied hour without shrinking its appointments", () => {
  const { calendar, frames } = page(new Map(), "week");
  const at = time => new Date(`2026-11-30T${time}:00`);
  calendar.view = { activeStart: at("00:00"), activeEnd: new Date("2026-12-07T00:00:00") };
  const activity = { start: at("16:40"), end: at("17:00") };
  const availability = { start: at("16:00"), end: at("18:00"), display: "background" };
  const pause = { start: at("16:55"), end: at("17:00"), classNames: ["event-break"] };
  let events = [activity, availability, pause];
  calendar.getEvents = () => events;
  calendar.setOption = (name, value) => { calendar.options[name] = value; };
  calendar.updateSize = () => {};
  calendar.options.eventsSet();
  frames.shift()();
  const classes = name => [975, 990, 1005, 1020].map(minute =>
    calendar.options.slotLaneClassNames({ time: { milliseconds: minute * 60_000 } }).includes(name)
  );
  assert.deepEqual(classes("weekly-empty-slot"), [true, false, false, true]);
  assert.deepEqual(classes("weekly-pause-slot"), [false, false, true, false]);
  activity.start = at("16:15");
  activity.end = at("16:30");
  events = [activity, availability];
  calendar.options.eventChange();
  frames.shift()();
  assert.deepEqual(classes("weekly-empty-slot"), [false, true, true, true]);
  assert.deepEqual(classes("weekly-pause-slot"), [false, false, false, false]);
});
