/**
 * API client for Gujarat Exam Practice Agent Backend
 */
const API = {
  async request(method, path, body = null, customHeaders = {}) {
    const url = `${CONFIG.API_BASE_URL}${path}`;
    const headers = { 'Content-Type': 'application/json', Accept: 'application/json', ...customHeaders };
    
    const token = Storage.getToken();
    if (token && !headers['Authorization']) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    const adminKey = Storage.getAdminKey();
    if (adminKey && !headers['X-Admin-Key']) {
      headers['X-Admin-Key'] = adminKey;
    }

    const options = {
      method,
      headers,
    };
    if (body) options.body = JSON.stringify(body);

    let response;
    try {
      response = await fetch(url, options);
    } catch (err) {
      throw new Error(`Cannot connect to backend at ${CONFIG.API_BASE_URL}. Make sure the server is running.`);
    }

    let json;
    try {
      json = await response.json();
    } catch {
      throw new Error(`Invalid response from server (${response.status})`);
    }

    if (!response.ok) {
      const detail = json.detail || json.message || json.error || `HTTP ${response.status}`;
      throw new Error(typeof detail === 'string' ? detail : JSON.stringify(detail));
    }

    if (json.success === false) {
      throw new Error(json.message || json.error || 'Request failed');
    }

    return json.data !== undefined ? json.data : json;
  },

  get(path) { return this.request('GET', path); },
  post(path, body) { return this.request('POST', path, body); },
  put(path, body) { return this.request('PUT', path, body); },

  /* ── System ── */
  health() { return this.get('/health'); },

  tokenUsage(sessionId) {
    const q = sessionId ? `?session_id=${encodeURIComponent(sessionId)}` : '';
    return this.get(`/api/v1/tokens/usage${q}`);
  },

  /* ── Blueprints ── */
  listBlueprints() { return this.get('/api/v1/blueprints'); },

  getBlueprint(examId) { return this.get(`/api/v1/blueprints/${examId}`); },

  getTopics(examId) { return this.get(`/api/v1/blueprints/${examId}/topics`); },

  /* ── Simulation ── */
  startSimulation(payload) {
    return this.post('/api/v1/exam/simulation/start', payload);
  },

  saveAnswer(payload) {
    return this.post('/api/v1/exam/simulation/save-answer', payload);
  },

  submitSimulation(payload) {
    return this.post('/api/v1/exam/simulation/submit', payload);
  },

  getReport(sessionId) {
    return this.get(`/api/v1/exam/simulation/${sessionId}/report`);
  },

  /* ── Practice ── */
  startPractice(payload) {
    return this.post('/api/v1/exam/practice/start', payload);
  },

  submitPracticeAnswer(payload) {
    return this.post('/api/v1/exam/practice/submit-answer', payload);
  },

  endPractice(payload) {
    return this.post('/api/v1/exam/practice/end', payload);
  },

  /* ── Custom Exam Builder ── */
  startCustomExam(payload) {
    return this.post('/api/v1/exam/custom/start', payload);
  },

  /* ── Candidate Auth & Profile ── */
  register(payload) {
    return this.post('/api/v1/auth/register', payload);
  },

  login(payload) {
    return this.post('/api/v1/auth/login', payload);
  },

  googleAuth(payload) {
    return this.post('/api/v1/auth/google', payload);
  },

  forgotPassword(payload) {
    return this.post('/api/v1/auth/forgot-password', payload);
  },

  resetPassword(payload) {
    return this.post('/api/v1/auth/reset-password', payload);
  },

  getMe() {
    return this.get('/api/v1/auth/me');
  },

  updateProfile(payload) {
    return this.put('/api/v1/user/profile', payload);
  },

  /* ── Candidate Analytics & Performance Dashboard ── */
  getDashboard(userId = null) {
    const q = userId ? `?user_id=${encodeURIComponent(userId)}` : '';
    return this.get(`/api/v1/user/dashboard${q}`);
  },

  getHistory(userId = null) {
    const q = userId ? `?user_id=${encodeURIComponent(userId)}` : '';
    return this.get(`/api/v1/user/history${q}`);
  },

  getSessionReview(sessionId) {
    return this.get(`/api/v1/user/review/${encodeURIComponent(sessionId)}`);
  },

  /* ── Admin Dashboard & Monitoring (Feature F13) ── */
  getAdminDashboard(customKey = null) {
    const headers = customKey ? { 'X-Admin-Key': customKey } : {};
    return this.request('GET', '/api/v1/admin/dashboard', null, headers);
  },

  getAdminExamAnalytics(customKey = null) {
    const headers = customKey ? { 'X-Admin-Key': customKey } : {};
    return this.request('GET', '/api/v1/admin/analytics/exams', null, headers);
  },

  getAdminTokenAnalytics(days = 30, customKey = null) {
    const headers = customKey ? { 'X-Admin-Key': customKey } : {};
    return this.request('GET', `/api/v1/admin/analytics/tokens?days=${encodeURIComponent(days)}`, null, headers);
  },

  getAdminCandidates(page = 1, limit = 20, search = '', customKey = null) {
    const headers = customKey ? { 'X-Admin-Key': customKey } : {};
    const q = new URLSearchParams({ page, limit });
    if (search && search.trim()) q.append('search', search.trim());
    return this.request('GET', `/api/v1/admin/candidates?${q.toString()}`, null, headers);
  },

  getAdminLiveSessions(limit = 25, customKey = null) {
    const headers = customKey ? { 'X-Admin-Key': customKey } : {};
    return this.request('GET', `/api/v1/admin/sessions/live?limit=${encodeURIComponent(limit)}`, null, headers);
  },

  /* ── Sarkari Safar Rank Climb (Gamification Engine) ── */
  startRankClimb(payload) {
    return this.post('/api/v1/rank-climb/start', payload);
  },

  submitRankClimbAnswer(payload) {
    return this.post('/api/v1/rank-climb/answer', payload);
  },

  getRankClimbSummary(sessionId) {
    return this.get(`/api/v1/rank-climb/summary/${encodeURIComponent(sessionId)}`);
  },

  getRankClimbProfile(userId = null) {
    const q = userId ? `?user_id=${encodeURIComponent(userId)}` : '';
    return this.get(`/api/v1/rank-climb/profile${q}`);
  },

  getRankClimbLeaderboard(limit = 25) {
    return this.get(`/api/v1/rank-climb/leaderboard?limit=${encodeURIComponent(limit)}`);
  },

  /* ── Check backend connectivity ── */
  async checkConnection() {
    try {
      const data = await this.health();
      return { online: true, data };
    } catch {
      return { online: false, data: null };
    }
  },
};
