/**
 * LocalStorage persistence layer
 */
const Storage = {
  KEYS: {
    USER_ID: 'gepa_user_id',
    AUTH_TOKEN: 'gepa_auth_token',
    USER_PROFILE: 'gepa_user_profile',
    THEME: 'gepa_theme',
    SIM_SESSION: 'gepa_sim_session',
    PRAC_SESSION: 'gepa_prac_session',
    ADMIN_KEY: 'gepa_admin_key',
  },

  get(key, fallback = null) {
    try {
      const raw = localStorage.getItem(key);
      if (raw === null) return fallback;
      return JSON.parse(raw);
    } catch {
      return fallback;
    }
  },

  set(key, value) {
    localStorage.setItem(key, JSON.stringify(value));
  },

  remove(key) {
    localStorage.removeItem(key);
  },

  /* ── Admin Key Management ── */
  getAdminKey() {
    return localStorage.getItem(this.KEYS.ADMIN_KEY) || sessionStorage.getItem(this.KEYS.ADMIN_KEY) || null;
  },

  setAdminKey(key, persist = true) {
    if (key) {
      if (persist) localStorage.setItem(this.KEYS.ADMIN_KEY, key.trim());
      else sessionStorage.setItem(this.KEYS.ADMIN_KEY, key.trim());
    } else {
      localStorage.removeItem(this.KEYS.ADMIN_KEY);
      sessionStorage.removeItem(this.KEYS.ADMIN_KEY);
    }
  },

  clearAdminKey() {
    localStorage.removeItem(this.KEYS.ADMIN_KEY);
    sessionStorage.removeItem(this.KEYS.ADMIN_KEY);
  },

  /* ── Auth & User Session ── */
  getToken() {
    return localStorage.getItem(this.KEYS.AUTH_TOKEN) || null;
  },

  setToken(token) {
    if (token) localStorage.setItem(this.KEYS.AUTH_TOKEN, token);
    else localStorage.removeItem(this.KEYS.AUTH_TOKEN);
  },

  getUser() {
    return this.get(this.KEYS.USER_PROFILE);
  },

  setUser(user) {
    this.set(this.KEYS.USER_PROFILE, user);
    if (user && user.user_id) {
      localStorage.setItem(this.KEYS.USER_ID, user.user_id);
    }
  },

  isLoggedIn() {
    return !!(this.getToken() && this.getUser());
  },

  logout() {
    this.remove(this.KEYS.AUTH_TOKEN);
    this.remove(this.KEYS.USER_PROFILE);
    this.clearSimSession();
    this.clearPracSession();
    localStorage.removeItem(this.KEYS.USER_ID);
    localStorage.removeItem('gepa_chrome_google_account');

    // Flush all session-scoped test report cards, question states, and temporary redirects
    try {
      sessionStorage.clear();
    } catch {
      // Ignore if sessionStorage access is restricted
    }
  },

  getUserId() {
    const user = this.getUser();
    if (user && user.user_id) return user.user_id;

    let id = localStorage.getItem(this.KEYS.USER_ID);
    if (!id) {
      id = 'user_' + crypto.randomUUID().slice(0, 12);
      localStorage.setItem(this.KEYS.USER_ID, id);
    }
    return id;
  },

  getTheme() {
    return localStorage.getItem(this.KEYS.THEME) || 'light';
  },

  setTheme(theme) {
    localStorage.setItem(this.KEYS.THEME, theme);
    document.documentElement.setAttribute('data-theme', theme);
  },

  saveSimSession(data) {
    this.set(this.KEYS.SIM_SESSION, data);
  },

  getSimSession() {
    return this.get(this.KEYS.SIM_SESSION);
  },

  clearSimSession() {
    this.remove(this.KEYS.SIM_SESSION);
  },

  savePracSession(data) {
    this.set(this.KEYS.PRAC_SESSION, data);
  },

  getPracSession() {
    return this.get(this.KEYS.PRAC_SESSION);
  },

  clearPracSession() {
    this.remove(this.KEYS.PRAC_SESSION);
  },
};
