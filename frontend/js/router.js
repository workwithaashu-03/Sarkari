/**
 * Hash-based SPA router
 */
const Router = {
  routes: {},
  currentCleanup: null,
  leaveGuard: null,
  currentHash: window.location.hash || '#/',
  _restoringHash: false,

  setLeaveGuard(fn) {
    this.leaveGuard = fn;
  },

  clearLeaveGuard() {
    this.leaveGuard = null;
  },

  register(path, handler) {
    this.routes[path] = handler;
  },

  navigate(path) {
    window.location.hash = path;
  },

  getPath() {
    const hash = window.location.hash.slice(1) || '/';
    return hash.split('?')[0];
  },

  getParams() {
    const hash = window.location.hash.slice(1);
    const queryStr = hash.includes('?') ? hash.split('?')[1] : '';
    const params = {};
    if (queryStr) {
      new URLSearchParams(queryStr).forEach((v, k) => { params[k] = v; });
    }
    return params;
  },

  matchRoute(path) {
    for (const [pattern, handler] of Object.entries(this.routes)) {
      const patternParts = pattern.split('/');
      const pathParts = path.split('/');

      if (patternParts.length !== pathParts.length) continue;

      const params = {};
      let matched = true;

      for (let i = 0; i < patternParts.length; i++) {
        if (patternParts[i].startsWith(':')) {
          params[patternParts[i].slice(1)] = decodeURIComponent(pathParts[i]);
        } else if (patternParts[i] !== pathParts[i]) {
          matched = false;
          break;
        }
      }

      if (matched) return { handler, params };
    }
    return null;
  },

  isProtectedRoute(path) {
    // Public routes or dedicated auth routes (browsing syllabus, home, guide, auth, admin portal)
    if (path === '/' || path === '/how-to-use' || path === '/login' || path === '/register' || path === '/forgot-password' || path === '/admin') {
      return false;
    }
    // Exam overview / syllabus browsing is public
    if (/^\/exam\/[^\/]+$/.test(path)) {
      return false;
    }
    // All tests, simulations, practice drills, custom builder, dashboard, history require candidate login!
    return true;
  },

  async render() {
    if (this._restoringHash) {
      this._restoringHash = false;
      return;
    }

    const nextHash = window.location.hash || '#/';
    if (this.leaveGuard && nextHash !== this.currentHash) {
      const allowLeave = await this.leaveGuard(nextHash);
      if (!allowLeave) {
        this._restoringHash = true;
        window.location.hash = this.currentHash;
        return;
      }
      this.leaveGuard = null;
    }
    this.currentHash = nextHash;

    const path = this.getPath();

    // Enforce candidate login on protected routes
    if (this.isProtectedRoute(path) && !Storage.isLoggedIn()) {
      sessionStorage.setItem('gepa_redirect_after_login', path);
      Utils.toast('🔒 Sign-In Required: Please sign in to start exams, practice drills, and track your progress.', 'warning');
      this.navigate('/login');
      return;
    }

    const match = this.matchRoute(path);

    if (this.currentCleanup) {
      this.currentCleanup();
      this.currentCleanup = null;
    }

    const outlet = document.getElementById('app-outlet');
    if (!outlet) return;

    outlet.innerHTML = '<div class="container page-wrapper"><div class="spinner" style="margin: 4rem auto"></div></div>';

    if (match) {
      try {
        const cleanup = await match.handler(outlet, match.params, this.getParams());
        if (typeof cleanup === 'function') this.currentCleanup = cleanup;
      } catch (err) {
        outlet.innerHTML = `
          <div class="container page-wrapper">
            <div class="empty-state">
              <div class="empty-icon">⚠️</div>
              <h2 class="empty-title">Something went wrong</h2>
              <p class="empty-desc">${Utils.escapeHtml(err.message)}</p>
              <button class="btn btn-primary" onclick="Router.navigate('/')">Go Home</button>
            </div>
          </div>`;
        console.error(err);
      }
    } else {
      outlet.innerHTML = `
        <div class="container page-wrapper">
          <div class="empty-state">
            <div class="empty-icon">🔍</div>
            <h2 class="empty-title">Page Not Found</h2>
            <p class="empty-desc">The page you're looking for doesn't exist.</p>
            <button class="btn btn-primary" onclick="Router.navigate('/')">Go Home</button>
          </div>
        </div>`;
    }

    window.scrollTo(0, 0);
  },

  init() {
    window.addEventListener('hashchange', () => this.render());
    this.render();
  },
};
