document.addEventListener("alpine:init", () => {
  Alpine.data("appShell", () => ({
    mobileOpen: false, collapsed: false, profileOpen: false, small: window.matchMedia("(max-width: 800px)").matches,
    init() {
      try { this.collapsed = localStorage.getItem("studyagent:sidebar") === "collapsed"; } catch {}
      window.addEventListener("resize", () => { this.small = window.matchMedia("(max-width: 800px)").matches; if (!this.small) this.mobileOpen = false; });
    },
    toggleSidebar() {
      if (this.small) { this.mobileOpen = !this.mobileOpen; if (this.mobileOpen) this.$nextTick(() => document.querySelector("#sidebar a")?.focus()); }
      else { this.collapsed = !this.collapsed; try { localStorage.setItem("studyagent:sidebar", this.collapsed ? "collapsed" : "expanded"); } catch {} }
    },
    closeMenus() { const open = this.mobileOpen; this.mobileOpen = false; this.profileOpen = false; if (open) this.$nextTick(() => document.querySelector("[data-sidebar-toggle]")?.focus()); },
    trapMenu(event) {
      if (!this.small || !this.mobileOpen || event.key !== "Tab") return;
      const nodes = [...document.querySelectorAll("#sidebar a, #sidebar button")].filter(node => node.getClientRects().length);
      const first = nodes[0], last = nodes[nodes.length - 1];
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
    },
  }));
});
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-theme-choice]").forEach(input => {
    input.checked = input.value === window.StudyAgentTheme.get();
    input.addEventListener("change", () => window.StudyAgentTheme.set(input.value));
  });
  window.addEventListener("studyagent:theme", event => {
    document.querySelectorAll("[data-theme-choice]").forEach(input => { input.checked = input.value === event.detail; });
  });
  const saved = document.querySelector("[data-profile-theme-saved]");
  if (saved) window.StudyAgentTheme.set(saved.dataset.profileThemeSaved);
  document.querySelectorAll("[data-open-dialog]").forEach(button => button.addEventListener("click", () => {
    document.getElementById(button.dataset.openDialog)?.showModal();
  }));
  document.querySelectorAll("[data-close-dialog]").forEach(button => button.addEventListener("click", () => button.closest("dialog").close()));
  document.querySelectorAll("form[data-submit-once]").forEach(form => form.addEventListener("submit", () => {
    form.querySelectorAll('button[type="submit"]').forEach(button => { button.disabled = true; button.setAttribute("aria-busy", "true"); });
  }));
});
