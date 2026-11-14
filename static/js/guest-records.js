document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-guest-records]").forEach(section => {
    const module = section.dataset.guestRecords;
    if (!["academics", "study_plans"].includes(module)) return;
    const key = `studyagent:organizer:v1:${module}`;
    const dialog = section.querySelector("[data-guest-dialog]");
    const form = section.querySelector("[data-guest-form]");
    const status = section.querySelector("[data-guest-status]");
    const field = name => section.querySelector(`[data-guest-${name}]`);
    let records = [];
    try {
      const raw = localStorage.getItem(key);
      if (raw) {
        const data = JSON.parse(raw);
        if (data.version !== 1 || !Array.isArray(data.records) || data.records.length > 200) throw Error();
        records = data.records.filter(record => typeof record.id === "string" && typeof record.title === "string" && record.title.length <= 160 && typeof record.detail === "string" && record.detail.length <= 3000);
      }
    } catch { status.textContent = "Não foi possível recuperar os rascunhos. Salvar um novo poderá substituir dados inválidos."; }
    function save(next) {
      try { localStorage.setItem(key, JSON.stringify({ version: 1, records: next })); records = next; render(); status.textContent = "Salvo apenas neste navegador. Nenhum dado foi enviado ao servidor."; return true; }
      catch { status.textContent = "Não foi possível salvar. O armazenamento está bloqueado ou cheio."; return false; }
    }
    function open(record) {
      form.reset(); field("id").value = record?.id || "";
      for (const name of ["title", "detail", "date", "progress"]) if (field(name)) field(name).value = record?.[name] ?? (name === "progress" ? 0 : "");
      dialog.showModal();
    }
    function render() {
      const list = field("list"); list.replaceChildren();
      if (!records.length) { const text = document.createElement("p"); text.className = "small muted py-8"; text.textContent = "Nenhum rascunho ainda. Comece com uma ideia simples."; list.append(text); }
      for (const record of records) {
        const row = document.createElement("div"); row.className = "record-row";
        const info = document.createElement("div");
        const title = document.createElement("h3"); title.className = "record-title"; title.textContent = record.title;
        const detail = document.createElement("p"); detail.className = "record-meta"; detail.textContent = record.detail;
        info.append(title, detail);
        if (record.date) { const date = document.createElement("p"); date.className = "record-meta"; date.textContent = `Referência: ${record.date}`; info.append(date); }
        if (module === "study_plans") { const progress = document.createElement("progress"); progress.className = "progress mt-3"; progress.max = 100; progress.value = Math.max(0, Math.min(100, Number(record.progress) || 0)); progress.setAttribute("aria-label", `Progresso de ${record.title}`); info.append(progress); }
        const actions = document.createElement("div"); actions.className = "actions";
        const edit = document.createElement("button"); edit.className = "btn btn-secondary btn-small"; edit.textContent = "Editar"; edit.addEventListener("click", () => open(record));
        const remove = document.createElement("button"); remove.className = "btn btn-ghost btn-small"; remove.textContent = "Apagar"; remove.addEventListener("click", () => { if (confirm("Apagar este rascunho do navegador?")) save(records.filter(item => item.id !== record.id)); });
        actions.append(edit, remove); row.append(info, actions); list.append(row);
      }
    }
    field("new").addEventListener("click", () => open());
    form.addEventListener("submit", event => {
      event.preventDefault(); if (!form.reportValidity()) return;
      const id = field("id").value || crypto.randomUUID();
      const record = { id, title: field("title").value.trim(), detail: field("detail").value.trim(), date: field("date").value, progress: Number(field("progress")?.value || 0) };
      if (!record.title) return;
      if (!records.some(item => item.id === id) && records.length >= 200) { status.textContent = "Limite de 200 rascunhos atingido."; return; }
      if (save([...records.filter(item => item.id !== id), record])) dialog.close();
    });
    render();
  });
});
