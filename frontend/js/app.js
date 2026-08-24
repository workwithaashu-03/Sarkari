/**
 * Main application bootstrap — SarkariAI
 */
const App = {
  async init() {
    document.title = 'SarkariAI — Gujarat Sarkari Exam Practice';
    Storage.setTheme(Storage.getTheme());
    this.renderHeader();
    this.renderBottomNav();
    this.registerRoutes();
    Router.init();
    this.checkBackendStatus();

    window.addEventListener('hashchange', () => this.updateBottomNav());
  },

  renderHeader() {
    const header = document.getElementById('app-header');
    if (!header) return;

    const user = Storage.getUser();
    const isLoggedIn = Storage.isLoggedIn();
    const candidateInitial = user?.name ? user.name.charAt(0).toUpperCase() : 'C';

    header.innerHTML = `
      <div class="container header-inner">
        <div class="logo" id="logo-home" role="button" tabindex="0" aria-label="Go to home">
          <img src="logo.svg" alt="SarkariAI" class="logo-img" width="36" height="36" onerror="this.style.display='none';this.nextElementSibling.style.display='flex'">
          <div class="logo-icon logo-icon-fallback" style="display:none;">S</div>
          <span class="logo-wordmark">${CONFIG.APP_NAME}</span>
        </div>

        <!-- Desktop Navigation Items -->
        <div class="header-actions">
          <div class="desktop-nav-items" style="display: flex; align-items: center; gap: var(--space-2);">
            <button class="btn btn-sm btn-ghost" id="nav-how-to-use-btn" title="How to Use SarkariAI Guide" style="font-weight: 600;">
              📖 Guide
            </button>
            <button class="btn btn-sm" id="nav-rank-climb-btn" style="box-shadow: var(--shadow-sm); font-weight: 700; background: linear-gradient(135deg, #e7a63c, #d97706); border-color: #e7a63c; color: #172341;">
              🏆 Rank Climb
            </button>
            <button class="btn btn-sm btn-accent" id="nav-custom-builder-btn" style="box-shadow: var(--shadow-sm);">
              ✨ Create Custom Exam
            </button>

            ${isLoggedIn ? `
              <button class="btn btn-sm btn-secondary" id="nav-dashboard-btn" style="font-weight: 700;">
                📊 Dashboard
              </button>
              <button class="btn btn-sm btn-ghost" id="nav-profile-btn" title="Candidate Profile & Settings">
                👤 Profile
              </button>
              <button class="btn btn-sm btn-ghost" id="nav-history-btn" title="View Test History">
                📋 History
              </button>
              <button class="btn btn-sm btn-ghost" id="nav-admin-btn" title="Admin Telemetry & Health" style="opacity: 0.85;">
                🛡️ Admin
              </button>
              <button class="btn btn-sm btn-ghost" id="nav-logout-btn" title="Sign Out (${Utils.escapeHtml(user.name)})" style="color: var(--color-danger);">
                🚪
              </button>
            ` : `
              <button class="btn btn-sm btn-primary" id="nav-login-btn">
                🔑 Sign In
              </button>
              <button class="btn btn-sm btn-ghost" id="nav-admin-btn" title="Admin Portal" style="opacity: 0.85;">
                🛡️ Admin
              </button>
            `}
          </div>

          <span class="status-badge" id="backend-status">
            <span class="status-dot" id="status-dot"></span>
            <span id="status-text">Checking...</span>
          </span>

          <button class="btn btn-ghost btn-icon" id="theme-toggle" aria-label="Toggle dark mode" title="Toggle theme">
            🌙
          </button>

          <!-- Mobile Hamburger Toggle Button -->
          <button class="mobile-nav-toggle" id="mobile-nav-toggle" aria-label="Open Navigation Menu" title="Open Menu">
            ☰
          </button>
        </div>
      </div>

      <!-- Mobile Navigation Slide-Out Drawer Backdrop -->
      <div class="mobile-drawer-backdrop" id="mobile-drawer-backdrop">
        <div class="mobile-drawer" id="mobile-drawer">
          <div class="mobile-drawer-header">
            <div class="logo" id="drawer-logo-home" role="button" tabindex="0">
              <img src="logo.svg" alt="SarkariAI" width="30" height="30" style="border-radius:6px;object-fit:contain;" onerror="this.style.display='none'">
              <span style="font-size: var(--font-size-base); font-weight: 800;">${CONFIG.APP_NAME}</span>
            </div>
            <button class="btn btn-ghost btn-icon" id="drawer-close-btn" aria-label="Close menu" style="font-size: 18px;">
              ✕
            </button>
          </div>

          <div class="mobile-drawer-body">
            ${isLoggedIn ? `
              <div style="display: flex; align-items: center; gap: var(--space-3); padding: var(--space-3); background: var(--color-bg-alt); border-radius: var(--radius-md); margin-bottom: var(--space-2);">
                <div style="width: 40px; height: 40px; border-radius: 50%; background: var(--color-primary); color: white; display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 18px; flex-shrink: 0;">
                  ${candidateInitial}
                </div>
                <div style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">
                  <div style="font-weight: 700; font-size: var(--font-size-sm); color: var(--color-text);">${Utils.escapeHtml(user.name)}</div>
                  <div style="font-size: var(--font-size-xs); color: var(--color-text-secondary);">${Utils.escapeHtml(user.email || '')}</div>
                </div>
              </div>
            ` : ''}

            <button class="mobile-drawer-link" id="drawer-home-btn">
              🏠 Home & Exam Tracks
            </button>

            <button class="mobile-drawer-link" id="drawer-how-to-use-btn" style="color: var(--color-primary); font-weight: 700;">
              📖 How to Use Guide
            </button>

            <button class="mobile-drawer-link" id="drawer-rank-climb-btn" style="color: #e7a63c; font-weight: 700;">
              🏆 Sarkari Safar Rank Climb
            </button>

            <button class="mobile-drawer-link" id="drawer-custom-builder-btn" style="color: var(--color-accent); font-weight: 700;">
              ✨ Create Custom Exam / Drill
            </button>

            <button class="mobile-drawer-link" id="drawer-admin-btn" style="color: var(--color-primary); font-weight: 700;">
              🛡️ Admin Portal & Telemetry
            </button>

            ${isLoggedIn ? `
              <button class="mobile-drawer-link" id="drawer-dashboard-btn">
                📊 Candidate Dashboard
              </button>
              <button class="mobile-drawer-link" id="drawer-profile-btn">
                👤 Candidate Profile & Settings
              </button>
              <button class="mobile-drawer-link" id="drawer-history-btn">
                📋 Past Test Archive & History
              </button>
            ` : `
              <button class="mobile-drawer-link" id="drawer-login-btn" style="color: var(--color-primary); font-weight: 700;">
                🔑 Sign In / Register
              </button>
            `}
          </div>

          <div class="mobile-drawer-footer">
            <div style="display: flex; align-items: center; justify-content: space-between;">
              <span style="font-size: var(--font-size-xs); color: var(--color-text-secondary);">Theme:</span>
              <button class="btn btn-sm btn-secondary" id="drawer-theme-toggle" style="display: flex; align-items: center; gap: var(--space-2);">
                <span id="drawer-theme-icon">🌙</span> <span id="drawer-theme-text">Dark Mode</span>
              </button>
            </div>

            ${isLoggedIn ? `
              <button class="btn btn-sm btn-danger" id="drawer-logout-btn" style="width: 100%; margin-top: var(--space-1);">
                🚪 Sign Out
              </button>
            ` : ''}
          </div>
        </div>
      </div>`;

    const closeDrawer = () => {
      document.getElementById('mobile-drawer-backdrop')?.classList.remove('active');
    };

    const openDrawer = () => {
      document.getElementById('mobile-drawer-backdrop')?.classList.add('active');
    };

    // Desktop nav event handlers
    document.getElementById('logo-home')?.addEventListener('click', () => { closeDrawer(); Router.navigate('/'); });
    document.getElementById('drawer-logo-home')?.addEventListener('click', () => { closeDrawer(); Router.navigate('/'); });
    document.getElementById('logo-home')?.addEventListener('keydown', e => {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); closeDrawer(); Router.navigate('/'); }
    });

    document.getElementById('nav-how-to-use-btn')?.addEventListener('click', () => Router.navigate('/how-to-use'));
    document.getElementById('nav-rank-climb-btn')?.addEventListener('click', () => Router.navigate('/rank-climb'));
    document.getElementById('nav-custom-builder-btn')?.addEventListener('click', () => Router.navigate('/custom-builder'));
    document.getElementById('nav-login-btn')?.addEventListener('click', () => Router.navigate('/login'));
    document.getElementById('nav-dashboard-btn')?.addEventListener('click', () => Router.navigate('/dashboard'));
    document.getElementById('nav-profile-btn')?.addEventListener('click', () => Router.navigate('/profile'));
    document.getElementById('nav-history-btn')?.addEventListener('click', () => Router.navigate('/history'));
    document.getElementById('nav-admin-btn')?.addEventListener('click', () => Router.navigate('/admin'));

    document.getElementById('nav-logout-btn')?.addEventListener('click', () => {
      Storage.logout();
      this.renderHeader();
      this.renderBottomNav();
      Utils.toast('Signed out successfully.', 'info');
      Router.navigate('/');
    });

    // Mobile drawer toggle & items
    document.getElementById('mobile-nav-toggle')?.addEventListener('click', openDrawer);
    document.getElementById('drawer-close-btn')?.addEventListener('click', closeDrawer);
    document.getElementById('mobile-drawer-backdrop')?.addEventListener('click', (e) => {
      if (e.target.id === 'mobile-drawer-backdrop') closeDrawer();
    });

    document.getElementById('drawer-home-btn')?.addEventListener('click', () => { closeDrawer(); Router.navigate('/'); });
    document.getElementById('drawer-how-to-use-btn')?.addEventListener('click', () => { closeDrawer(); Router.navigate('/how-to-use'); });
    document.getElementById('drawer-rank-climb-btn')?.addEventListener('click', () => { closeDrawer(); Router.navigate('/rank-climb'); });
    document.getElementById('drawer-custom-builder-btn')?.addEventListener('click', () => { closeDrawer(); Router.navigate('/custom-builder'); });
    document.getElementById('drawer-admin-btn')?.addEventListener('click', () => { closeDrawer(); Router.navigate('/admin'); });
    document.getElementById('drawer-dashboard-btn')?.addEventListener('click', () => { closeDrawer(); Router.navigate('/dashboard'); });
    document.getElementById('drawer-profile-btn')?.addEventListener('click', () => { closeDrawer(); Router.navigate('/profile'); });
    document.getElementById('drawer-history-btn')?.addEventListener('click', () => { closeDrawer(); Router.navigate('/history'); });
    document.getElementById('drawer-login-btn')?.addEventListener('click', () => { closeDrawer(); Router.navigate('/login'); });

    document.getElementById('drawer-logout-btn')?.addEventListener('click', () => {
      closeDrawer();
      Storage.logout();
      this.renderHeader();
      this.renderBottomNav();
      Utils.toast('Signed out successfully.', 'info');
      Router.navigate('/');
    });

    // Theme toggling logic
    const updateThemeUI = (theme) => {
      const isDark = theme === 'dark';
      const icon = isDark ? '☀️' : '🌙';
      const textEl = document.getElementById('drawer-theme-text');
      const toggleEl = document.getElementById('theme-toggle');
      const drawerIconEl = document.getElementById('drawer-theme-icon');

      if (toggleEl) toggleEl.textContent = icon;
      if (drawerIconEl) drawerIconEl.textContent = icon;
      if (textEl) textEl.textContent = isDark ? 'Light Mode' : 'Dark Mode';
    };

    const toggleTheme = () => {
      const current = Storage.getTheme();
      const next = current === 'dark' ? 'light' : 'dark';
      Storage.setTheme(next);
      updateThemeUI(next);
    };

    document.getElementById('theme-toggle')?.addEventListener('click', toggleTheme);
    document.getElementById('drawer-theme-toggle')?.addEventListener('click', toggleTheme);

    updateThemeUI(Storage.getTheme());
  },

  renderBottomNav() {
    let existing = document.getElementById('bottom-nav');
    if (!existing) {
      existing = document.createElement('nav');
      existing.className = 'bottom-nav';
      existing.id = 'bottom-nav';
      existing.setAttribute('role', 'navigation');
      existing.setAttribute('aria-label', 'Mobile Bottom Navigation');
      document.body.appendChild(existing);
    }

    const isLoggedIn = Storage.isLoggedIn();
    const currentPath = Router.getPath();

    existing.innerHTML = `
      <div class="bottom-nav-inner">
        <button class="bottom-nav-item ${currentPath === '/' ? 'active' : ''}" data-nav="/">
          <span class="bottom-nav-icon">🏠</span>
          <span class="bottom-nav-label">Home</span>
        </button>

        <button class="bottom-nav-item ${currentPath === '/rank-climb' ? 'active' : ''}" data-nav="/rank-climb">
          <span class="bottom-nav-icon">🏆</span>
          <span class="bottom-nav-label">Rank</span>
        </button>

        <button class="bottom-nav-item ${currentPath === '/custom-builder' ? 'active' : ''}" data-nav="/custom-builder">
          <span class="bottom-nav-icon">⚡</span>
          <span class="bottom-nav-label">Custom</span>
        </button>

        <button class="bottom-nav-item ${currentPath === '/history' ? 'active' : ''}" data-nav="/history">
          <span class="bottom-nav-icon">📋</span>
          <span class="bottom-nav-label">Archive</span>
        </button>

        ${isLoggedIn ? `
          <button class="bottom-nav-item ${currentPath === '/dashboard' ? 'active' : ''}" data-nav="/dashboard">
            <span class="bottom-nav-icon">📊</span>
            <span class="bottom-nav-label">Stats</span>
          </button>
        ` : `
          <button class="bottom-nav-item ${currentPath === '/login' ? 'active' : ''}" data-nav="/login">
            <span class="bottom-nav-icon">🔑</span>
            <span class="bottom-nav-label">Sign In</span>
          </button>
        `}
      </div>
    `;

    existing.querySelectorAll('.bottom-nav-item').forEach(btn => {
      btn.addEventListener('click', (e) => {
        e.preventDefault();
        const target = btn.dataset.nav;
        if (target) {
          Router.navigate(target);
          this.updateBottomNav();
        }
      });
    });
  },

  updateBottomNav() {
    const currentPath = Router.getPath();
    const nav = document.getElementById('bottom-nav');
    if (!nav) return;

    // Auto-hide bottom nav during active exam / practice test to maximize screen space
    const isTakingTest = (currentPath.includes('/simulation/') && !currentPath.includes('/simulation/setup') && !currentPath.includes('/simulation/report')) ||
                         (currentPath.includes('/practice/') && !currentPath.includes('/practice/setup') && !currentPath.includes('/practice/summary'));

    if (isTakingTest) {
      nav.style.display = 'none';
      return;
    } else {
      nav.style.display = '';
    }

    // Refresh if auth state changed
    const currentAuthInDOM = !!nav.querySelector('[data-nav="/dashboard"]');
    const actualLoggedIn = Storage.isLoggedIn();
    if (currentAuthInDOM !== actualLoggedIn) {
      this.renderBottomNav();
      return;
    }

    nav.querySelectorAll('.bottom-nav-item').forEach(btn => {
      const target = btn.dataset.nav;
      if (target === currentPath || (target === '/' && (currentPath === '' || currentPath === '/'))) {
        btn.classList.add('active');
      } else {
        btn.classList.remove('active');
      }
    });
  },

  registerRoutes() {
    Router.register('/', (outlet) => HomePage.render(outlet));
    Router.register('/how-to-use', (outlet) => HowToUsePage.render(outlet));
    Router.register('/login', (outlet) => AuthPage.render(outlet, { mode: 'login' }));
    Router.register('/register', (outlet) => AuthPage.render(outlet, { mode: 'register' }));
    Router.register('/forgot-password', (outlet) => AuthPage.render(outlet, { mode: 'forgot' }));
    Router.register('/dashboard', (outlet) => DashboardPage.render(outlet));
    Router.register('/profile', (outlet) => ProfilePage.render(outlet));
    Router.register('/history', (outlet) => HistoryPage.render(outlet));
    Router.register('/admin', (outlet) => AdminDashboardPage.render(outlet));
    Router.register('/rank-climb', (outlet) => RankClimbPage.render(outlet));
    Router.register('/review/:sessionId', (outlet, params) => SessionReviewPage.render(outlet, params));
    Router.register('/custom-builder', (outlet) => CustomExamBuilderPage.render(outlet));
    Router.register('/exam/:examId', (outlet, params) => ExamDetailPage.render(outlet, params));
    Router.register('/exam/:examId/simulation/setup', (outlet, params) => SimulationSetupPage.render(outlet, params));
    Router.register('/exam/:examId/simulation/:sessionId', (outlet, params) => SimulationExamPage.render(outlet, params));
    Router.register('/exam/:examId/simulation/report/:sessionId', (outlet, params) => SimulationReportPage.render(outlet, params));
    Router.register('/exam/:examId/practice/setup', (outlet, params) => PracticeSetupPage.render(outlet, params));
    Router.register('/exam/:examId/practice/:sessionId', (outlet, params) => PracticeExamPage.render(outlet, params));
    Router.register('/exam/:examId/practice/summary/:sessionId', (outlet, params) => PracticeSummaryPage.render(outlet, params));
  },

  async checkBackendStatus() {
    const dot = document.getElementById('status-dot');
    const text = document.getElementById('status-text');
    if (!dot || !text) return;

    const { online, data } = await API.checkConnection();
    dot.classList.toggle('online', online);
    dot.classList.toggle('offline', !online);
    text.textContent = online
      ? `Online · ${data?.supported_exams_count || 0} exams`
      : 'Backend Offline';
  },
};

document.addEventListener('DOMContentLoaded', () => App.init());
