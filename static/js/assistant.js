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
  let current = null, timer = null, sending = false, lastRequest = null;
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
    const response = await fetch(url, { credentials: "same-origin", ...options });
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
      for (const [field,label,min,max,defaultValue] of [["difficulty","Dificuldade",1,5,3],["relevance","Relevância",1,5,3],["prior","Conhecimento prévio",0,5,0],["concepts","Conceitos estimados",1,100,3],["exercises","Exercícios",0,100,0]]) {
        const wrapper = node("label", label); const input = node("input"); input.type="number"; input.min=min; input.max=max; input.value=old[field] ?? defaultValue; input.dataset.field=field;
        input.addEventListener("change",()=>{ topicFacts[name]={...topicFacts[name],name,[field]:Number(input.value)}; });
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
  function renderMessage(message, proposalStatuses) {
    const card = node("article", undefined, `agent-message agent-${message.role}`);
    card.append(node("strong", message.role === "user" ? "Você" : "ELEVA"), node("p", message.text));
    const payload = message.payload || {};
    for (const doc of message.documents || []) {
      const link = node("a", `${doc.name} · ${documentState(doc.status)}`, "small"); link.href = `${root}documentos/${doc.id}/`; card.append(link);
      if (doc.status === "processing" || doc.status === "queued") {
        const progress=node("progress"); progress.max=100; progress.value=doc.progress || 0; progress.setAttribute("aria-label",`Processamento de ${doc.name}`); card.append(progress,node("p",`${documentPhase(doc.phase)} · ${doc.progress || 0}%`,"small muted"));
      }
    }
    for (const doc of payload.documents || []) {
      card.append(node("p", `${doc.name}: ${doc.pages} páginas · ${documentState(doc.status)}. ${doc.warning || ""}`, "small muted"));
      if (doc.analysis?.headings?.length) {
        const details = node("details"); details.append(node("summary", "Tópicos candidatos do material"));
        doc.analysis.headings.forEach(heading => details.append(button(heading, () => {
          const existing = $("plan-topics").value.trim(); $("plan-topics").value = existing ? `${existing}\n${heading}` : heading;
          $("planning-details").open = true;
        }))); card.append(details);
      }
      if (doc.analysis?.topic_groups?.length) {
        const details=node("details"); details.append(node("summary","Assuntos relacionados e redundâncias"));
        for (const group of doc.analysis.topic_groups) details.append(node("p",`${group.topic} · páginas ${group.pages.join(", ")} · ${group.similar_chunks} trechos relacionados`,"small")); card.append(details);
      }
      if (doc.analysis?.possible_dependencies?.length) {
        const details=node("details"); details.append(node("summary","Possíveis pré-requisitos — confira antes de usar"));
        for (const dep of doc.analysis.possible_dependencies) details.append(node("p",`Página ${dep.page}: ${dep.candidate}`,"small")); card.append(details);
      }
    }
    if (payload.kind === "questions") {
      const actions = node("div", undefined, "actions mt-3");
      const profile = node("a", "Completar meu cadastro", "btn btn-secondary"); profile.href = app.dataset.profile;
      actions.append(profile, button("Responder agora pelo chat", () => { populate(payload.facts || {}); $("planning-details").open = true; $("plan-objective").focus(); }),
        button("Continuar sem completar o cadastro", () => { status.textContent = "Você pode informar o essencial nesta conversa ou receber orientações gerais."; $("planning-details").open = true; }),
        button("Orientações gerais", () => send("general", "Quero orientações gerais de estudo.")));
      card.append(actions);
    }
    if (payload.kind === "fact_suggestions") {
      card.append(node("p",`Objetivo: ${payload.facts.objective || "não informado"}; prazo: ${payload.facts.deadline || "não informado"}; conteúdos: ${(payload.facts.topics || []).map(t=>t.name).join(", ") || "não informados"}.`));
      card.append(button("Revisar informações interpretadas",()=>{populate(payload.facts);$("planning-details").open=true;$("plan-objective").focus();}));
    }
    for (const source of payload.sources || []) {
      const details = node("details"); details.append(node("summary", `${source.kind === "science" ? "Evidência revisada" : "Material enviado"}: ${source.source}, página ${source.page}`), node("p", source.text, "small"),node("p",source.retrieval === "semantic_local" ? "Recuperação semântica local" : "Recuperação lexical local","small muted")); card.append(details);
    }
    if (payload.kind === "proposal") {
      const proposal = payload.proposal;
      const state = proposalStatuses[payload.proposal_id] || payload.status;
      card.dataset.proposalStatus = state;
      card.append(node("h3", payload.objective), node("p", `${proposal.facts.start_date || "Hoje"} até ${proposal.facts.deadline} · ${proposal.sessions.length} itens na agenda · ${proposal.scheduled_minutes} min de estudo/revisão / ${proposal.estimated_minutes} min estimados · ${proposal.available_minutes} min disponíveis`));
      proposal.warnings.forEach(warning => card.append(node("p", warning, "small muted")));
      for (const adaptation of proposal.scientific_adaptations || []) {
        card.append(node("p", `${adaptation.name} · ${adaptation.support_label}: ${adaptation.message}`, "small"));
        for (const reference of adaptation.references || []) card.append(node("p", `${adaptation.id} · ${reference.citation}`, "small muted"));
      }
      for (const topic of proposal.topics) if (topic.material_signals) {
        const signal = topic.material_signals;
        card.append(node("p", `${topic.name}: ${signal.matched_chunks} trechos relacionados, ${signal.words} palavras e ${signal.exercise_signals} sinais de exercícios. Estimativa local experimental baseada no material.`, "small muted"));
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
      for (const reference of proposal.references || []) card.append(node("p", `${reference.rule} v${reference.version}: ${reference.citation}${reference.page ? `, p. ${reference.page}` : ""}`, "small muted"));
      if (state === "pending") {
        const actions = node("div", undefined, "actions mt-3");
        const confirm = button("Revisar confirmação", () => {
          const panel = node("div", undefined, "agent-confirm mt-3");
          panel.append(node("p", proposal.replaces ? "Confirma a substituição das sessões futuras deste plano?" : "Confirma adicionar estas sessões ao calendário?"));
          const yes = button("Confirmar e adicionar ao calendário", () => act(payload.proposal_id, "confirm", yes));
          panel.append(yes, button("Voltar", () => panel.remove())); card.append(panel);
        });
        confirm.disabled = !proposal.sessions.length;
        const cancel = button("Cancelar proposta", () => act(payload.proposal_id, "cancel", cancel));
        actions.append(confirm, button("Editar plano ou horários", () => { populate(proposal.facts); $("planning-details").open = true; $("plan-objective").focus(); }), cancel); card.append(actions);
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
    $("chat-messages").replaceChildren(...data.messages.map(m => renderMessage(m, data.proposals)));
    $("chat-messages").scrollTop = $("chat-messages").scrollHeight;
    sending = data.pending.length > 0; $("assistant-send").disabled = sending;
    if (sending) {
      status.textContent = "Processando materiais… Se a espera persistir, o administrador precisa verificar o processamento de documentos.";
      timer = setTimeout(() => loadHistory().catch(error => { status.textContent = error.message; }), 2500);
    }
  }
  async function listConversations() {
    const data = await api(`${root}historico/`); limits = data.limits; $("files-limit").textContent = limits.files;
    $("conversation-list").replaceChildren(...data.conversations.map(c => button(c.title, async () => {
      current = c.id; remember(current); populate(); try { await loadHistory(); } catch (error) { status.textContent = error.message; }
    })));
  }
  async function send(action = "", message = null) {
    if (!authenticated) { location.assign(`/contas/login/?next=${encodeURIComponent(root)}`); return; }
    if (sending) return;
    if ($("chat-files").files.length > limits.files || [...$("chat-files").files].some(f => f.size > limits.file_mb * 1024 * 1024 || !f.name.toLowerCase().endsWith(".pdf"))) {
      status.textContent = `Envie até ${limits.files} PDFs por mensagem, cada um com até ${limits.file_mb} MB.`; return;
    }
    const data = new FormData(form);
    if (message !== null) data.set("message", message);
    if (!data.get("message").trim() && !$("chat-files").files.length) return;
    if (current) data.set("conversation_id", current);
    data.set("action", action);
    data.set("facts", JSON.stringify(action === "planning" || action === "replan" ? readFacts() : {}));
    // Retain idempotency key only for a retry of the exact same request.
    const signature = JSON.stringify([current, data.get("message"), action, data.get("facts"), [...$("chat-files").files].map(f => [f.name, f.size, f.lastModified])]);
    if (!lastRequest || lastRequest.signature !== signature) lastRequest = { signature, key: crypto.randomUUID() };
    data.set("request_key", lastRequest.key);
    sending = true; $("assistant-send").disabled = true; status.textContent = "Enviando…";
    try {
      const response = await api(form.action, { method: "POST", body: data }); current = response.conversation_id; remember(current);
      $("chat-message").value = ""; $("chat-files").value = ""; $("selected-files").textContent = ""; lastRequest = null;
      status.textContent = "Mensagem recebida."; await listConversations(); await loadHistory();
    } catch (error) { status.textContent = error.message; sending = false; $("assistant-send").disabled = false; }
  }
  form.addEventListener("submit", event => { event.preventDefault(); send(); });
  $("generate-plan").addEventListener("click", () => send("planning", "Preparar um planejamento de estudos com os dados informados."));
  $("replan").addEventListener("click", () => send("replan", "Replanejar as sessões futuras não concluídas do plano."));
  $("add-window").addEventListener("click", () => availabilityRow());
  $("refresh-topic-settings").addEventListener("click",topicSettings);
  $("plan-topics").addEventListener("change",topicSettings);
  $("chat-files").addEventListener("change", () => { $("selected-files").textContent = [...$("chat-files").files].map(f => f.name).join(", "); });
  $("new-conversation").addEventListener("click", () => { clearTimeout(timer); current = null; remember(null); sending = false; lastRequest = null; $("assistant-send").disabled = false; populate(); $("chat-messages").replaceChildren(node("p", "Nova conversa. Qual é seu objetivo?")); status.textContent = ""; });
  if (authenticated) {
    current = stored();
    listConversations().then(() => current ? loadHistory() : null).catch(error => { status.textContent = error.message; });
  }
});
