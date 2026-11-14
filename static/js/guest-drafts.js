/* Browser-only drafts. Never send or automatically attach them to an account. */
(() => {
  "use strict";
  const modules = new Set(["calendar", "academics", "study_plans"]);
  document.querySelectorAll("[data-local-draft]").forEach((section) => {
    const module = section.dataset.localDraft;
    if (!modules.has(module)) return;
    const key = `studyagent:guest:v1:${module}`;
    const form = section.querySelector("[data-draft-form]");
    const notes = section.querySelector("[data-draft-notes]");
    const status = section.querySelector("[data-draft-status]");
    const save = section.querySelector("[data-draft-save]");
    const clear = section.querySelector("[data-draft-clear]");
    // Prevent a form fallback from placing notes in a URL or server request.
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      try {
        localStorage.setItem(key, JSON.stringify({
          version: 1, module, notes: notes.value.slice(0, 10000),
          updated_at: new Date().toISOString(),
        }));
        status.textContent = "Rascunho salvo somente neste navegador.";
      } catch {
        status.textContent = "Não foi possível salvar. O armazenamento pode estar bloqueado ou cheio. Copie suas anotações antes de sair.";
      }
    });
    clear.addEventListener("click", () => {
      if (!window.confirm("Apagar o rascunho deste navegador?")) return;
      try {
        localStorage.removeItem(key);
        notes.value = "";
        status.textContent = "Rascunho apagado.";
      } catch {
        status.textContent = "Não foi possível apagar o rascunho neste navegador.";
      }
    });
    try {
      const raw = localStorage.getItem(key);
      if (raw) {
        const draft = JSON.parse(raw);
        if (draft.version !== 1 || draft.module !== module || typeof draft.notes !== "string" || draft.notes.length > 10000) {
          throw new Error("Invalid draft");
        }
        notes.value = draft.notes;
        status.textContent = "Rascunho recuperado deste navegador.";
      }
    } catch {
      status.textContent = "Não foi possível recuperar o rascunho. Novas anotações podem substituir um rascunho anterior ao salvar.";
    }
    notes.disabled = false;
    save.disabled = false;
    clear.disabled = false;
  });
})();
