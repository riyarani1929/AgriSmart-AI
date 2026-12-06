/**
 * Firebase Web Auth integration helper.
 * Loads Firebase Web SDK config safely from backend /api/config/public (never hardcoded in JS).
 * Automatically falls back to transparent Backend Demo Mode when Firebase is not configured.
 */
window.AgriFirebase = {
  enabled: false,
  initialized: false,
  databaseMode: "demo",
  auth: null,

  async init() {
    if (this.initialized) return this;
    this.initialized = true;
    try {
      const resp = await fetch("/api/config/public");
      if (!resp.ok) return this;
      const data = await resp.json();
      this.databaseMode = data.database_mode || "demo";

      if (data.firebase_web_enabled && data.firebase_config && window.firebase) {
        if (!window.firebase.apps.length) {
          window.firebase.initializeApp(data.firebase_config);
        }
        this.auth = window.firebase.auth();
        this.enabled = true;
      }
    } catch (err) {
      console.warn("Firebase public config check fell back to Demo Mode:", err);
    }
    return this;
  },

  async signInWithEmailPassword(email, password) {
    await this.init();
    if (!this.enabled || !this.auth) return null;
    const cred = await this.auth.signInWithEmailAndPassword(email, password);
    return await cred.user.getIdToken();
  },

  async signOut() {
    if (this.enabled && this.auth) {
      try {
        await this.auth.signOut();
      } catch (_) {}
    }
  },
};
