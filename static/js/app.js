document.addEventListener("alpine:init", () => {
  Alpine.data("appShell", () => ({
    mobileOpen: false, collapsed: false, profileOpen: false, compact: document.body.matches('.assistant-page,.agenda-page'), small: innerWidth < 768, preference: null, manualCollapsed: null,
    init() {
      try { this.preference=localStorage.getItem('studyagent:sidebar'); } catch {}
      this.collapsed=this.compact || innerWidth<1440 || this.preference==='collapsed';
      document.body.classList.add('shell-ready');
      window.addEventListener('resize',()=>{this.small=innerWidth<768;this.mobileOpen=false;this.collapsed=innerWidth<1440 || (this.manualCollapsed ?? (this.compact || this.preference==='collapsed'));});
    },
    toggleSidebar() {
      if (innerWidth<1440) {this.mobileOpen=!this.mobileOpen;if(this.mobileOpen)this.$nextTick(()=>document.querySelector('#sidebar a')?.focus());}
      else {this.collapsed=!this.collapsed;this.manualCollapsed=this.collapsed;if(!this.compact){this.preference=this.collapsed?'collapsed':'expanded';try{localStorage.setItem('studyagent:sidebar',this.preference);}catch{}}}
    },
    closeMenus() { const open = this.mobileOpen; this.mobileOpen = false; this.profileOpen = false; if (open) this.$nextTick(() => document.querySelector("[data-sidebar-toggle]")?.focus()); },
    trapMenu(event) {
      if (!this.mobileOpen || event.key !== "Tab") return;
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
