document.addEventListener("DOMContentLoaded", () => {
  const element = document.getElementById("calendar");
  if (!element) return;
  const status = document.getElementById("calendar-status");
  if (!window.FullCalendar) { status.textContent = "Não foi possível carregar o calendário. Atualize a página."; return; }
  const authenticated = Boolean(element.dataset.eventsUrl);
  const routine = element.dataset.agendaView === 'routine';
  const weekly = element.dataset.agendaView === 'week';
  const timeGrid = weekly || routine;
  const weeklySlotMinutes = 15;
  const calendarHeight = () => timeGrid ? Math.max(360, Math.floor(innerHeight - element.getBoundingClientRect().top - 52)) : 'auto';
  const key = "studyagent:events:v1";
  const categories = ["study", "break", "exam", "assignment", "class", "personal"];
  let records = [];
  let mutationFeedback = '';
  let slotResizeScheduled = false;
  let weeklySlotLayout = '';

  function resizeEmptyWeeklySlots() {
    if (!weekly || slotResizeScheduled) return;
    slotResizeScheduled = true;
    requestAnimationFrame(() => {
      slotResizeScheduled = false;
      const { activeStart, activeEnd } = calendar.view;
      const occupied = new Set();
      const shortPauses = new Set();
      const minuteOfDay = date => date.getHours() * 60 + date.getMinutes() + date.getSeconds() / 60 + date.getMilliseconds() / 60_000;
      for (const event of calendar.getEvents()) {
        if (event.allDay || !event.start || ['background', 'inverse-background', 'none'].includes(event.display)) continue;
        const shortPause = event.classNames?.includes('event-break') && event.end &&
          event.end - event.start <= 10 * 60_000;
        let start = new Date(Math.max(event.start, activeStart));
        const end = new Date(Math.min(event.end ?? event.start.getTime() + 1, activeEnd));
        while (start < end) {
          const nextDay = new Date(start.getFullYear(), start.getMonth(), start.getDate() + 1);
          const lastMinute = end < nextDay ? minuteOfDay(end) : 24 * 60;
          const firstSlot = Math.floor(minuteOfDay(start) / weeklySlotMinutes) * weeklySlotMinutes;
          for (let minute = firstSlot; minute < lastMinute; minute += weeklySlotMinutes) {
            occupied.add(minute);
            if (shortPause) shortPauses.add(minute);
          }
          start = nextDay;
        }
      }

      const layout = Array.from({ length: 24 * 60 / weeklySlotMinutes }, (_, index) => {
        const minute = index * weeklySlotMinutes;
        return shortPauses.has(minute) ? 'weekly-pause-slot' : occupied.has(minute) ? '' : 'weekly-empty-slot';
      });
      const signature = layout.join('|');
      if (signature === weeklySlotLayout) return;
      weeklySlotLayout = signature;
      const slots = [...element.querySelectorAll('.fc-timegrid-slot-lane[data-time]')];
      const scroller = slots[0]?.closest('.fc-scroller');
      const scrollerTop = scroller?.getBoundingClientRect().top;
      const anchor = scroller && slots.find(slot => slot.getBoundingClientRect().bottom > scrollerTop);
      const anchorOffset = anchor && anchor.getBoundingClientRect().top - scrollerTop;
      calendar.setOption('slotLaneClassNames', ({ time }) => {
        const slotClass = layout[time.milliseconds / (weeklySlotMinutes * 60_000)];
        return slotClass ? [slotClass] : [];
      });
      calendar.updateSize();
      if (anchor) {
        const restored = element.querySelector(`.fc-timegrid-slot-lane[data-time="${anchor.dataset.time}"]`);
        const scrollArea = restored?.closest('.fc-scroller');
        if (scrollArea) scrollArea.scrollTop += restored.getBoundingClientRect().top - scrollArea.getBoundingClientRect().top - anchorOffset;
      }
    });
  }
  if (!authenticated && !routine) {
    try {
      const raw = localStorage.getItem(key);
      if (raw) {
        const data = JSON.parse(raw);
        if (data.version !== 1 || !Array.isArray(data.events) || data.events.length > 1000) throw Error();
        records = data.events.filter(item => typeof item.id === "string" && typeof item.title === "string" && item.title.length <= 180 && categories.includes(item.category) && Number.isFinite(Date.parse(item.start)) && Date.parse(item.end) > Date.parse(item.start));
      }
    } catch { status.textContent = "Não foi possível recuperar os eventos locais. Salvar poderá substituir um arquivo local inválido."; }
  }
  async function persistMove(info) {
    if(!confirm('Confirmar o novo horário desta atividade?')){info.revert();return;}
    const csrf=document.cookie.split('; ').find(x=>x.startsWith('csrftoken='))?.slice(10);
    try{const response=await fetch(info.event.extendedProps.moveUrl,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-CSRFToken':decodeURIComponent(csrf||'')},body:JSON.stringify({start:info.event.start.toISOString(),end:info.event.end?.toISOString(),version:info.event.extendedProps.version,confirmed:true})});const result=await response.json();if(!response.ok)throw Error(result.detail||'Não foi possível reagendar.');info.event.setExtendedProp('version',result.version);mutationFeedback='Atividade reagendada.';status.textContent=mutationFeedback;calendar.refetchEvents();}catch(error){info.revert();status.textContent=error.message;}
  }
  const calendar = new FullCalendar.Calendar(element, {
    locale: "pt-br", initialView: timeGrid?'timeGridWeek':"dayGridMonth", initialDate:element.dataset.date||undefined, height:calendarHeight(), firstDay: 1,scrollTime:'06:00:00',
    slotMinTime:'00:00:00',slotMaxTime:'24:00:00',allDaySlot:!routine,
    dayHeaderFormat:routine?{weekday:'short'}:undefined,
    ...(weekly && {
      slotDuration: { minutes: weeklySlotMinutes },
      slotLabelInterval: '01:00:00',
      eventsSet: resizeEmptyWeeklySlots,
      slotEventOverlap: false,
      eventMinHeight: 0,
      eventTimeFormat: { hour: '2-digit', minute: '2-digit', hour12: false },
      eventContent: ({ event, timeText }) => {
        const short = event.start && event.end && event.end - event.start <= 10 * 60_000;
        const pause = event.classNames.includes('event-break');
        const title = document.createElement('span');
        title.className = 'weekly-event-title';
        title.textContent = short && pause ? 'Pausa' : event.title;
        if (short || !timeText) return { domNodes: [title] };
        const time = document.createElement('span');
        time.className = 'weekly-event-time';
        time.textContent = timeText;
        return { domNodes: [time, title] };
      },
    }),
    headerToolbar: routine?false:{ left: "prev,next today", center: "title", right:element.dataset.agendaView?'':"dayGridMonth,timeGridWeek,timeGridDay" },
    windowResize:()=>{if(timeGrid)calendar.setOption('height',calendarHeight());},
    buttonText: { today: "Hoje", month: "Mês", week: "Semana", day: "Dia" },
    nowIndicator: !routine, navLinks: !routine, dayMaxEvents: 3, selectable: false,
    dayCellClassNames:info=>!routine && info.date.toLocaleDateString('en-CA')===element.dataset.date?['agenda-selected-day']:[],
    eventDidMount: info => {
      const label = weekly && info.timeText ? `${info.timeText} · ${info.event.title}` : info.event.title;
      info.el.title = label;
      info.el.setAttribute('aria-label', label);
    },
    datesSet:info=>{
      resizeEmptyWeeklySlots();
      if(!authenticated || !element.dataset.agendaView)return;
      mutationFeedback='';
      const date=calendar.getDate();const selected=new Date(date.getTime()-date.getTimezoneOffset()*60000).toISOString().slice(0,10);
      element.dataset.date=selected;
      element.querySelectorAll('.fc-daygrid-day[data-date],.fc-timegrid-col[data-date]').forEach(cell=>cell.classList.toggle('agenda-selected-day',cell.dataset.date===selected));
      const url=new URL(location.href);url.searchParams.set('date',selected);history.replaceState(null,'',url);
      document.querySelectorAll('.agenda-context nav a').forEach(link=>{const target=new URL(link.href);target.searchParams.set('date',selected);link.href=target;});
      const input=document.querySelector('.agenda-calendar-filter [name=date]');if(input)input.value=selected;
    },
    editable:false,
    navLinkDayClick:element.dataset.dayUrl?(date)=>{const day=new Date(date.getTime()-date.getTimezoneOffset()*60000).toISOString().slice(0,10);location.assign(element.dataset.dayUrl+'?date='+day);}:undefined,
    events: routine ? JSON.parse(document.getElementById(element.dataset.routineData).textContent) : authenticated ? (info, success, failure) => {
      let limited=false;
      const url = new URL(element.dataset.eventsUrl, location.origin);
      url.searchParams.set("start", info.startStr); url.searchParams.set("end", info.endStr);
      if(element.dataset.agendaView==='month'){url.searchParams.set('compact_month','1');url.searchParams.set('scope',element.dataset.scope||'relevant');}
      if(element.dataset.agendaView==='week')url.searchParams.set('availability','1');
      url.searchParams.set('markers','1');
      fetch(url, { credentials: "same-origin", headers: { Accept: "application/json" } }).then(response => {
        if (!response.ok || !response.headers.get("content-type")?.includes("application/json")) throw Error();
        limited=response.headers.get('X-Results-Truncated')==='1';
        return response.json();
      }).then(data => { status.textContent = [mutationFeedback,limited?'Mostrando os primeiros 1000 registros. Consulte um período menor para ver todos.':''].filter(Boolean).join(' '); success(data); }).catch(() => { status.textContent = "Não foi possível carregar os compromissos. Verifique a conexão ou entre novamente."; failure(new Error("Eventos indisponíveis")); });
    } : records.map(item => ({ ...item, classNames: [`event-${item.category}`] })),
    loading: busy => { element.setAttribute("aria-busy", String(busy)); },
    dateClick: info => {
      if(routine)return;
      if(element.dataset.agendaView==='month'){location.assign(element.dataset.dayUrl+'?date='+info.dateStr.slice(0,10));return;}
      if (authenticated) { const url = new URL(element.dataset.createUrl, location.origin); url.searchParams.set("start", info.date.toISOString()); location.assign(url); }
      else openDialog(null, info.date);
    },
    eventClick: info => { if (!authenticated && !routine) { info.jsEvent.preventDefault(); openDialog(records.find(item => item.id === info.event.id)); } },
    eventDrop:persistMove,
    eventResize:persistMove,
    eventChange: resizeEmptyWeeklySlots,
  });
  calendar.render();
  element._calendar=calendar;
  if (authenticated || routine) return;
  const dialog = document.getElementById("guest-event-dialog");
  const form = document.getElementById("guest-event-form");
  const input = name => document.getElementById(`event-${name}`);
  function localDate(date) { return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16); }
  function openDialog(record, date = new Date()) {
    form.reset(); input("id").value = record?.id || "";
    input("title").value = record?.title || "";
    input("category").value = record?.category || "study";
    input("start").value = localDate(record ? new Date(record.start) : date);
    input("end").value = localDate(record ? new Date(record.end) : new Date(date.getTime() + 3600000));
    input("description").value = record?.description || "";
    document.getElementById("guest-event-delete").hidden = !record;
    document.getElementById("event-form-status").textContent = "";
    dialog.showModal();
  }
  function save(next) {
    try {
      localStorage.setItem(key, JSON.stringify({ version: 1, events: next })); records = next;
      calendar.getEventSources().forEach(source => source.remove());
      calendar.addEventSource(records.map(item => ({ ...item, classNames: [`event-${item.category}`] })));
      status.textContent = "Rascunhos salvos somente neste navegador."; return true;
    } catch { document.getElementById("event-form-status").textContent = "Armazenamento bloqueado ou cheio. Copie suas informações antes de fechar."; return false; }
  }
  document.getElementById("guest-event-new").addEventListener("click", () => openDialog());
  form.addEventListener("submit", event => {
    event.preventDefault(); if (!form.reportValidity()) return;
    const start = new Date(input("start").value), end = new Date(input("end").value);
    if (end <= start) { document.getElementById("event-form-status").textContent = "O término deve ser posterior ao início."; return; }
    const id = input("id").value || crypto.randomUUID();
    if (!records.some(item => item.id === id) && records.length >= 1000) { document.getElementById("event-form-status").textContent = "Limite de 1000 eventos locais atingido."; return; }
    const record = { id, title: input("title").value.trim(), category: input("category").value, description: input("description").value, start: start.toISOString(), end: end.toISOString() };
    if (!record.title) return;
    if (save([...records.filter(item => item.id !== id), record])) dialog.close();
  });
  document.getElementById("guest-event-delete").addEventListener("click", () => { if (confirm("Apagar este compromisso local?")) { if (save(records.filter(item => item.id !== input("id").value))) dialog.close(); } });
});
