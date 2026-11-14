document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("assistant-form");
  if (!form) return;
  form.addEventListener("submit", async event => {
    event.preventDefault();
    const button = document.getElementById("assistant-send");
    const status = document.getElementById("assistant-status");
    button.disabled = true; button.setAttribute("aria-busy", "true");
    status.textContent = "Verificando disponibilidade…";
    try {
      // The typed text is deliberately not included: no chat storage or LLM exists.
      const response = await fetch(form.action, { method: "POST", body: new FormData(form), credentials: "same-origin" });
      if (response.redirected) { window.location.assign(response.url); return; }
      if (response.status === 501) status.textContent = "O assistente ainda está em preparação. Nenhuma mensagem foi enviada ou salva.";
      else status.textContent = "Não foi possível iniciar a conversa. Atualize a página e tente novamente.";
    } catch { status.textContent = "Não foi possível conectar. Verifique sua conexão e tente novamente."; }
    finally { button.disabled = false; button.removeAttribute("aria-busy"); }
  });
});
