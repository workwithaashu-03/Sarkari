/**
 * Admin Dashboard & System Health Monitoring Page (Feature F13)
 */
const AdminDashboardPage = {
  state: {
    activeTab: 'overview',
    adminKey: null,
    dashboardData: null,
    examStats: null,
    tokenStats: null,
    candidatesData: null,
    liveFeed: null,
    tokenDays: 30,
    candidatesPage: 1,
    candidatesLimit: 15,
    candidatesSearch: '',
    isLoading: false,
    errorMessage: null,
  },

  async render(outlet) {
    this.state.adminKey = Storage.getAdminKey();

    // 1. If not authenticated with Admin Key, show Unlock Card
    if (!this.state.adminKey) {
      this.renderAuthPrompt(outlet);
      return;
    }

    // 2. Render Loading State
    outlet.innerHTML = `
      <div class="container page-wrapper animate-fade-in">
        ${Utils.renderBreadcrumb([
          { label: 'Home', href: '#/' },
          { label: 'Admin Portal' },
        ])}
        <div style="text-align: center; padding: var(--space-16);">
          <div class="spinner" style="margin: 0 auto var(--space-4);"></div>
          <p style="font-weight: 700; color: var(--color-text);">Loading Admin Dashboard Analytics...</p>
        </div>
      </div>
    `;

    try {
      // Fetch primary dashboard data
      this.state.dashboardData = await API.getAdminDashboard(this.state.adminKey);
      this.renderMainDashboard(outlet);
      this.bindEvents(outlet);
    } catch (err) {
      console.error('[Admin] Authentication or fetch failed:', err);
      Storage.clearAdminKey();
      this.state.adminKey = null;
      this.state.errorMessage = err.message.includes('403') || err.message.includes('Forbidden')
        ? 'Invalid Admin API Key. Access denied.'
        : `Could not load admin dashboard: ${err.message}`;
      this.renderAuthPrompt(outlet);
    }
  },

  renderAuthPrompt(outlet) {
    outlet.innerHTML = `
      <div class="container page-wrapper animate-fade-in" style="max-width: 520px; margin: var(--space-12) auto;">
        ${Utils.renderBreadcrumb([
          { label: 'Home', href: '#/' },
          { label: 'Admin Portal' },
        ])}

        <div class="card" style="padding: var(--space-8); box-shadow: var(--shadow-lg); border-top: 4px solid var(--color-primary);">
          <div style="text-align: center; margin-bottom: var(--space-6);">
            <div style="width: 64px; height: 64px; border-radius: 50%; background: rgba(30, 64, 175, 0.1); color: var(--color-primary); display: flex; align-items: center; justify-content: center; font-size: 32px; margin: 0 auto var(--space-3);">
              🛡️
            </div>
            <h1 style="font-size: var(--font-size-2xl); font-weight: 800; margin-bottom: var(--space-1);">Admin Security Portal</h1>
            <p class="text-secondary" style="font-size: var(--font-size-sm);">
              Enter your secure <code>ADMIN_API_KEY</code> to access real-time system metrics, candidate activity, and AI token costs.
            </p>
          </div>

          ${this.state.errorMessage ? `
            <div class="card" style="background: rgba(239, 68, 68, 0.1); border: 1px solid rgba(239, 68, 68, 0.3); color: #dc2626; padding: var(--space-3); font-size: var(--font-size-sm); margin-bottom: var(--space-4); border-radius: var(--radius-md);">
              ⚠️ ${Utils.escapeHtml(this.state.errorMessage)}
            </div>
          ` : ''}

          <form id="admin-auth-form">
            <div class="form-group">
              <label class="form-label" for="admin-key-input">Admin API Key *</label>
              <div style="position: relative;">
                <input 
                  type="password" 
                  class="form-input" 
                  id="admin-key-input" 
                  placeholder="Enter your system admin secret key" 
                  required
                  autocomplete="current-password"
                  style="padding-right: 42px;"
                >
                <button 
                  type="button" 
                  id="toggle-key-visibility" 
                  style="position: absolute; right: 10px; top: 50%; transform: translateY(-50%); background: none; border: none; cursor: pointer; font-size: 16px; color: var(--color-text-secondary);"
                  title="Toggle visibility"
                >
                  👁️
                </button>
              </div>
              <p class="form-hint">Enter the administrative secret key configured in your environment.</p>
            </div>

            <div class="form-group" style="display: flex; align-items: center; gap: var(--space-2); margin-bottom: var(--space-6);">
              <input type="checkbox" id="remember-admin-key" checked style="cursor: pointer;">
              <label for="remember-admin-key" style="font-size: var(--font-size-sm); cursor: pointer; user-select: none;">
                Remember Admin Key on this browser
              </label>
            </div>

            <button type="submit" class="btn btn-primary btn-lg" style="width: 100%; font-weight: 700;">
              🔓 Unlock Admin Dashboard
            </button>
          </form>

          <div style="text-align: center; margin-top: var(--space-6);">
            <button class="btn btn-ghost btn-sm" onclick="Router.navigate('/')">
              ← Return to Candidate Portal
            </button>
          </div>
        </div>
      </div>
    `;

    // Toggle key visibility
    const keyInput = outlet.querySelector('#admin-key-input');
    const toggleBtn = outlet.querySelector('#toggle-key-visibility');
    toggleBtn?.addEventListener('click', () => {
      if (keyInput.type === 'password') {
        keyInput.type = 'text';
        toggleBtn.textContent = '🔒';
      } else {
        keyInput.type = 'password';
        toggleBtn.textContent = '👁️';
      }
    });

    // Form submission
    const form = outlet.querySelector('#admin-auth-form');
    form?.addEventListener('submit', (e) => {
      e.preventDefault();
      const enteredKey = keyInput.value.trim();
      const remember = outlet.querySelector('#remember-admin-key').checked;
      if (!enteredKey) return;

      Storage.setAdminKey(enteredKey, remember);
      this.state.adminKey = enteredKey;
      this.state.errorMessage = null;
      this.render(outlet);
    });
  },

  renderMainDashboard(outlet) {
    const data = this.state.dashboardData;
    const kpis = data.kpis;
    const dbStatus = data.database_status;
    const keyPreview = this.state.adminKey ? `••••${this.state.adminKey.slice(-4)}` : 'Active';

    outlet.innerHTML = `
      <div class="container page-wrapper animate-fade-in">
        ${Utils.renderBreadcrumb([
          { label: 'Home', href: '#/' },
          { label: 'Admin Portal' },
          { label: 'System Overview' },
        ])}

        <!-- Top Header Card -->
        <div class="card" style="background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%); color: #ffffff; padding: var(--space-6); border-radius: var(--radius-lg); margin-bottom: var(--space-6); box-shadow: var(--shadow-md);">
          <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: var(--space-4);">
            <div style="display: flex; align-items: center; gap: var(--space-4);">
              <div style="width: 54px; height: 54px; border-radius: var(--radius-md); background: rgba(59, 130, 246, 0.2); border: 2px solid rgba(59, 130, 246, 0.4); display: flex; align-items: center; justify-content: center; font-size: 26px; flex-shrink: 0;">
                📊
              </div>
              <div>
                <div style="display: flex; align-items: center; gap: var(--space-2); margin-bottom: 2px; flex-wrap: wrap;">
                  <h1 style="font-size: var(--font-size-2xl); font-weight: 800; color: #ffffff; margin: 0; line-height: 1.2;">
                    System Admin & Operations Center
                  </h1>
                  <span class="badge" style="background: rgba(16, 185, 129, 0.2); color: #34d399; font-size: 11px; border: 1px solid rgba(52, 211, 153, 0.4);">
                    ● System Healthy
                  </span>
                </div>
                <p style="font-size: var(--font-size-sm); color: #94a3b8; margin: 0;">
                  Live telemetry, candidate metrics, test throughput, and AI token expense tracking.
                </p>
              </div>
            </div>

            <div style="display: flex; align-items: center; gap: var(--space-2); flex-wrap: wrap;">
              <span class="badge" style="background: rgba(255,255,255,0.1); color: #e2e8f0; font-size: 11px;">
                🔑 Key: <code>${keyPreview}</code>
              </span>
              <button class="btn btn-sm btn-accent" id="admin-refresh-btn" style="font-weight: 700;">
                🔄 Refresh Telemetry
              </button>
              <button class="btn btn-sm btn-secondary" id="admin-logout-key-btn" style="color: #f87171;">
                🔒 Lock Console
              </button>
            </div>
          </div>
        </div>

        <!-- 4 Primary KPI Metric Cards -->
        <div class="grid-4" style="margin-bottom: var(--space-6);">
          <div class="card stat-card" style="border-left: 4px solid var(--color-primary);">
            <div style="display: flex; justify-content: space-between; align-items: flex-start;">
              <div>
                <div class="stat-value" style="color: var(--color-primary);">${kpis.total_registered_candidates}</div>
                <div class="stat-label">Total Candidates</div>
              </div>
              <span class="badge badge-primary" style="font-size: 10px;">+${kpis.new_candidates_today} Today</span>
            </div>
            <div style="font-size: var(--font-size-xs); color: var(--color-text-secondary); margin-top: var(--space-2);">
              +${kpis.new_candidates_this_week} this week
            </div>
          </div>

          <div class="card stat-card" style="border-left: 4px solid var(--color-accent);">
            <div style="display: flex; justify-content: space-between; align-items: flex-start;">
              <div>
                <div class="stat-value" style="color: var(--color-accent);">${kpis.total_test_sessions}</div>
                <div class="stat-label">Total Tests Taken</div>
              </div>
              <span class="badge badge-accent" style="font-size: 10px;">${kpis.active_sessions_today} Active Today</span>
            </div>
            <div style="font-size: var(--font-size-xs); color: var(--color-text-secondary); margin-top: var(--space-2);">
              ${kpis.total_simulations} Simulations · ${kpis.total_practice_drills} Drills
            </div>
          </div>

          <div class="card stat-card" style="border-left: 4px solid #10b981;">
            <div style="display: flex; justify-content: space-between; align-items: flex-start;">
              <div>
                <div class="stat-value" style="color: #059669;">${kpis.total_questions_in_bank}</div>
                <div class="stat-label">Question Bank MCQs</div>
              </div>
              <span class="badge badge-success" style="font-size: 10px;">${kpis.completion_rate_percentage}% Pass/Sub</span>
            </div>
            <div style="font-size: var(--font-size-xs); color: var(--color-text-secondary); margin-top: var(--space-2);">
              ${kpis.completed_sessions_today} submitted tests today
            </div>
          </div>

          <div class="card stat-card" style="border-left: 4px solid #8b5cf6;">
            <div style="display: flex; justify-content: space-between; align-items: flex-start;">
              <div>
                <div class="stat-value" style="color: #7c3aed;">
                  ${kpis.total_tokens_consumed > 1000000 ? (kpis.total_tokens_consumed / 1000000).toFixed(2) + 'M' : (kpis.total_tokens_consumed / 1000).toFixed(1) + 'K'}
                </div>
                <div class="stat-label">AI Tokens Consumed</div>
              </div>
              <span class="badge" style="background: rgba(139, 92, 246, 0.15); color: #7c3aed; font-size: 10px; font-weight: 700;">
                $${kpis.estimated_total_cost_usd} (~₹${kpis.estimated_total_cost_inr})
              </span>
            </div>
            <div style="font-size: var(--font-size-xs); color: var(--color-text-secondary); margin-top: var(--space-2);">
              Gemini 2.5 Flash + Lite models
            </div>
          </div>
        </div>

        <!-- Navigation Tabs Bar -->
        <div class="filter-tabs" style="margin-bottom: var(--space-6);" id="admin-tabs-bar">
          <button class="btn btn-sm ${this.state.activeTab === 'overview' ? 'btn-primary' : 'btn-secondary'}" data-tab="overview">
            📊 System Overview
          </button>
          <button class="btn btn-sm ${this.state.activeTab === 'exams' ? 'btn-primary' : 'btn-secondary'}" data-tab="exams">
            🏆 Exam Popularity & Scores
          </button>
          <button class="btn btn-sm ${this.state.activeTab === 'tokens' ? 'btn-primary' : 'btn-secondary'}" data-tab="tokens">
            🪙 AI Token & Cost Analytics
          </button>
          <button class="btn btn-sm ${this.state.activeTab === 'candidates' ? 'btn-primary' : 'btn-secondary'}" data-tab="candidates">
            👥 Candidate Directory
          </button>
          <button class="btn btn-sm ${this.state.activeTab === 'live' ? 'btn-primary' : 'btn-secondary'}" data-tab="live">
            ⚡ Live Platform Stream
          </button>
        </div>

        <!-- Dynamic Tab Body Container -->
        <div id="admin-tab-body">
          ${this.renderActiveTabContent()}
        </div>

      </div>
    `;
  },

  renderActiveTabContent() {
    switch (this.state.activeTab) {
      case 'overview':
        return this.renderOverviewTab();
      case 'exams':
        return this.renderExamsTab();
      case 'tokens':
        return this.renderTokensTab();
      case 'candidates':
        return this.renderCandidatesTab();
      case 'live':
        return this.renderLiveFeedTab();
      default:
        return this.renderOverviewTab();
    }
  },

  renderOverviewTab() {
    const data = this.state.dashboardData;
    const targets = data.target_exam_distribution || [];
    const topExams = data.top_attempted_exams || [];
    const db = data.database_status;

    return `
      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: var(--space-6); margin-bottom: var(--space-8);" class="dashboard-main-grid">
        
        <!-- Target Exam Distribution -->
        <div class="card" style="padding: var(--space-5);">
          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-4);">
            <h2 class="section-title" style="font-size: var(--font-size-lg); margin: 0;">
              🎯 Candidate Target Exam Distribution
            </h2>
            <span class="badge" style="font-size: 11px;">${targets.length} Categories</span>
          </div>

          ${targets.length === 0 ? `
            <p class="text-secondary" style="font-size: var(--font-size-sm); text-align: center; padding: var(--space-6);">
              No candidate registrations recorded yet.
            </p>
          ` : `
            <div style="display: flex; flex-direction: column; gap: var(--space-4);">
              ${targets.map(t => `
                <div>
                  <div style="display: flex; justify-content: space-between; font-size: var(--font-size-sm); margin-bottom: var(--space-1); gap: var(--space-2);">
                    <strong style="color: var(--color-text); word-break: break-word;">${Utils.escapeHtml(t.exam_title)}</strong>
                    <span style="font-weight: 700; color: var(--color-primary); flex-shrink: 0;">
                      ${t.candidate_count} (${t.percentage}%)
                    </span>
                  </div>
                  <div style="height: 8px; background: var(--color-bg-alt); border-radius: var(--radius-full); overflow: hidden;">
                    <div style="width: ${t.percentage}%; height: 100%; background: linear-gradient(90deg, var(--color-primary), var(--color-accent)); transition: width 0.6s ease;"></div>
                  </div>
                </div>
              `).join('')}
            </div>
          `}
        </div>

        <!-- Database Health & Architecture Status -->
        <div class="card" style="padding: var(--space-5);">
          <h2 class="section-title" style="font-size: var(--font-size-lg); margin-bottom: var(--space-4);">
            ⚙️ Database & Infrastructure Telemetry
          </h2>

          <div style="display: flex; flex-direction: column; gap: var(--space-3);">
            <div style="display: flex; justify-content: space-between; align-items: center; padding: var(--space-3); background: var(--color-bg-alt); border-radius: var(--radius-md);">
              <span style="font-size: var(--font-size-sm); color: var(--color-text);">Storage Engine</span>
              <span class="badge badge-success" style="font-size: 11px; font-weight: 700;">${db.engine || 'SQLite WAL Mode'}</span>
            </div>
            <div style="display: flex; justify-content: space-between; align-items: center; padding: var(--space-3); background: var(--color-bg-alt); border-radius: var(--radius-md);">
              <span style="font-size: var(--font-size-sm); color: var(--color-text);">Database File Size</span>
              <strong style="font-size: var(--font-size-sm); color: var(--color-text);">${db.file_size_mb} MB</strong>
            </div>
            <div style="display: flex; justify-content: space-between; align-items: center; padding: var(--space-3); background: var(--color-bg-alt); border-radius: var(--radius-md);">
              <span style="font-size: var(--font-size-sm); color: var(--color-text);">Active Exam Blueprints</span>
              <span class="badge badge-primary" style="font-size: 11px;">${db.total_loaded_blueprints} Blueprints Loaded</span>
            </div>
            <div style="display: flex; justify-content: space-between; align-items: center; padding: var(--space-3); background: var(--color-bg-alt); border-radius: var(--radius-md);">
              <span style="font-size: var(--font-size-sm); color: var(--color-text);">Token Log Entries</span>
              <strong style="font-size: var(--font-size-sm); color: var(--color-text);">${db.total_token_log_entries} recorded</strong>
            </div>
            <div style="display: flex; justify-content: space-between; align-items: center; padding: var(--space-3); background: var(--color-bg-alt); border-radius: var(--radius-md);">
              <span style="font-size: var(--font-size-sm); color: var(--color-text);">Simulations / Drills DB Rows</span>
              <strong style="font-size: var(--font-size-sm); color: var(--color-text);">${db.total_exam_sessions_rows} / ${db.total_practice_sessions_rows}</strong>
            </div>
          </div>
        </div>

      </div>

      <!-- Top 5 Attempted Exams Quick Table -->
      <div class="card" style="padding: var(--space-5); margin-bottom: var(--space-8);">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-4);">
          <h2 class="section-title" style="font-size: var(--font-size-lg); margin: 0;">
            🏆 Top 5 Most Attempted Exams
          </h2>
          <button class="btn btn-ghost btn-sm" id="btn-view-all-exams">View All Exams →</button>
        </div>

        <div class="history-table-wrapper">
          <table class="table" style="width: 100%; border-collapse: collapse;">
            <thead>
              <tr style="text-align: left; border-bottom: 2px solid var(--color-border); font-size: var(--font-size-xs); color: var(--color-text-secondary);">
                <th style="padding: var(--space-3);">Exam Title</th>
                <th style="padding: var(--space-3);">Total Attempts</th>
                <th style="padding: var(--space-3);">Simulations / Drills</th>
                <th style="padding: var(--space-3);">Avg Score</th>
                <th style="padding: var(--space-3);">Avg Accuracy</th>
                <th style="padding: var(--space-3);">Completion Rate</th>
              </tr>
            </thead>
            <tbody>
              ${topExams.map(ex => `
                <tr style="border-bottom: 1px solid var(--color-border); font-size: var(--font-size-sm);">
                  <td style="padding: var(--space-3); font-weight: 700; color: var(--color-text);">${Utils.escapeHtml(ex.title)}</td>
                  <td style="padding: var(--space-3); font-weight: 800; color: var(--color-primary);">${ex.total_attempts}</td>
                  <td style="padding: var(--space-3); color: var(--color-text-secondary);">${ex.simulation_attempts} sim · ${ex.practice_attempts} drill</td>
                  <td style="padding: var(--space-3);">${ex.average_score.toFixed(1)}</td>
                  <td style="padding: var(--space-3);">
                    <span class="badge ${ex.average_accuracy >= 65 ? 'badge-success' : 'badge-warning'}" style="font-size: 11px;">
                      ${ex.average_accuracy}%
                    </span>
                  </td>
                  <td style="padding: var(--space-3);">
                    <span class="badge ${ex.completion_rate >= 50 ? 'badge-primary' : 'badge-secondary'}" style="font-size: 11px;">
                      ${ex.completion_rate}%
                    </span>
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      </div>
    `;
  },

  renderExamsTab() {
    const exams = this.state.examStats || this.state.dashboardData.top_attempted_exams || [];

    return `
      <div class="card" style="padding: var(--space-5); margin-bottom: var(--space-8);">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-4); flex-wrap: wrap; gap: var(--space-2);">
          <div>
            <h2 class="section-title" style="font-size: var(--font-size-lg); margin: 0;">
              🏆 All Exam Blueprints Popularity & Scoring Analytics
            </h2>
            <p class="text-secondary" style="font-size: var(--font-size-xs); margin: 0;">
              Total attempts, simulation vs practice split, score distributions, and completion percentages.
            </p>
          </div>
          <span class="badge badge-accent" style="font-size: 12px;">${exams.length} Blueprints Active</span>
        </div>

        <div class="history-table-wrapper">
          <table class="table" style="width: 100%; border-collapse: collapse;">
            <thead>
              <tr style="text-align: left; border-bottom: 2px solid var(--color-border); font-size: var(--font-size-xs); color: var(--color-text-secondary);">
                <th style="padding: var(--space-3);">Exam Blueprint</th>
                <th style="padding: var(--space-3);">Total Attempts</th>
                <th style="padding: var(--space-3);">Simulations</th>
                <th style="padding: var(--space-3);">Practice Drills</th>
                <th style="padding: var(--space-3);">Completed</th>
                <th style="padding: var(--space-3);">Avg Score</th>
                <th style="padding: var(--space-3);">Avg Accuracy</th>
                <th style="padding: var(--space-3);">Completion Rate</th>
              </tr>
            </thead>
            <tbody>
              ${exams.map(ex => `
                <tr style="border-bottom: 1px solid var(--color-border); font-size: var(--font-size-sm);">
                  <td style="padding: var(--space-3);">
                    <div style="font-weight: 700; color: var(--color-text);">${Utils.escapeHtml(ex.title)}</div>
                    <code style="font-size: 10px; opacity: 0.7;">${ex.exam_id}</code>
                  </td>
                  <td style="padding: var(--space-3); font-weight: 800; color: var(--color-primary); font-size: var(--font-size-base);">${ex.total_attempts}</td>
                  <td style="padding: var(--space-3);">${ex.simulation_attempts}</td>
                  <td style="padding: var(--space-3);">${ex.practice_attempts}</td>
                  <td style="padding: var(--space-3); font-weight: 700; color: #059669;">${ex.completed_attempts}</td>
                  <td style="padding: var(--space-3); font-weight: 700;">${ex.average_score.toFixed(1)}</td>
                  <td style="padding: var(--space-3);">
                    <span class="badge ${ex.average_accuracy >= 65 ? 'badge-success' : 'badge-warning'}" style="font-size: 11px;">
                      ${ex.average_accuracy}%
                    </span>
                  </td>
                  <td style="padding: var(--space-3);">
                    <span class="badge ${ex.completion_rate >= 50 ? 'badge-primary' : 'badge-secondary'}" style="font-size: 11px;">
                      ${ex.completion_rate}%
                    </span>
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      </div>
    `;
  },

  renderTokensTab() {
    const stats = this.state.tokenStats;
    const days = this.state.tokenDays;

    if (!stats) {
      return `<div style="text-align: center; padding: var(--space-12);"><div class="spinner" style="margin: 0 auto var(--space-3);"></div><p>Loading AI Token Telemetry...</p></div>`;
    }

    const daily = stats.daily_trend || [];
    const nodes = stats.node_breakdown || [];

    return `
      <!-- Token Overview Banner -->
      <div class="card" style="padding: var(--space-6); margin-bottom: var(--space-6); background: var(--color-bg-alt); border-radius: var(--radius-lg);">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: var(--space-4);">
          <div>
            <h2 class="section-title" style="font-size: var(--font-size-xl); margin-bottom: var(--space-1);">
              🪙 AI Token Consumption & Financial Breakdown
            </h2>
            <p class="text-secondary" style="font-size: var(--font-size-sm); margin: 0;">
              Detailed usage metrics for Google Gemini API and GCP Vertex AI.
            </p>
          </div>

          <div style="display: flex; gap: var(--space-2); align-items: center;">
            <span style="font-size: var(--font-size-xs); font-weight: 700; color: var(--color-text-secondary);">Period:</span>
            <button class="btn btn-sm ${days === 7 ? 'btn-primary' : 'btn-secondary'}" data-days="7">7 Days</button>
            <button class="btn btn-sm ${days === 14 ? 'btn-primary' : 'btn-secondary'}" data-days="14">14 Days</button>
            <button class="btn btn-sm ${days === 30 ? 'btn-primary' : 'btn-secondary'}" data-days="30">30 Days</button>
            <button class="btn btn-sm ${days === 90 ? 'btn-primary' : 'btn-secondary'}" data-days="90">90 Days</button>
          </div>
        </div>

        <div class="grid-4" style="margin-top: var(--space-6);">
          <div class="card stat-card">
            <div class="stat-value" style="color: var(--color-primary);">${(stats.grand_total_tokens / 1000).toFixed(1)}K</div>
            <div class="stat-label">Total Tokens (${days}d)</div>
          </div>
          <div class="card stat-card">
            <div class="stat-value" style="color: var(--color-accent);">${(stats.total_prompt_tokens / 1000).toFixed(1)}K</div>
            <div class="stat-label">Prompt Tokens (Input)</div>
          </div>
          <div class="card stat-card">
            <div class="stat-value" style="color: #059669;">${(stats.total_completion_tokens / 1000).toFixed(1)}K</div>
            <div class="stat-label">Completion Tokens (Output)</div>
          </div>
          <div class="card stat-card">
            <div class="stat-value" style="color: #7c3aed;">$${stats.estimated_cost_usd}</div>
            <div class="stat-label">Est. Cost (~₹${stats.estimated_cost_inr})</div>
          </div>
        </div>
      </div>

      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: var(--space-6); margin-bottom: var(--space-8);" class="dashboard-main-grid">
        
        <!-- Daily Time Series Table -->
        <div class="card" style="padding: var(--space-5);">
          <h3 class="section-title" style="font-size: var(--font-size-base); margin-bottom: var(--space-4);">
            📅 Daily Token Usage & Cost Log
          </h3>

          <div class="history-table-wrapper" style="max-height: 380px; overflow-y: auto;">
            <table class="table" style="width: 100%; border-collapse: collapse; font-size: var(--font-size-xs);">
              <thead>
                <tr style="border-bottom: 2px solid var(--color-border); color: var(--color-text-secondary); text-align: left;">
                  <th style="padding: var(--space-2);">Date</th>
                  <th style="padding: var(--space-2);">Calls</th>
                  <th style="padding: var(--space-2);">Tokens</th>
                  <th style="padding: var(--space-2);">Cost ($ / ₹)</th>
                </tr>
              </thead>
              <tbody>
                ${daily.length === 0 ? `<tr><td colspan="4" style="text-align: center; padding: var(--space-4);">No token logs found for this window.</td></tr>` : daily.map(d => `
                  <tr style="border-bottom: 1px solid var(--color-border);">
                    <td style="padding: var(--space-2); font-weight: 700;">${d.date}</td>
                    <td style="padding: var(--space-2);">${d.call_count}</td>
                    <td style="padding: var(--space-2); font-weight: 800; color: var(--color-primary);">${(d.total_tokens / 1000).toFixed(1)}k</td>
                    <td style="padding: var(--space-2); color: #059669; font-weight: 700;">$${d.estimated_cost_usd} (₹${d.estimated_cost_inr})</td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        </div>

        <!-- Node Level Breakdown -->
        <div class="card" style="padding: var(--space-5);">
          <h3 class="section-title" style="font-size: var(--font-size-base); margin-bottom: var(--space-4);">
            🤖 LangGraph Agent Node Distribution
          </h3>

          <div style="display: flex; flex-direction: column; gap: var(--space-4);">
            ${nodes.map(n => `
              <div style="padding: var(--space-3); background: var(--color-bg-alt); border-radius: var(--radius-md);">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-1); gap: var(--space-2);">
                  <strong style="color: var(--color-text); font-size: var(--font-size-sm);">${n.node_name}</strong>
                  <span class="badge badge-primary" style="font-size: 10px;">${n.percentage_of_total}% of total</span>
                </div>
                <div style="font-size: var(--font-size-xs); color: var(--color-text-secondary); margin-bottom: var(--space-2);">
                  Model: <code>${n.model_name}</code> · ${n.call_count} LLM calls · ${(n.total_tokens / 1000).toFixed(1)}k tokens
                </div>
                <div style="height: 6px; background: var(--color-border); border-radius: var(--radius-full); overflow: hidden;">
                  <div style="width: ${n.percentage_of_total}%; height: 100%; background: var(--color-primary);"></div>
                </div>
              </div>
            `).join('')}
          </div>
        </div>

      </div>
    `;
  },

  renderCandidatesTab() {
    const candidatesData = this.state.candidatesData;
    if (!candidatesData) {
      return `<div style="text-align: center; padding: var(--space-12);"><div class="spinner" style="margin: 0 auto var(--space-3);"></div><p>Loading Candidate Directory...</p></div>`;
    }

    const list = candidatesData.candidates || [];
    const page = candidatesData.page;
    const totalPages = candidatesData.total_pages;
    const totalCount = candidatesData.total_count;

    return `
      <div class="card" style="padding: var(--space-5); margin-bottom: var(--space-8);">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-4); flex-wrap: wrap; gap: var(--space-4);">
          <div>
            <h2 class="section-title" style="font-size: var(--font-size-lg); margin: 0;">
              👥 Registered Candidate Directory
            </h2>
            <p class="text-secondary" style="font-size: var(--font-size-xs); margin: 0;">
              Showing ${totalCount} candidate account${totalCount !== 1 ? 's' : ''} across all exam tracks.
            </p>
          </div>

          <!-- Search Bar -->
          <div style="display: flex; gap: var(--space-2); min-width: 280px;">
            <input 
              type="text" 
              class="form-input" 
              id="admin-candidate-search" 
              placeholder="Search candidate name or email..." 
              value="${Utils.escapeHtml(this.state.candidatesSearch)}"
              style="padding: var(--space-2) var(--space-3); font-size: var(--font-size-sm);"
            >
            <button class="btn btn-sm btn-primary" id="btn-search-candidates">🔍</button>
          </div>
        </div>

        <div class="history-table-wrapper">
          <table class="table" style="width: 100%; border-collapse: collapse;">
            <thead>
              <tr style="text-align: left; border-bottom: 2px solid var(--color-border); font-size: var(--font-size-xs); color: var(--color-text-secondary);">
                <th style="padding: var(--space-3);">Candidate</th>
                <th style="padding: var(--space-3);">Target Exam</th>
                <th style="padding: var(--space-3);">Auth Provider</th>
                <th style="padding: var(--space-3);">Tests Attempted</th>
                <th style="padding: var(--space-3);">Questions Solved</th>
                <th style="padding: var(--space-3);">Overall Accuracy</th>
                <th style="padding: var(--space-3);">Registered Date</th>
              </tr>
            </thead>
            <tbody>
              ${list.length === 0 ? `
                <tr><td colspan="7" style="text-align: center; padding: var(--space-8); color: var(--color-text-secondary);">No candidate accounts found matching your query.</td></tr>
              ` : list.map(c => `
                <tr style="border-bottom: 1px solid var(--color-border); font-size: var(--font-size-sm);">
                  <td style="padding: var(--space-3);">
                    <div style="font-weight: 700; color: var(--color-text);">${Utils.escapeHtml(c.name)}</div>
                    <div style="font-size: var(--font-size-xs); color: var(--color-text-secondary);">${Utils.escapeHtml(c.email)}</div>
                  </td>
                  <td style="padding: var(--space-3);">
                    <span class="badge" style="font-size: 10px;">${c.target_exam || 'General'}</span>
                  </td>
                  <td style="padding: var(--space-3);">
                    <span class="badge ${c.auth_provider === 'google' ? 'badge-accent' : 'badge-secondary'}" style="font-size: 10px;">
                      ${c.auth_provider === 'google' ? '🔴 Google' : '🔑 Local'}
                    </span>
                  </td>
                  <td style="padding: var(--space-3); font-weight: 800; color: var(--color-primary);">${c.total_tests_taken}</td>
                  <td style="padding: var(--space-3);">${c.total_questions_solved}</td>
                  <td style="padding: var(--space-3);">
                    <span class="badge ${c.overall_accuracy_percentage >= 65 ? 'badge-success' : 'badge-warning'}" style="font-size: 11px;">
                      ${c.overall_accuracy_percentage}%
                    </span>
                  </td>
                  <td style="padding: var(--space-3); font-size: var(--font-size-xs); color: var(--color-text-secondary);">
                    ${new Date(c.created_at).toLocaleDateString()}
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>

        <!-- Pagination Controls -->
        <div style="display: flex; justify-content: space-between; align-items: center; margin-top: var(--space-4); flex-wrap: wrap; gap: var(--space-2);">
          <span style="font-size: var(--font-size-xs); color: var(--color-text-secondary);">
            Page ${page} of ${totalPages}
          </span>
          <div style="display: flex; gap: var(--space-2);">
            <button class="btn btn-sm btn-secondary" id="btn-cand-prev" ${page <= 1 ? 'disabled' : ''}>← Previous</button>
            <button class="btn btn-sm btn-secondary" id="btn-cand-next" ${page >= totalPages ? 'disabled' : ''}>Next →</button>
          </div>
        </div>
      </div>
    `;
  },

  renderLiveFeedTab() {
    const feed = this.state.liveFeed || this.state.dashboardData.live_activity_feed || [];

    return `
      <div class="card" style="padding: var(--space-5); margin-bottom: var(--space-8);">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-4); flex-wrap: wrap; gap: var(--space-2);">
          <div>
            <h2 class="section-title" style="font-size: var(--font-size-lg); margin: 0;">
              ⚡ Live Platform Activity Stream
            </h2>
            <p class="text-secondary" style="font-size: var(--font-size-xs); margin: 0;">
              Unified real-time feed of exam simulations and practice drills across all candidates.
            </p>
          </div>
          <span class="badge badge-success" style="font-size: 11px;">● Real-Time Feed</span>
        </div>

        <div class="history-table-wrapper">
          <table class="table" style="width: 100%; border-collapse: collapse;">
            <thead>
              <tr style="text-align: left; border-bottom: 2px solid var(--color-border); font-size: var(--font-size-xs); color: var(--color-text-secondary);">
                <th style="padding: var(--space-3);">Candidate</th>
                <th style="padding: var(--space-3);">Exam Paper</th>
                <th style="padding: var(--space-3);">Delivery Mode</th>
                <th style="padding: var(--space-3);">Score Obtained</th>
                <th style="padding: var(--space-3);">Accuracy</th>
                <th style="padding: var(--space-3);">Status</th>
                <th style="padding: var(--space-3);">Timestamp</th>
              </tr>
            </thead>
            <tbody>
              ${feed.length === 0 ? `
                <tr><td colspan="7" style="text-align: center; padding: var(--space-8);">No candidate activity events recorded yet.</td></tr>
              ` : feed.map(ev => `
                <tr style="border-bottom: 1px solid var(--color-border); font-size: var(--font-size-sm);">
                  <td style="padding: var(--space-3);">
                    <strong style="color: var(--color-text);">${Utils.escapeHtml(ev.user_name)}</strong>
                    <div style="font-size: 10px; color: var(--color-text-secondary);">${Utils.escapeHtml(ev.user_email)}</div>
                  </td>
                  <td style="padding: var(--space-3); font-weight: 700; color: var(--color-text);">
                    ${Utils.escapeHtml(ev.exam_title)}
                  </td>
                  <td style="padding: var(--space-3);">
                    <span class="badge ${ev.mode === 'simulation' ? 'badge-accent' : 'badge-primary'}" style="font-size: 10px;">
                      ${ev.mode === 'simulation' ? '⏱️ Simulation' : '⚡ Drill'}
                    </span>
                  </td>
                  <td style="padding: var(--space-3); font-weight: 800; color: var(--color-primary);">
                    ${ev.score.toFixed(1)} / ${ev.total_marks.toFixed(0)}
                  </td>
                  <td style="padding: var(--space-3);">
                    <span class="badge ${ev.accuracy_percentage >= 65 ? 'badge-success' : 'badge-warning'}" style="font-size: 11px;">
                      ${ev.accuracy_percentage}%
                    </span>
                  </td>
                  <td style="padding: var(--space-3);">
                    <span class="badge ${ev.status === 'Completed' || ev.status === 'Submitted' ? 'badge-success' : 'badge-secondary'}" style="font-size: 10px;">
                      ${ev.status}
                    </span>
                  </td>
                  <td style="padding: var(--space-3); font-size: var(--font-size-xs); color: var(--color-text-secondary);">
                    ${new Date(ev.started_at).toLocaleString()}
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      </div>
    `;
  },

  bindEvents(outlet) {
    // 1. Refresh Button
    outlet.querySelector('#admin-refresh-btn')?.addEventListener('click', async () => {
      Utils.toast('Refreshing admin telemetry...', 'info');
      try {
        this.state.dashboardData = await API.getAdminDashboard(this.state.adminKey);
        if (this.state.activeTab === 'exams') {
          this.state.examStats = await API.getAdminExamAnalytics(this.state.adminKey);
        } else if (this.state.activeTab === 'tokens') {
          this.state.tokenStats = await API.getAdminTokenAnalytics(this.state.tokenDays, this.state.adminKey);
        } else if (this.state.activeTab === 'candidates') {
          this.state.candidatesData = await API.getAdminCandidates(this.state.candidatesPage, this.state.candidatesLimit, this.state.candidatesSearch, this.state.adminKey);
        } else if (this.state.activeTab === 'live') {
          this.state.liveFeed = await API.getAdminLiveSessions(30, this.state.adminKey);
        }
        this.renderMainDashboard(outlet);
        this.bindEvents(outlet);
        Utils.toast('Admin telemetry updated.', 'success');
      } catch (err) {
        Utils.toast(`Failed to refresh: ${err.message}`, 'danger');
      }
    });

    // 2. Lock Console Button
    outlet.querySelector('#admin-logout-key-btn')?.addEventListener('click', () => {
      Storage.clearAdminKey();
      this.state.adminKey = null;
      this.state.dashboardData = null;
      Utils.toast('Admin console locked.', 'info');
      this.render(outlet);
    });

    // 3. Tab Switching
    outlet.querySelectorAll('#admin-tabs-bar button[data-tab]').forEach(btn => {
      btn.addEventListener('click', async (e) => {
        const tab = e.currentTarget.dataset.tab;
        this.state.activeTab = tab;
        
        // Lazy-load specific tab data if not fetched
        if (tab === 'exams' && !this.state.examStats) {
          this.state.examStats = await API.getAdminExamAnalytics(this.state.adminKey);
        } else if (tab === 'tokens' && !this.state.tokenStats) {
          this.state.tokenStats = await API.getAdminTokenAnalytics(this.state.tokenDays, this.state.adminKey);
        } else if (tab === 'candidates' && !this.state.candidatesData) {
          this.state.candidatesData = await API.getAdminCandidates(this.state.candidatesPage, this.state.candidatesLimit, this.state.candidatesSearch, this.state.adminKey);
        } else if (tab === 'live' && !this.state.liveFeed) {
          this.state.liveFeed = await API.getAdminLiveSessions(30, this.state.adminKey);
        }

        this.renderMainDashboard(outlet);
        this.bindEvents(outlet);
      });
    });

    // 4. Quick View All Exams
    outlet.querySelector('#btn-view-all-exams')?.addEventListener('click', async () => {
      this.state.activeTab = 'exams';
      this.state.examStats = await API.getAdminExamAnalytics(this.state.adminKey);
      this.renderMainDashboard(outlet);
      this.bindEvents(outlet);
    });

    // 5. Token Days filter
    outlet.querySelectorAll('button[data-days]').forEach(btn => {
      btn.addEventListener('click', async (e) => {
        const days = parseInt(e.currentTarget.dataset.days, 10);
        this.state.tokenDays = days;
        this.state.tokenStats = await API.getAdminTokenAnalytics(days, this.state.adminKey);
        const container = outlet.querySelector('#admin-tab-body');
        if (container) {
          container.innerHTML = this.renderTokensTab();
          this.bindEvents(outlet);
        }
      });
    });

    // 6. Candidates Search & Pagination
    const searchInput = outlet.querySelector('#admin-candidate-search');
    const searchBtn = outlet.querySelector('#btn-search-candidates');
    const doSearch = async () => {
      this.state.candidatesSearch = searchInput ? searchInput.value : '';
      this.state.candidatesPage = 1;
      this.state.candidatesData = await API.getAdminCandidates(1, this.state.candidatesLimit, this.state.candidatesSearch, this.state.adminKey);
      const container = outlet.querySelector('#admin-tab-body');
      if (container) {
        container.innerHTML = this.renderCandidatesTab();
        this.bindEvents(outlet);
      }
    };

    searchBtn?.addEventListener('click', doSearch);
    searchInput?.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') doSearch();
    });

    outlet.querySelector('#btn-cand-prev')?.addEventListener('click', async () => {
      if (this.state.candidatesPage > 1) {
        this.state.candidatesPage--;
        this.state.candidatesData = await API.getAdminCandidates(this.state.candidatesPage, this.state.candidatesLimit, this.state.candidatesSearch, this.state.adminKey);
        const container = outlet.querySelector('#admin-tab-body');
        if (container) {
          container.innerHTML = this.renderCandidatesTab();
          this.bindEvents(outlet);
        }
      }
    });

    outlet.querySelector('#btn-cand-next')?.addEventListener('click', async () => {
      if (this.state.candidatesData && this.state.candidatesPage < this.state.candidatesData.total_pages) {
        this.state.candidatesPage++;
        this.state.candidatesData = await API.getAdminCandidates(this.state.candidatesPage, this.state.candidatesLimit, this.state.candidatesSearch, this.state.adminKey);
        const container = outlet.querySelector('#admin-tab-body');
        if (container) {
          container.innerHTML = this.renderCandidatesTab();
          this.bindEvents(outlet);
        }
      }
    });
  },
};
