/* All model/user text is rendered with textContent; never execute generated HTML. */
document.addEventListener("DOMContentLoaded", () => {
  const app = document.getElementById("assistant-app");
  if (!app) return;
  const $ = id => document.getElementById(id);
  const root = app.dataset.root;
  const form = $("assistant-form");
  const status = $("assistant-status");
  const storageKey = `eleva-conversation-${app.dataset.user}`;
  const reminderOptInsKey = `eleva-reminder-opt-ins-${app.dataset.user}`;
  const remindersSentKey = `eleva-reminders-sent-${app.dataset.user}`;
  const authenticated = app.dataset.authenticated === "yes";
  let current = null, timer = null, sending = false, lastRequest = null, submitting = false;
  let conversations = [], renderedHistory = "", forceBottom = true;
  let awaitingReply = null;
  let selectedFiles = [];
  let visibleProposal = null;
  let activeQuestion = null;
  const renderedReceipts = new Set();
  let deletingConversation = null, deletePending = false;
  const historyInert = new Map();
  const welcome = $("chat-welcome").cloneNode(true);
  const mobileHistory = window.matchMedia("(max-width: 800px)");
  const scheduledReminders = new Map();
  let reminderTimer = null;
  let limits = { files: 10, file_mb: 15 };
  let topicFacts = {};
  const documentState = value => ({queued:"Na fila",processing:"Processando",ready:"Concluído",partial:"Parcial",failed:"Falhou"})[value] || value;
  const documentPhase = value => ({queued:"Na fila",extracting:"Extraindo texto",ocr:"Lendo páginas digitalizadas",indexing:"Organizando conteúdos",complete:"Concluído",failed:"Falhou"})[value] || "Processando";
  const stored = () => { try { return localStorage.getItem(storageKey); } catch { return null; } };
  const remember = id => { try { if (id) localStorage.setItem(storageKey, id); else localStorage.removeItem(storageKey); } catch { /* storage optional */ } };
  const node = (tag, text, className) => { const el = document.createElement(tag); if (text !== undefined) el.textContent = text; if (className) el.className = className; return el; };
  const button = (label, handler) => { const el = node("button", label, "btn btn-secondary"); el.type = "button"; el.addEventListener("click", handler); return el; };
  const dateTime = value => new Date(value).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });
  const icon = name => {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg"); svg.classList.add("icon"); svg.setAttribute("aria-hidden", "true");
    const use = document.createElementNS("http://www.w3.org/2000/svg", "use"); use.setAttribute("href", `#i-${name}`); svg.append(use); return svg;
  };
  function setBusy(value) {
    sending = value;
    for (const id of ["assistant-send", "generate-plan", "replan"]) { $(id).disabled = value; $(id).setAttribute("aria-busy", String(value)); }
  }
  function resizeMessage() {
    const input = $("chat-message"); input.style.height = "auto"; input.style.height = `${Math.min(input.scrollHeight, 160)}px`;
  }
  function setHistoryOpen(open, focus = false) {
    app.classList.toggle("history-collapsed", !open);
    $("toggle-history").setAttribute("aria-expanded", String(open));
    $("toggle-history").setAttribute("aria-label", open ? "Fechar histórico de conversas" : "Abrir histórico de conversas");
    $("history-backdrop").hidden = !open || !mobileHistory.matches;
    const modal = open && mobileHistory.matches;
    $("chat-history").setAttribute("role", modal ? "dialog" : "complementary");
    if (modal) $("chat-history").setAttribute("aria-modal", "true"); else $("chat-history").removeAttribute("aria-modal");
    document.querySelector(".chat-stage").inert = modal;
    for (const element of document.querySelectorAll(".topbar, #sidebar")) {
      if (modal) { if (!historyInert.has(element)) historyInert.set(element, element.inert); element.inert = true; }
      else if (historyInert.has(element)) { element.inert = historyInert.get(element); historyInert.delete(element); }
    }
    if (focus) (open ? $("new-conversation") : $("toggle-history")).focus();
  }
  function openPlanning() {
    $("assistant-tools").open = false;
    $("planning-details").open = true;
    if (!$("planning-panel").open) $("planning-panel").showModal();
  }
  function inlineText(parent, text) {
    // Small Markdown subset, built only from text nodes. Raw HTML and links stay inert.
    for (const part of text.split(/(\*\*[^*\n]+\*\*|`[^`\n]+`)/g)) {
      if (part.startsWith("**") && part.endsWith("**")) parent.append(node("strong", part.slice(2, -2)));
      else if (part.startsWith("`") && part.endsWith("`")) parent.append(node("code", part.slice(1, -1)));
      else parent.append(document.createTextNode(part));
    }
  }
  function richText(text) {
    const content = node("div", undefined, "message-content");
    let list = null, code = null;
    for (const line of text.split("\n")) {
      if (line.trim().startsWith("```")) {
        if (code) code = null;
        else { const pre = node("pre"); code = node("code", ""); pre.append(code); content.append(pre); }
        list = null; continue;
      }
      if (code) { code.textContent += `${line}\n`; continue; }
      const item = line.match(/^\s*(?:([-*])|\d+[.)])\s+(.+)/);
      if (item) {
        const tag = item[1] ? "ul" : "ol";
        if (!list || list.tagName.toLowerCase() !== tag) { list = node(tag); content.append(list); }
        const li = node("li"); inlineText(li, item[2]); list.append(li); continue;
      }
      list = null;
      if (!line.trim()) continue;
      const heading = line.match(/^(#{1,4})\s+(.+)/);
      const block = node(heading ? `h${Math.min(heading[1].length + 1, 4)}` : "p");
      inlineText(block, heading ? heading[2] : line); content.append(block);
    }
    return content;
  }
  function renderFiles() {
    selectedFiles = [...$("chat-files").files];
    $("selected-files").replaceChildren(...[...$("chat-files").files].map((file, index) => {
      const chip = node("div", undefined, "file-chip"), label = node("span", file.name);
      label.title = file.name; label.append(node("small", `PDF · ${(file.size / 1024 / 1024).toLocaleString("pt-BR", { maximumFractionDigits: 1 })} MB`));
      const remove = button("", () => { const transfer = new DataTransfer(); [...$("chat-files").files].forEach((f, i) => { if (i !== index) transfer.items.add(f); }); $("chat-files").files = transfer.files; renderFiles(); });
      remove.className = ""; remove.setAttribute("aria-label", `Remover ${file.name}`); remove.append(icon("close")); chip.append(icon("attachment"), label, remove); return chip;
    }));
  }
  function readStoredKeys(key) {
    try {
      const value = JSON.parse(localStorage.getItem(key) || "[]");
      return Array.isArray(value) ? value.filter(item => typeof item === "string") : [];
    } catch {
      status.textContent = "Não foi possível ler as preferências de lembrete deste navegador.";
      return [];
    }
  }
  function storeKey(key, value) {
    try {
      const values = readStoredKeys(key);
      if (!values.includes(value)) values.push(value);
      localStorage.setItem(key, JSON.stringify(values.slice(-500)));
      return true;
    } catch {
      status.textContent = "O navegador bloqueou o salvamento da preferência de lembrete.";
      return false;
    }
  }
  function scheduleProposalReminders(proposalId, proposal) {
    if (!("Notification" in window) || Notification.permission !== "granted") return;
    if (!readStoredKeys(reminderOptInsKey).includes(proposalId)) return;
    const sent = new Set(readStoredKeys(remindersSentKey));
    for (const session of proposal.sessions || []) {
      if (!["study", "review"].includes(session.kind)) continue;
      const startsAt = Date.parse(session.start);
      if (!Number.isFinite(startsAt) || startsAt <= Date.now()) continue;
      const key = `${proposalId}:${session.start}:${session.topic}:${session.kind}`;
      if (sent.has(key) || scheduledReminders.has(key)) continue;
      scheduledReminders.set(key, {
        at: Math.max(Date.now(), startsAt - 5 * 60 * 1000),
        startsAt,
        kind: session.kind,
        body: session.implementation_intention || `Comece a sessão de ${session.topic}.`,
      });
    }
    if (scheduledReminders.size && reminderTimer === null) {
      reminderTimer = window.setInterval(() => {
        const now = Date.now();
        for (const [key, reminder] of scheduledReminders) {
          if (reminder.at > now) continue;
          scheduledReminders.delete(key);
          if (Notification.permission !== "granted" || reminder.startsAt <= now) continue;
          try {
            const minutes = Math.max(1, Math.ceil((reminder.startsAt - now) / 60000));
            const kind = reminder.kind === "review" ? "revisão" : "estudo";
            new Notification(`Sessão de ${kind} em ${minutes} min`, { body: reminder.body });
            storeKey(remindersSentKey, key);
          } catch {
            status.textContent = "O navegador não conseguiu exibir um lembrete.";
          }
        }
        if (!scheduledReminders.size) {
          window.clearInterval(reminderTimer);
          reminderTimer = null;
        }
      }, 15000);
    }
  }
  function clearProposalReminders(proposalId) {
    for (const key of scheduledReminders.keys()) {
      if (key.startsWith(`${proposalId}:`)) scheduledReminders.delete(key);
    }
    if (!scheduledReminders.size && reminderTimer !== null) {
      window.clearInterval(reminderTimer);
      reminderTimer = null;
    }
  }
  async function enableProposalReminders(proposalId, proposal, state) {
    if (!window.isSecureContext || !("Notification" in window)) {
      status.textContent = "Este navegador não oferece notificações nesta conexão.";
      return;
    }
    const permission = Notification.permission === "default"
      ? await Notification.requestPermission()
      : Notification.permission;
    if (permission !== "granted") {
      status.textContent = "Permissão para notificações não concedida; o plano continua disponível sem lembretes.";
      return;
    }
    if (!storeKey(reminderOptInsKey, proposalId)) return;
    if (state === "confirmed") scheduleProposalReminders(proposalId, proposal);
    status.textContent = state === "confirmed"
      ? "Lembretes ativados. Eles funcionam enquanto esta página estiver aberta."
      : "Preferência salva; os lembretes começam após confirmar o plano.";
  }
  async function api(url, options = {}) {
    const response = await fetch(url, { credentials: "same-origin", signal: AbortSignal.timeout(15000), ...options });
    if (response.redirected) { location.assign(response.url); throw new Error("Entre para continuar."); }
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Não foi possível concluir a operação.");
    return data;
  }
  function availabilityRow(value = {}) {
    const row = node("div", undefined, "agent-window");
    const day = node("select"); day.setAttribute("aria-label", "Dia da semana");
    ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"].forEach((name, i) => { const o = node("option", name); o.value = String(i); day.append(o); });
    day.value = String(value.weekday ?? 0);
    const start = node("input"); start.type = "time"; start.setAttribute("aria-label", "Início da disponibilidade"); start.value = value.start?.slice(0, 5) || "18:00";
    const end = node("input"); end.type = "time"; end.setAttribute("aria-label", "Fim da disponibilidade"); end.value = value.end?.slice(0, 5) || "19:00";
    row.append(day, start, end, button("Remover", () => row.remove())); $("plan-windows").append(row);
  }
  function populate(facts = {}) {
    topicFacts = Object.fromEntries((facts.topics || []).map(t => [typeof t === "string" ? t : t.name, typeof t === "string" ? { name:t } : t]));
    $("plan-objective").value = facts.objective || "";
    $("plan-deadline").value = facts.deadline || "";
    $("plan-topics").value = (facts.topics || []).map(t => typeof t === "string" ? t : t.name).join("\n");
    $("plan-windows").replaceChildren(); (facts.availability || []).forEach(availabilityRow);
    topicSettings();
  }
  function topicSettings() {
    const names = $("plan-topics").value.split("\n").map(n => n.trim()).filter(Boolean);
    $("topic-settings").replaceChildren(...names.map(name => {
      const row = node("fieldset", undefined, "agent-message"); row.dataset.topic = name; row.append(node("legend", name));
      const old = topicFacts[name] || {};
      for (const [field,label,min,max] of [["difficulty","Dificuldade",1,5],["relevance","Relevância",1,5],["prior","Conhecimento prévio",0,5],["concepts","Conceitos estimados",1,100],["exercises","Exercícios",0,100]]) {
        const wrapper = node("label", label); const input = node("input"); input.type="number"; input.min=min; input.max=max; input.placeholder="Não informado";
        input.value=(!old.provided_fields || old.provided_fields.includes(field)) ? old[field] ?? "" : ""; input.dataset.field=field;
        input.addEventListener("change",()=>{
          const updated={...topicFacts[name],name};
          const provided=new Set(updated.provided_fields || ["difficulty","relevance","prior","concepts","exercises"].filter(key=>updated[key]!==undefined));
          if(input.value===""){delete updated[field];provided.delete(field);} else {updated[field]=Number(input.value);provided.add(field);}
          updated.provided_fields=[...provided];topicFacts[name]=updated;
        });
        wrapper.append(input); row.append(wrapper);
      }
      const label = node("label","Pré-requisitos (nomes separados por vírgula)"); const input=node("input"); input.value=(old.prerequisites || []).join(", "); input.dataset.field="prerequisites";
      input.addEventListener("change",()=>{topicFacts[name]={...topicFacts[name],name,prerequisites:input.value.split(",").map(s=>s.trim()).filter(Boolean)};}); label.append(input); row.append(label);
      return row;
    }));
  }
  function readFacts() {
    const facts = {};
    if ($("plan-objective").value.trim()) facts.objective = $("plan-objective").value.trim();
    if ($("plan-deadline").value) facts.deadline = $("plan-deadline").value;
    if ($("plan-topics").value.trim()) facts.topics = $("plan-topics").value.split("\n").map(s => s.trim()).filter(Boolean).map(name => topicFacts[name] || {name});
    const rows = [...$("plan-windows").children];
    if (rows.length) facts.availability = rows.map(row => ({ weekday: Number(row.children[0].value), start: row.children[1].value, end: row.children[2].value }));
    return facts;
  }
  async function act(id, action, control) {
    const data = new FormData(); data.set("csrfmiddlewaretoken", form.elements.csrfmiddlewaretoken.value); data.set("confirm", "yes");
    control.disabled = true;
    try { const result = await api(`${root}propostas/${id}/${action}/`, { method: "POST", body: data }); status.textContent = result.detail; await loadHistory(); }
    catch (error) { status.textContent = error.message; }
    finally { control.disabled = false; }
  }
  function renderQuestion(question) {
    const panel=node("form",undefined,"agent-question form-fields"); panel.setAttribute("aria-label",question.prompt);panel.append(node("strong",question.prompt));
    const currentCard=activeQuestion?.id===question.id && activeQuestion?.version===question.version;
    if(!currentCard){panel.append(node("p","Etapa anterior. As respostas e correções permanecem no histórico.","small muted"));return panel;}
    const inputs=[];
    const add=(type,label,value="")=>{const wrapper=node("label",label);const input=node("input");input.type=type;input.value=value;input.name=question.id;wrapper.append(input);panel.append(wrapper);inputs.push(input);return input;};
    if(["single","multiple"].includes(question.kind))for(const option of question.options){const input=add(question.kind==="single"?"radio":"checkbox",option,option);if(question.scope)input.checked=true;}
    else if(question.kind==="mastery")for(const option of question.options){const input=add("number",option);input.min=0;input.max=5;input.placeholder="Não informado";input.dataset.topic=option;}
    else if(question.kind==="availability"){
      const windows=node("div");panel.append(windows);
      const addWindow=()=>{const row=node("div",undefined,"agent-window");const day=node("select");day.setAttribute("aria-label","Dia da semana");["Segunda","Terça","Quarta","Quinta","Sexta","Sábado","Domingo"].forEach((name,i)=>{const option=node("option",name);option.value=i;day.append(option);});const start=node("input");start.type="time";start.setAttribute("aria-label","Disponível a partir de");const end=node("input");end.type="time";end.setAttribute("aria-label","Disponível até");const from=node("label","Início");from.append(start);const until=node("label","Fim");until.append(end);row.append(day,from,until,button("Remover",()=>row.remove()));windows.append(row);};
      addWindow();panel.append(button("Outra faixa",addWindow));panel.windows=windows;
    }else add(question.kind==="date"?"date":"text",question.kind==="date"?"Data":"Sua resposta");
    const submit=node("button",question.scope?"Correto, usar estes conteúdos":"Continuar","btn btn-primary");submit.type="submit";panel.append(submit);
    panel.addEventListener("submit",event=>{event.preventDefault();let value;
      if(question.kind==="availability")value=[...panel.windows.children].map(row=>({weekday:Number(row.querySelector('select').value),start:row.querySelectorAll('input')[0].value,end:row.querySelectorAll('input')[1].value}));
      else if(question.kind==="mastery")value=Object.fromEntries(inputs.filter(input=>input.value!=="").map(input=>[input.dataset.topic,Number(input.value)]));
      else if(["single","multiple"].includes(question.kind))value=inputs.filter(input=>input.checked).map(input=>input.value);
      else value=inputs[0].value;
      const summary=typeof value==="string"?value:question.kind==="availability"?value.map(w=>`${["Segunda","Terça","Quarta","Quinta","Sexta","Sábado","Domingo"][w.weekday]}, ${w.start}–${w.end}`).join("; "):question.kind==="mastery"?Object.entries(value).map(([topic,level])=>`${topic}: ${level}/5`).join("; "):value.join(", ");
      send("",`${question.prompt}\nMinha resposta: ${summary}`,{reference:{id:question.id,version:question.version},value});
    });
    return panel;
  }
  function renderMessage(message, proposalStatuses) {
    const card = node("article", undefined, `agent-message agent-${message.role}`);
    card.dataset.messageId = message.id;
    const payload = message.payload || {};
    card.append(node("strong", message.role === "user" ? "Você" : "ELEVA"));
    if(message.role === "user")card.append(node("p",message.text));
    else if(message.text!==payload.interaction_card?.prompt)card.append(richText(message.text));
    if (payload.kind === "study_recommendation") {
      const questionnaire = node("a", "Abrir questionário de estudo", "link");
      questionnaire.href = app.dataset.studyQuestionnaire;
      card.append(questionnaire);
    }
    const knowledge = payload.knowledge || payload.proposal?.material_knowledge;
    if (knowledge) {
      const rankedConcepts = [...(knowledge.concepts || [])].sort((first, second) =>
        Number(Boolean(second.required)) - Number(Boolean(first.required)) ||
        (second.exercises?.length || 0) - (first.exercises?.length || 0)
      );
      const seenTopics = new Set();
      const topics = [];
      for (const concept of rankedConcepts) {
        const names = [concept.name, ...(concept.aliases || [])].map(name =>
          name.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().trim().replace(/\s+/g, " ")
        );
        if (!names.some(name => seenTopics.has(name))) topics.push(concept.name);
        for (const name of names) seenTopics.add(name);
      }
      if (topics.length) {
        const details = node("details");
        details.append(node("summary", "Tópicos candidatos do material"));
        for (const topic of topics) {
          details.append(button(topic, () => {
            const field = $("plan-topics");
            const existing = field.value.trim();
            field.value = existing ? `${existing}\n${topic}` : topic;
            openPlanning();
          }));
        }
        card.append(details);
      }
      if(knowledge.documents?.some(document=>!document.text_complete))card.append(node("p","Há partes dos materiais ainda não analisadas. Confira essa limitação antes de confirmar o escopo.","small"));
      for(const warning of knowledge.warnings || [])card.append(node("p",warning,"small"));
      const map = node("details"); map.append(node("summary", "Conhecimentos, questões e pré-requisitos"));
      for (const concept of knowledge.concepts || []) {
        map.append(node("h3", concept.name), node("p", `${concept.discipline} · ${concept.nature === "inferred" ? "Inferido" : "Explícito"} · complexidade ${concept.difficulty}/5 · incerteza ${concept.uncertainty}`, "small muted"));
        if (concept.prerequisites?.length) map.append(node("p", `Antes: ${concept.prerequisites.join(", ")}`, "small"));
        for (const source of concept.sources || []) map.append(node("p", `${source.source}, página ${source.page}: “${source.quote}”`, "small"));
      }
      for (const question of knowledge.questions || []) map.append(node("p", `${question.source} · questão ${question.number}, p. ${question.page}: ${question.objective}`, "small"));
      for (const gap of knowledge.gaps || []) map.append(node("p", `A esclarecer: ${gap}`, "small muted"));
      card.append(map);
    }
    for (const doc of message.documents || []) {
      const link = node("a", `${doc.name} · ${documentState(doc.status)}`, "small"); link.href = `${root}documentos/${doc.id}/`; card.append(link);
      if (doc.status === "processing" || doc.status === "queued") {
        const progress=node("progress"); progress.max=100; progress.value=doc.progress || 0; progress.setAttribute("aria-label",`Processamento de ${doc.name}`); card.append(progress,node("p",`${documentPhase(doc.phase)} · ${doc.progress || 0}%`,"small muted"));
      }
    }
    for (const doc of payload.documents || []) {
      card.append(node("p", `${doc.name}: ${doc.pages} páginas · ${documentState(doc.status)}. ${doc.warning || ""}`, "small muted"));
      if (doc.analysis?.topic_groups?.length) {
        const details=node("details"); details.append(node("summary","Assuntos relacionados e redundâncias"));
        for (const group of doc.analysis.topic_groups) details.append(node("p",`${group.topic} · páginas ${group.pages.join(", ")} · ${group.similar_chunks} trechos relacionados`,"small")); card.append(details);
      }
      if (doc.analysis?.possible_dependencies?.length) {
        const details=node("details"); details.append(node("summary","Possíveis pré-requisitos — confira antes de usar"));
        for (const dep of doc.analysis.possible_dependencies) details.append(node("p",`Página ${dep.page}: ${dep.candidate}`,"small")); card.append(details);
      }
    }
    if (payload.profile_notice) {
      const notice = node("section", undefined, "agent-profile-notice");
      notice.append(node("h3", payload.profile_notice.title));
      for (const step of payload.profile_notice.steps) notice.append(node("p", `${step.title} · ${step.estimate}`, "small"));
      notice.append(node("p", "Os tempos de preenchimento são aproximados.", "small muted"));
      const complete = node("a", "Completar meu perfil", "btn btn-secondary"); complete.href = app.dataset.profile;
      const actions = node("div", undefined, "actions mt-3");
      actions.append(complete, button("Continuar sem preencher", () => send("skip_profile", "Continuar sem preencher o perfil.")));
      notice.append(actions); card.append(notice);
    }
    if (payload.kind === "calendar_proposal") {
      for(const clarification of payload.clarifications || [])card.append(node("p",clarification,"small"));
      const proposal = payload.calendar_proposal;
      const state = proposalStatuses[proposal.id] || proposal.status;
      if(proposal.operations.some(op=>["create_task","create_goal"].includes(op.action)))card.append(node("p","Esta confirmação também cria as tarefas e metas descritas abaixo, sem inventar horários."));
      const labels = {create:"Adicionar compromisso",update:"Alterar compromisso",delete:"Excluir compromisso",move_study:"Reagendar sessão de estudo",create_series:"Adicionar rotina",update_series:"Alterar rotina",delete_series:"Excluir rotina",except:"Cancelar ocorrências",create_task:"Criar tarefa",create_goal:"Criar meta diária"};
      labels.update_task="Alterar tarefa e meta vinculada";labels.delete_task="Excluir tarefa e meta vinculada";
      labels.set_task_status="Atualizar progresso da tarefa";
      card.append(node("h3", `Alterações na agenda · versão ${proposal.version}`));
      for (const operation of proposal.operations) {
        const item = node("section", undefined, "agent-calendar-operation");
        item.append(node("strong", `${labels[operation.action] || "Alteração"}${operation.title ? `: ${operation.title}` : ""}`));
        if (operation.previous?.title) item.append(node("p", operation.previous.title, "small"));
        if (operation.previous?.weekdays) item.append(node("p", `Série atual: ${operation.previous.weekdays.map(d => ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"][d]).join(", ")} · ${operation.previous.start_time}–${operation.previous.end_time}`, "small muted"));
        if (operation.action === "delete_series") item.append(node("p", `Esta proposta remove toda a série: ${operation.previous?.occurrences ?? "todas as"} ocorrências sem edição individual.`, "small"));
        if (operation.previous?.start) item.append(node("p", `Antes: ${dateTime(operation.previous.start)} – ${dateTime(operation.previous.end)}`, "small muted"));
        if (operation.start) item.append(node("p", dateTime(operation.start)));
        if (operation.due_date) item.append(node("p",`${operation.action==="create_goal"?"Meta do dia":"Tarefa com prazo"}: ${operation.due_date}${operation.objective?' · '+operation.objective:''}`));
        if(operation.status)item.append(node("p",{planned:"Planejada",done:"Concluída",partial:"Parcial",deferred:"Adiada",missed:"Não realizada"}[operation.status]));
        if (operation.end) item.append(node("p", `Até ${dateTime(operation.end)}`));
        if (operation.weekdays) item.append(node("p", operation.weekdays.map(d => ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"][d]).join(", ")));
        if (operation.start_time || operation.end_time) item.append(node("p", `${operation.start_time || ""} – ${operation.end_time || ""}`));
        if (operation.start_date || operation.end_date) item.append(node("p", `${operation.start_date || ""} até ${operation.end_date || ""}`));
        card.append(item);
      }
      if (state === "pending") {
        const actions = node("div", undefined, "actions mt-3");
        for (const [action, label] of [["confirm", "Confirmar alterações"], ["cancel", "Cancelar proposta"]]) {
          const control = button(label, async () => {
            control.disabled = true;
            const data = new FormData(); data.set("csrfmiddlewaretoken", form.elements.csrfmiddlewaretoken.value);
            data.set("confirm", "yes"); data.set("version", String(proposal.version));
            try { const result = await api(`${root}agenda/propostas/${proposal.id}/${action}/`, {method:"POST",body:data}); status.textContent = result.detail; await loadHistory(); }
            catch (error) { status.textContent = error.message; control.disabled = false; }
          }); actions.append(control);
          if(action==="confirm")control.className="btn btn-primary";
        }
        actions.append(button("Solicitar alterações", () => { $("chat-message").value = "Quero alterar a proposta: "; $("chat-message").focus(); }));
        card.append(actions);
      } else card.append(node("p", {confirmed:"Alterações aplicadas",cancelled:"Proposta cancelada",replaced:"Substituída por uma proposta mais recente"}[state] || state, "small"));
      const agenda = node("a", "Abrir agenda", "btn btn-secondary");
      const goalDay=proposal.operations.find(op=>op.due_date)?.due_date;
      agenda.href = goalDay ? `/agenda/?date=${encodeURIComponent(goalDay)}` : "/agenda/"; card.append(agenda);
      const plans=node("a","Ver tarefas e planos","btn btn-secondary");plans.href="/planos/";card.append(plans);
    }
    if (payload.knowledge?.documents?.some(document => !document.text_complete)) {
      card.append(button("Continuar interpretação dos materiais", () => send("", "Continue a interpretação da parte ainda não analisada dos materiais.")));
    }
    if (payload.interaction_card) card.append(renderQuestion(payload.interaction_card));
    if (payload.kind === "fact_suggestions") {
      card.append(node("p",`Objetivo: ${payload.facts.objective || "não informado"}; prazo: ${payload.facts.deadline || "não informado"}; conteúdos: ${(payload.facts.topics || []).map(t=>t.name).join(", ") || "não informados"}.`));
      card.append(button("Revisar informações interpretadas",()=>{populate(payload.facts);openPlanning();$("plan-objective").focus();}));
    }
    for (const source of payload.sources || []) {
      const details = node("details"); details.append(node("summary", `${source.kind === "science" ? "Evidência revisada" : "Material enviado"}: ${source.source}, página ${source.page}`), node("p", source.text, "small")); card.append(details);
    }
    if (payload.kind === "proposal") {
      for(const clarification of payload.clarifications || [])card.append(node("p",clarification,"small"));
      const proposal = payload.proposal;
      card.append(node("p","Ao confirmar, as sessões também terão tarefas e metas diárias vinculadas ao mesmo plano.","small"));
      for(const op of proposal.extra_operations || []){
        card.append(node("p",`Também será criado: ${op.title || "alteração de rotina"} · ${op.due_date || op.start || op.start_date || ""}`,"small"));
        if(op.start && op.end)card.append(node("p",`${dateTime(op.start)} até ${dateTime(op.end)}`,"small"));
        if(op.weekdays)card.append(node("p",`${op.weekdays.map(day=>["Segunda","Terça","Quarta","Quinta","Sexta","Sábado","Domingo"][day]).join(', ')} · ${op.start_time}–${op.end_time} · ${op.start_date} a ${op.end_date}`,"small"));
        if(["create_task","create_goal"].includes(op.action))card.append(node("p",op.plan_related===false?"Tarefa independente deste plano.":"Tarefa vinculada ao mesmo plano, sem duplicar a obrigação.","small"));
      }
      const state = proposalStatuses[payload.proposal_id] || payload.status;
      card.dataset.proposalStatus = state;
      card.append(node("h3", payload.objective), node("p", `${proposal.facts.start_date || "Hoje"} até ${proposal.facts.deadline} · ${proposal.sessions.length} itens na agenda · ${proposal.scheduled_minutes} min de estudo/revisão / ${proposal.estimated_minutes} min estimados · ${proposal.available_minutes} min disponíveis`));
      const basis = node("details"); basis.append(node("summary", "Como este plano foi estimado e fundamentado"));
      if (proposal.effort_range) {
        const effort = proposal.effort_range;
        card.append(node("p", `Preparação estimada: ${effort.lower_minutes}–${effort.upper_minutes} min. ${effort.provenance === "declared" ? "Esforço informado por você." : "Estimativa inicial; ajuste conforme seu progresso."}`, "small"));
        if (effort.unknown_prior?.length) card.append(node("p", `Conhecimento prévio ainda não informado: ${effort.unknown_prior.join(", ")}.`, "small muted"));
        basis.append(node("p", effort.explanation, "small"));
      }
      if (proposal.demand) card.append(node("p", `Viabilidade: ${proposal.demand.label}. Déficit estimado: ${proposal.demand.deficit_minutes} min.`, "small"));
      for (const strategy of proposal.strategies || []) card.append(node("p", `${strategy.topic}: ${strategy.instruction}`, "small"));
      for (const adaptation of proposal.behavioral_adaptations || []) card.append(node("p", adaptation.instruction, "small"));
      proposal.warnings.forEach(warning => card.append(node("p", warning, "small muted")));
      for (const adaptation of proposal.scientific_adaptations || []) {
        basis.append(node("p", `${adaptation.name} · ${adaptation.support_label}: ${adaptation.message}`, "small"));
        for (const reference of adaptation.references || []) basis.append(node("p", `${adaptation.id} · ${reference.citation.replace(/\.?\s*DOI:\s*None\.?$/i, "")}`, "small muted"));
      }
      for (const topic of proposal.topics) if (topic.material_signals) {
        const signal = topic.material_signals;
        basis.append(node("p", `${topic.name}: ${signal.matched_chunks} trechos relacionados, ${signal.words} palavras e ${signal.exercise_signals} sinais de exercícios. Estimativa local experimental baseada no material.`, "small muted"));
      }
      const details = node("details"); details.append(node("summary", "Ver conteúdos, datas e prioridades"));
      const labels = { study: "Estudo", review: "Revisão", break: "Pausa" };
      const list = node("ol");
      proposal.sessions.forEach(session => {
        const item = node("li", `${labels[session.kind] || "Estudo"}${session.kind === "break" ? "" : `: ${session.topic}`} · ${new Date(session.start).toLocaleString("pt-BR")} – ${new Date(session.end).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" })} · ${session.minutes} min${session.priority === undefined ? "" : ` · prioridade ${session.priority}`}`);
        if (session.self_test) item.append(node("p", session.self_test.instruction, "small muted"));
        if (session.implementation_intention) item.append(node("p", session.implementation_intention, "small muted"));
        if (session.material_steps?.length) {
          const steps = node("ul");
          session.material_steps.forEach(step => steps.append(node("li", `${step.title} — ${step.source}, p. ${step.page}`)));
          item.append(steps);
        }
        list.append(item);
      });
      details.append(list); card.append(details);
      for (const reference of proposal.references || []) basis.append(node("p", `${reference.rule} v${reference.version}: ${reference.citation}${reference.page ? `, p. ${reference.page}` : ""}`, "small muted"));
      card.append(basis);
      if (state === "pending") {
        const actions = node("div", undefined, "actions mt-3");
        const confirm = button("Revisar confirmação", () => {
          const panel = node("div", undefined, "agent-confirm mt-3");
          panel.append(node("p", proposal.replaces ? "Confirma a substituição das sessões futuras deste plano?" : "Confirma adicionar estas sessões ao calendário?"));
          const yes = button("Confirmar e adicionar ao calendário", () => act(payload.proposal_id, "confirm", yes));
          panel.append(yes, button("Voltar", () => panel.remove())); card.append(panel);
        });
        confirm.disabled = !proposal.sessions.length;
        confirm.className="btn btn-primary";
        const cancel = button("Cancelar proposta", () => act(payload.proposal_id, "cancel", cancel));
        actions.append(confirm, button("Editar plano ou horários", () => { populate(proposal.facts); openPlanning(); $("plan-objective").focus(); }), cancel); card.append(actions);
      } else card.append(node("p", ({ confirmed: "Plano adicionado à agenda", cancelled: "Proposta cancelada", replaced: "Proposta substituída" })[state] || "Proposta encerrada", "badge"));
      const hasIfThenRule = (proposal.scientific_adaptations || []).some(adaptation => adaptation.id === "R04");
      if (state === "confirmed" && hasIfThenRule) scheduleProposalReminders(payload.proposal_id, proposal);
      else clearProposalReminders(payload.proposal_id);
      if (hasIfThenRule && ["pending", "confirmed"].includes(state)) {
        card.append(button("Ativar lembretes do navegador", () => {
          enableProposalReminders(payload.proposal_id, proposal, state).catch(error => {
            status.textContent = `Não foi possível ativar os lembretes: ${error.message}`;
          });
        }), node("p", "Os lembretes aparecem 5 minutos antes e exigem que esta página permaneça aberta.", "small muted"));
      }
    }
    return card;
  }
  async function loadHistory() {
    clearTimeout(timer);
    if (!current) return;
    const selected = current;
    const data = await api(`${root}historico/${selected}/`);
    if (current !== selected) return;
    visibleProposal = data.pending_proposal || null;
    activeQuestion = data.context?._flow?.card || null;
    const pane = $("chat-messages");
    const nearBottom = pane.scrollHeight - pane.scrollTop - pane.clientHeight < 90;
    const scrollTop = pane.scrollTop;
    const signature = JSON.stringify([data.messages, data.proposals, data.pending]);
    if (signature !== renderedHistory) {
      const previousAnswers = new Set([...pane.querySelectorAll("article.agent-assistant")].map(article => article.dataset.messageId));
      const newAnswer = data.messages.findLast(message => message.role === "assistant" &&
        ((awaitingReply && message.payload?._interaction_id === awaitingReply) ||
          (renderedHistory && !previousAnswers.has(String(message.id))))
      );
      const expanded = new Set([...pane.querySelectorAll("article details[open]")].map(el => `${el.closest("article").dataset.messageId}:${[...el.closest("article").querySelectorAll("details")].indexOf(el)}`));
      const articles = data.messages.map(message => renderMessage(message, data.proposals));
      pane.replaceChildren(...articles);
      for (const article of pane.querySelectorAll("article")) [...article.querySelectorAll("details")].forEach((el, i) => { el.open = expanded.has(`${article.dataset.messageId}:${i}`); });
      if (data.pending.length) {
        const pending = node("div", undefined, "message-pending"); pending.append(node("span", undefined, "spinner"), node("span", "Preparando sua resposta…")); pane.append(pending);
        pending.append(button("Interromper", async () => {
          const body = new FormData(); body.set("csrfmiddlewaretoken", form.elements.csrfmiddlewaretoken.value);
          try { await api(`${root}interacoes/${data.pending[0].id}/cancelar/`, {method:"POST", body}); await loadHistory(); }
          catch (error) { status.textContent = error.message; }
        }));
      }
      renderedHistory = signature;
      if (newAnswer) {
        const article = articles[data.messages.indexOf(newAnswer)];
        const padding = parseFloat(getComputedStyle(pane).paddingTop) || 0;
        pane.scrollTop += article.getBoundingClientRect().top - pane.getBoundingClientRect().top - pane.clientTop - padding;
        if (newAnswer.payload?._interaction_id === awaitingReply) awaitingReply = null;
      } else {
        pane.scrollTop = forceBottom || nearBottom ? pane.scrollHeight : scrollTop;
      }
    }
    forceBottom = false;
    const shown=data.messages.filter(message=>message.role==="assistant" && message.payload?._interaction_id).at(-1);
    if(shown && !renderedReceipts.has(shown.id)){
      renderedReceipts.add(shown.id);const receipt=new FormData();receipt.set("csrfmiddlewaretoken",form.elements.csrfmiddlewaretoken.value);
      api(`${root}interacoes/${shown.payload._interaction_id}/apresentacao/`,{method:"POST",body:receipt}).catch(()=>renderedReceipts.delete(shown.id));
    }
    setBusy(data.pending.length > 0);
    $("jump-to-latest").hidden = pane.scrollHeight - pane.scrollTop - pane.clientHeight < 90;
    if (sending) {
      status.textContent = "Analisando sua mensagem e seus materiais…";
      timer = setTimeout(() => loadHistory().catch(error => {
        status.textContent = "Não consegui atualizar a resposta. Vou tentar consultar novamente.";
        setBusy(false);
        timer = setTimeout(() => loadHistory().catch(error => { status.textContent = error.message; setBusy(false); }), 5000);
      }), 750);
    } else status.textContent = "";
  }
  function renderConversations() {
    const search = $("conversation-search").value.trim().toLocaleLowerCase("pt-BR");
    const matches = conversations.filter(c => c.title.toLocaleLowerCase("pt-BR").includes(search));
    $("conversation-list").replaceChildren(...matches.map(c => {
      const item = button(c.title, async () => {
        if (submitting) return;
        current = c.id; visibleProposal = null; awaitingReply = null; remember(current); populate(); renderedHistory = ""; forceBottom = true;
        $("conversation-title").textContent = c.title; renderConversations();
        if (mobileHistory.matches) setHistoryOpen(false, true);
        try { await loadHistory(); } catch (error) { status.textContent = error.message; setBusy(false); }
      });
      item.className = "conversation-item"; item.title = c.title; item.setAttribute("aria-current", String(c.id === current));
      const row = node("div", undefined, "conversation-row");
      const remove = button("", () => {
        if (submitting || deletePending) return;
        deletingConversation = c.id; $("delete-chat-name").textContent = c.title; $("delete-chat-error").textContent = "";
        $("delete-chat-dialog").showModal(); $("cancel-delete-chat").focus();
      });
      remove.className = "conversation-delete"; remove.title = "Excluir conversa"; remove.setAttribute("aria-label", `Excluir conversa: ${c.title}`); remove.append(icon("trash"));
      row.append(item, remove); return row;
    }));
    if (!matches.length) $("conversation-list").append(node("p", search ? "Nenhuma conversa encontrada." : "Suas próximas ideias começam em uma nova conversa.", "history-empty"));
  }
  async function listConversations() {
    const data = await api(`${root}historico/`); limits = data.limits; $("files-limit").textContent = limits.files;
    conversations = data.conversations;
    if (current && !conversations.some(c => c.id === current)) { current = null; remember(null); }
    $("conversation-title").textContent = conversations.find(c => c.id === current)?.title || "Uma conversa, novas possibilidades.";
    renderConversations();
  }
  async function send(action = "", message = null, cardAnswer = null) {
    if (!authenticated) { location.assign(`/contas/login/?next=${encodeURIComponent(root)}`); return; }
    if (sending) return;
    if ($("chat-files").files.length > limits.files || [...$("chat-files").files].some(f => f.size > limits.file_mb * 1024 * 1024 || !f.name.toLowerCase().endsWith(".pdf"))) {
      status.textContent = `Envie até ${limits.files} PDFs por mensagem, cada um com até ${limits.file_mb} MB.`; return;
    }
    const data = new FormData(form);
    if (message !== null) data.set("message", message);
    if (!data.get("message").trim() && !$("chat-files").files.length) return;
    if (current) data.set("conversation_id", current);
    if (visibleProposal) data.set("proposal_ref", JSON.stringify(visibleProposal));
    data.set("action", action);
    if(cardAnswer){data.set("card_ref",JSON.stringify(cardAnswer.reference));data.set("card_value",JSON.stringify(cardAnswer.value));}
    data.set("facts", JSON.stringify(action === "planning" || action === "replan" ? readFacts() : {}));
    // Retain idempotency key only for a retry of the exact same request.
    const signature = JSON.stringify([current, data.get("message"), action, data.get("facts"), data.get("proposal_ref"), data.get("card_ref"),data.get("card_value"), [...$("chat-files").files].map(f => [f.name, f.size, f.lastModified])]);
    if (!lastRequest || lastRequest.signature !== signature) lastRequest = { signature, key: crypto.randomUUID() };
    data.set("request_key", lastRequest.key);
    submitting = true; setBusy(true); $("new-conversation").disabled = true; status.textContent = "Enviando…";
    try {
      const response = await api(form.action, { method: "POST", body: data }); current = response.conversation_id; remember(current);
      awaitingReply = response.interaction_id;
      $("chat-message").value = ""; $("chat-files").value = ""; renderFiles(); lastRequest = null;
      resizeMessage(); $("planning-panel").close(); $("assistant-tools").open = false;
      forceBottom = true; status.textContent = "Mensagem recebida."; await listConversations(); await loadHistory();
    } catch (error) { status.textContent = error.message; setBusy(false); }
    finally { submitting = false; $("new-conversation").disabled = false; }
  }
  form.addEventListener("submit", event => { event.preventDefault(); send(); });
  $("generate-plan").addEventListener("click", () => send("planning", "Preparar um planejamento de estudos com os dados informados."));
  $("replan").addEventListener("click", () => send("replan", "Replanejar as sessões futuras não concluídas do plano."));
  $("add-window").addEventListener("click", () => availabilityRow());
  $("refresh-topic-settings").addEventListener("click",topicSettings);
  $("plan-topics").addEventListener("change",topicSettings);
  $("chat-files").addEventListener("change", () => {
    const unique = new Map([...selectedFiles, ...$("chat-files").files].map(file => [`${file.name}:${file.size}:${file.lastModified}`, file]));
    const transfer = new DataTransfer(); unique.forEach(file => transfer.items.add(file)); $("chat-files").files = transfer.files; renderFiles();
  });
  $("new-conversation").addEventListener("click", () => {
    if (submitting) return;
    clearTimeout(timer); current = null; visibleProposal = null; awaitingReply = null; remember(null); lastRequest = null; renderedHistory = ""; forceBottom = true; setBusy(false); populate();
    $("chat-message").value = ""; $("chat-files").value = ""; renderFiles(); resizeMessage();
    $("chat-messages").replaceChildren(welcome.cloneNode(true)); $("chat-messages").scrollTop = 0; $("conversation-title").textContent = "Uma conversa, novas possibilidades."; $("jump-to-latest").hidden = true; status.textContent = "";
    if (authenticated) renderConversations();
    if (mobileHistory.matches) setHistoryOpen(false); $("chat-message").focus();
  });
  $("conversation-search").addEventListener("input", () => { if (authenticated) renderConversations(); });
  $("cancel-delete-chat").addEventListener("click", () => $("delete-chat-dialog").close());
  $("delete-chat-dialog").addEventListener("cancel", event => { if (deletePending) event.preventDefault(); });
  $("confirm-delete-chat").addEventListener("click", async () => {
    if (!deletingConversation || deletePending || submitting) return;
    const id = deletingConversation;
    const data = new FormData(); data.set("csrfmiddlewaretoken", form.elements.csrfmiddlewaretoken.value); data.set("confirm", "yes");
    deletePending = true; $("confirm-delete-chat").disabled = true; $("cancel-delete-chat").disabled = true;
    $("confirm-delete-chat").setAttribute("aria-busy", "true"); $("delete-chat-error").textContent = "";
    try {
      await api(`${root}conversas/${id}/excluir/`, { method: "POST", body: data });
      $("delete-chat-dialog").close();
      if (current === id) $("new-conversation").click();
      conversations = conversations.filter(c => c.id !== id); renderConversations();
      $("new-conversation").focus(); status.textContent = "Conversa excluída.";
    } catch (error) { $("delete-chat-error").textContent = error.message; }
    finally { deletePending = false; $("confirm-delete-chat").disabled = false; $("cancel-delete-chat").disabled = false; $("confirm-delete-chat").setAttribute("aria-busy", "false"); }
  });
  $("toggle-history").addEventListener("click", () => setHistoryOpen(app.classList.contains("history-collapsed"), true));
  $("close-history").addEventListener("click", () => setHistoryOpen(false, true));
  $("history-backdrop").addEventListener("click", () => setHistoryOpen(false, true));
  mobileHistory.addEventListener("change", () => setHistoryOpen(!mobileHistory.matches));
  setHistoryOpen(!mobileHistory.matches);
  $("close-planning").addEventListener("click", () => $("planning-panel").close());
  $("chat-message").addEventListener("input", resizeMessage);
  $("chat-message").addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing && !mobileHistory.matches) { event.preventDefault(); form.requestSubmit(); }
  });
  app.addEventListener("click", event => {
    if (event.target.closest("[data-attach]")) { $("assistant-tools").open = false; $("chat-files").click(); }
    const suggestion = event.target.closest("[data-prompt]");
    if (suggestion) {
      $("assistant-tools").open = false;
      const message = $("chat-message");
      message.value = suggestion.dataset.prompt;
      resizeMessage();
      message.focus();
      const placeholder = /\[[^\]]+\]/.exec(message.value);
      if (placeholder) message.setSelectionRange(placeholder.index, placeholder.index + placeholder[0].length);
    }
    if (event.target.closest("[data-open-planning]")) openPlanning();
  });
  document.addEventListener("click", event => { if (!event.target.closest("#assistant-tools")) $("assistant-tools").open = false; });
  document.addEventListener("keydown", event => {
    if (event.altKey && event.key.toLowerCase() === "n") { event.preventDefault(); $("new-conversation").click(); }
    if (event.key === "Escape") {
      if (mobileHistory.matches && !app.classList.contains("history-collapsed")) setHistoryOpen(false, true);
      if ($("assistant-tools").open) { $("assistant-tools").open = false; $("assistant-tools").querySelector("summary").focus(); }
    }
    if (event.key === "Tab" && mobileHistory.matches && !app.classList.contains("history-collapsed")) {
      const items = [...$("chat-history").querySelectorAll("button, input, a")].filter(el => !el.disabled && el.getClientRects().length);
      const first = items[0], last = items.at(-1);
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
    }
  });
  $("chat-messages").addEventListener("scroll", () => { const pane = $("chat-messages"); $("jump-to-latest").hidden = !pane.querySelector(".agent-message") || pane.scrollHeight - pane.scrollTop - pane.clientHeight < 90; }, { passive: true });
  $("jump-to-latest").addEventListener("click", () => { $("chat-messages").scrollTop = $("chat-messages").scrollHeight; $("jump-to-latest").hidden = true; });
  form.addEventListener("dragover", event => { if (event.dataTransfer.types.includes("Files")) { event.preventDefault(); form.classList.add("drag-over"); } });
  form.addEventListener("dragleave", event => { if (!form.contains(event.relatedTarget)) form.classList.remove("drag-over"); });
  form.addEventListener("drop", event => {
    if (!event.dataTransfer.files.length) return;
    event.preventDefault(); form.classList.remove("drag-over");
    const files = [...$("chat-files").files, ...event.dataTransfer.files];
    if (files.length > limits.files || files.some(f => !f.name.toLowerCase().endsWith(".pdf") || f.size > limits.file_mb * 1024 * 1024)) { status.textContent = `Envie até ${limits.files} PDFs, cada um com até ${limits.file_mb} MB.`; return; }
    const transfer = new DataTransfer(); files.forEach(file => transfer.items.add(file)); $("chat-files").files = transfer.files; renderFiles();
  });
  if (authenticated) {
    current = app.dataset.entry === "routine" ? null : stored();
    if (app.dataset.entry === "routine") {
      remember(null); history.replaceState(null, "", root);
      listConversations().then(() => send("routine_start", "Quero organizar minha rotina com a ELEVA.")).catch(error => { status.textContent = error.message; });
    } else listConversations().then(() => current ? loadHistory() : null).catch(error => { status.textContent = error.message; });
  }
});
