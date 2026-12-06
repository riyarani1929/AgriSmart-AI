/**
 * Shared application shell, session state, API helper, and UI utilities.
 */
window.AgriApp = {
  getFarmerId() {
    return localStorage.getItem("agrismart_farmer_id") || "demo_farmer";
  },

  getProfile() {
    try {
      const raw = localStorage.getItem("agrismart_profile");
      return raw ? JSON.parse(raw) : null;
    } catch (_) {
      return null;
    }
  },

  setSession(farmerId, profile) {
    localStorage.setItem("agrismart_farmer_id", farmerId);
    if (profile) {
      localStorage.setItem("agrismart_profile", JSON.stringify(profile));
      if (profile.preferred_language && window.setCurrentLang) {
        window.setCurrentLang(profile.preferred_language);
      }
    }
  },

  clearSession() {
    localStorage.removeItem("agrismart_farmer_id");
    localStorage.removeItem("agrismart_profile");
  },

  toast(message, isError = false) {
    let container = document.querySelector(".toast-container");
    if (!container) {
      container = document.createElement("div");
      container.className = "toast-container";
      document.body.appendChild(container);
    }
    const el = document.createElement("div");
    el.className = `toast ${isError ? "error" : ""}`;
    el.textContent = message;
    container.appendChild(el);
    setTimeout(() => {
      el.remove();
    }, 4200);
  },

  async apiFetch(url, options = {}) {
    const resp = await fetch(url, options);
    let data = {};
    try {
      data = await resp.json();
    } catch (_) {
      data = {};
    }
    if (!resp.ok || data.success === false) {
      throw new Error(data.error || `Request failed (${resp.status})`);
    }
    return data;
  },

  renderModeBadge(el, isDemo, demoLabel = "DEMO MODE", liveLabel = "LIVE CONNECTED") {
    if (!el) return;
    el.className = `badge ${isDemo ? "badge-demo" : "badge-live"}`;
    el.textContent = isDemo ? demoLabel : liveLabel;
  },

  showConfirmModal(message) {
    return new Promise((resolve) => {
      let backdrop = document.getElementById("agriConfirmBackdrop");
      if (!backdrop) {
        backdrop = document.createElement("div");
        backdrop.id = "agriConfirmBackdrop";
        backdrop.className = "modal-backdrop";
        backdrop.innerHTML = `
          <div class="modal-card" style="max-width:420px;">
            <div class="card-header">
              <h3 class="card-title">Confirm Action</h3>
              <button type="button" id="agriConfirmClose" class="btn btn-ghost btn-sm" aria-label="Close">✕</button>
            </div>
            <p id="agriConfirmMsg" style="margin:0 0 18px;color:var(--text);"></p>
            <div style="display:flex;justify-content:flex-end;gap:10px;">
              <button type="button" id="agriConfirmCancel" class="btn btn-ghost">Cancel</button>
              <button type="button" id="agriConfirmOk" class="btn btn-danger-outline" style="background:var(--danger);color:#fff;border-color:var(--danger);">Yes, Delete</button>
            </div>
          </div>`;
        document.body.appendChild(backdrop);
      }

      document.getElementById("agriConfirmMsg").textContent = message;
      backdrop.classList.add("open");

      const closeBtn = document.getElementById("agriConfirmClose");
      const cancelBtn = document.getElementById("agriConfirmCancel");
      const okBtn = document.getElementById("agriConfirmOk");

      const cleanup = (result) => {
        backdrop.classList.remove("open");
        closeBtn.onclick = null;
        cancelBtn.onclick = null;
        okBtn.onclick = null;
        backdrop.onclick = null;
        resolve(result);
      };

      closeBtn.onclick = () => cleanup(false);
      cancelBtn.onclick = () => cleanup(false);
      okBtn.onclick = () => cleanup(true);
      backdrop.onclick = (e) => {
        if (e.target === backdrop) cleanup(false);
      };
    });
  },

  async confirmAndDelete(url, confirmMessage, onSuccess) {
    if (confirmMessage) {
      const confirmed = await this.showConfirmModal(confirmMessage);
      if (!confirmed) return false;
    }
    try {
      const res = await this.apiFetch(url, { method: "DELETE" });
      this.toast(res.message || "Deleted successfully.");
      if (typeof onSuccess === "function") {
        await onSuccess(res);
      }
      return true;
    } catch (err) {
      this.toast(err.message, true);
      return false;
    }
  },

  initAppShell(activePage) {
    if (window.populateLanguageSelects) {
      window.populateLanguageSelects();
    }
    // Language switcher sync
    const currentLang = window.getCurrentLang();
    document.querySelectorAll(".lang-select").forEach((sel) => {
      sel.value = currentLang;
      sel.addEventListener("change", async (e) => {
        const nextLang = e.target.value;
        window.setCurrentLang(nextLang);
        window.dispatchEvent(new CustomEvent("agrismart:langchange", { detail: { lang: nextLang } }));
        try {
          await this.apiFetch("/api/farmer-profile", {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              farmer_id: this.getFarmerId(),
              preferred_language: nextLang,
            }),
          });
        } catch (_) {}
      });
    });

    if (window.applyTranslations) {
      window.applyTranslations(currentLang);
    }

    // Active sidebar link
    document.querySelectorAll(".sidebar-link").forEach((link) => {
      if (link.dataset.page === activePage) {
        link.classList.add("active");
      }
    });

    // Mobile drawer toggle
    const sidebar = document.querySelector(".sidebar");
    const overlay = document.querySelector(".sidebar-overlay");
    const menuBtn = document.querySelector(".mobile-menu-btn");
    if (menuBtn && sidebar && overlay) {
      const toggle = () => {
        sidebar.classList.toggle("open");
        overlay.classList.toggle("open");
      };
      menuBtn.addEventListener("click", toggle);
      overlay.addEventListener("click", toggle);
    }

    // Logout button
    const logoutBtn = document.getElementById("logoutBtn");
    if (logoutBtn) {
      logoutBtn.addEventListener("click", async () => {
        try {
          await fetch("/api/logout", { method: "POST" });
          if (window.AgriFirebase) await window.AgriFirebase.signOut();
        } catch (_) {}
        this.clearSession();
        window.location.href = "/index.html";
      });
    }

    // Initialize Firebase config if enabled
    if (window.AgriFirebase) {
      window.AgriFirebase.init().catch(() => {});
    }
  },
};
