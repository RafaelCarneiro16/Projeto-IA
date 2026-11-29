document.addEventListener("DOMContentLoaded", () => {
  const element = document.getElementById("calendar");
  if (!element) return;
  const status = document.getElementById("calendar-status");
  if (!window.FullCalendar) { status.textContent = "Não foi possível carregar o calendário. Atualize a página."; return; }
  const authenticated = Boolean(element.dataset.eventsUrl);
  const key = "studyagent:events:v1";
  const categories = ["study", "break", "exam", "assignment", "class", "personal"];
  let records = [];
  if (!authenticated) {
    try {
      const raw = localStorage.getItem(key);
      if (raw) {
        const data = JSON.parse(raw);
        if (data.version !== 1 || !Array.isArray(data.events) || data.events.length > 1000) throw Error();
        records = data.events.filter(item => typeof item.id === "string" && typeof item.title === "string" && item.title.length <= 180 && categories.includes(item.category) && Number.isFinite(Date.parse(item.start)) && Date.parse(item.end) > Date.parse(item.start));
      }
    } catch { status.textContent = "Não foi possível recuperar os eventos locais. Salvar poderá substituir um arquivo local inválido."; }
  }
  const calendar = new FullCalendar.Calendar(element, {
    locale: "pt-br", initialView: element.dataset.agendaView==='week'?'timeGridWeek':"dayGridMonth", initialDate:element.dataset.date||undefined, height:element.dataset.agendaView==='week'?Math.max(520,innerHeight-320):"auto", firstDay: 1,scrollTime:'06:00:00',
    headerToolbar: { left: "prev,next today", center: "title", right:element.dataset.agendaView?'':"dayGridMonth,timeGridWeek,timeGridDay" },
    windowResize:()=>{if(element.dataset.agendaView==='week')calendar.setOption('height',Math.max(520,innerHeight-320));},
    buttonText: { today: "Hoje", month: "Mês", week: "Semana", day: "Dia" },
    nowIndicator: true, navLinks: true, dayMaxEvents: 3, selectable: false,
    eventDidMount:info=>{info.el.title=info.event.title;},
    editable:false,
    navLinkDayClick:element.dataset.dayUrl?(date)=>{const day=new Date(date.getTime()-date.getTimezoneOffset()*60000).toISOString().slice(0,10);location.assign(element.dataset.dayUrl+'?date='+day);}:undefined,
    events: authenticated ? (info, success, failure) => {
      let limited=false;
      const url = new URL(element.dataset.eventsUrl, location.origin);
      url.searchParams.set("start", info.startStr); url.searchParams.set("end", info.endStr);
      if(element.dataset.agendaView==='month')url.searchParams.set('compact_month','1');
      if(element.dataset.agendaView==='week')url.searchParams.set('availability','1');
      fetch(url, { credentials: "same-origin", headers: { Accept: "application/json" } }).then(response => {
        if (!response.ok || !response.headers.get("content-type")?.includes("application/json")) throw Error();
        limited=response.headers.get('X-Results-Truncated')==='1';
        return response.json();
      }).then(data => { status.textContent = limited?'Mostrando os primeiros 1000 registros. Consulte um período menor para ver todos.':""; success(data); }).catch(() => { status.textContent = "Não foi possível carregar os compromissos. Verifique a conexão ou entre novamente."; failure(new Error("Eventos indisponíveis")); });
    } : records.map(item => ({ ...item, classNames: [`event-${item.category}`] })),
    loading: busy => { element.setAttribute("aria-busy", String(busy)); },
    dateClick: info => {
      if(element.dataset.agendaView==='month'){location.assign(element.dataset.dayUrl+'?date='+info.dateStr.slice(0,10));return;}
      if (authenticated) { const url = new URL(element.dataset.createUrl, location.origin); url.searchParams.set("start", info.date.toISOString()); location.assign(url); }
      else openDialog(null, info.date);
    },
    eventClick: info => { if (!authenticated) { info.jsEvent.preventDefault(); openDialog(records.find(item => item.id === info.event.id)); } },
    eventDrop: async info=>{
      if(!confirm('Confirmar o novo horário desta atividade?')){info.revert();return;}
      const csrf=document.cookie.split('; ').find(x=>x.startsWith('csrftoken='))?.slice(10);
      try{const response=await fetch(info.event.extendedProps.moveUrl,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-CSRFToken':decodeURIComponent(csrf||'')},body:JSON.stringify({start:info.event.start.toISOString(),end:info.event.end?.toISOString(),version:info.event.extendedProps.version,confirmed:true})});const result=await response.json();if(!response.ok)throw Error(result.detail||'Não foi possível reagendar.');info.event.setExtendedProp('version',result.version);status.textContent='Atividade reagendada.';calendar.refetchEvents();}catch(error){info.revert();status.textContent=error.message;}
    },
  });
  calendar.render();
  if (authenticated) return;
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
