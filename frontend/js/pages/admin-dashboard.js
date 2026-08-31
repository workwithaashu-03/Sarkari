/**
 * Admin Dashboard, Candidate 360 & System Telemetry Suite (Feature F13 & F14)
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
    candidatesExamFilter: '',
    candidatesAuthProviderFilter: '',
    candidatesSortBy: 'newest',
    selectedCandidateDetail: null,
    selectedSessionAudit: null,
    candidateHistoryFilter: 'all',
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
          <p style="font-weight: 700; color: var(--color-text);">Loading Admin Dashboard Telemetry...</p>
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
      if (err.message.includes('403') || err.message.includes('Forbidden')) {
        Storage.clearAdminKey();
        this.state.adminKey = null;
        this.state.errorMessage = 'Invalid Admin API Key. Access denied. Please check the configured ADMIN_API_KEY.';
      } else {
        this.state.errorMessage = `Could not load admin dashboard: ${err.message}`;
      }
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
            👥 Candidate Directory & 360°
          </button>
          <button class="btn btn-sm ${this.state.activeTab === 'live' ? 'btn-primary' : 'btn-secondary'}" data-tab="live">
            ⚡ Live Platform Stream
          </button>
        </div>

        <!-- Dynamic Tab Body Container -->
        <div id="admin-tab-body">
          ${this.renderActiveTabContent()}
        </div>

        <!-- Candidate 360 Deep-Dive Modal Container -->
        <div id="candidate-360-modal-container"></div>

        <!-- Session Audit Modal Container -->
        <div id="session-audit-modal-container"></div>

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
                <th style="padding: var(--space-3);">Exam ID</th>
                <th style="padding: var(--space-3);">Total Attempts</th>
                <th style="padding: var(--space-3);">Simulation Attempts</th>
                <th style="padding: var(--space-3);">Practice Drills</th>
                <th style="padding: var(--space-3);">Avg Score</th>
                <th style="padding: var(--space-3);">Avg Accuracy</th>
                <th style="padding: var(--space-3);">Completion Rate</th>
              </tr>
            </thead>
            <tbody>
              ${exams.length === 0 ? `
                <tr><td colspan="8" style="text-align: center; padding: var(--space-8);">No exam attempts recorded yet.</td></tr>
              ` : exams.map(e => `
                <tr style="border-bottom: 1px solid var(--color-border); font-size: var(--font-size-sm);">
                  <td style="padding: var(--space-3); font-weight: 700; color: var(--color-text);">${Utils.escapeHtml(e.title)}</td>
                  <td style="padding: var(--space-3);"><code style="font-size: 11px;">${e.exam_id}</code></td>
                  <td style="padding: var(--space-3); font-weight: 800; color: var(--color-primary);">${e.total_attempts}</td>
                  <td style="padding: var(--space-3);">${e.simulation_attempts}</td>
                  <td style="padding: var(--space-3);">${e.practice_attempts}</td>
                  <td style="padding: var(--space-3); font-weight: 600;">${e.average_score.toFixed(1)}</td>
                  <td style="padding: var(--space-3);">
                    <span class="badge ${e.average_accuracy >= 65 ? 'badge-success' : 'badge-warning'}" style="font-size: 11px;">
                      ${e.average_accuracy}%
                    </span>
                  </td>
                  <td style="padding: var(--space-3);">
                    <div style="display: flex; align-items: center; gap: var(--space-2);">
                      <div style="flex: 1; height: 6px; background: var(--color-border); border-radius: var(--radius-full); width: 60px;">
                        <div style="width: ${e.completion_rate}%; height: 100%; background: var(--color-primary); border-radius: var(--radius-full);"></div>
                      </div>
                      <span style="font-size: 11px; font-weight: 700;">${e.completion_rate}%</span>
                    </div>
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
        
        <!-- Directory Header Controls -->
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-4); flex-wrap: wrap; gap: var(--space-4);">
          <div>
            <h2 class="section-title" style="font-size: var(--font-size-lg); margin: 0;">
              👥 Registered Candidate Directory & 360° Inspector
            </h2>
            <p class="text-secondary" style="font-size: var(--font-size-xs); margin: 0;">
              Click any candidate to inspect their complete test attempts, subject mastery, and manage account.
            </p>
          </div>

          <div style="display: flex; gap: var(--space-2); align-items: center; flex-wrap: wrap;">
            <!-- Export CSV Button -->
            <button class="btn btn-sm btn-secondary" id="btn-export-candidates-csv" title="Download all candidates as CSV">
              📥 Export CSV
            </button>

            <!-- Search Bar -->
            <div style="display: flex; gap: var(--space-2); min-width: 240px;">
              <input 
                type="text" 
                class="form-input" 
                id="admin-candidate-search" 
                placeholder="Search name or email..." 
                value="${Utils.escapeHtml(this.state.candidatesSearch)}"
                style="padding: var(--space-2) var(--space-3); font-size: var(--font-size-sm);"
              >
              <button class="btn btn-sm btn-primary" id="btn-search-candidates">🔍</button>
            </div>
          </div>
        </div>

        <div class="history-table-wrapper">
          <table class="table" style="width: 100%; border-collapse: collapse;">
            <thead>
              <tr style="text-align: left; border-bottom: 2px solid var(--color-border); font-size: var(--font-size-xs); color: var(--color-text-secondary);">
                <th style="padding: var(--space-3);">Candidate</th>
                <th style="padding: var(--space-3);">Target Exam</th>
                <th style="padding: var(--space-3);">Auth Provider</th>
                <th style="padding: var(--space-3);">Tests Taken</th>
                <th style="padding: var(--space-3);">Questions Solved</th>
                <th style="padding: var(--space-3);">Overall Accuracy</th>
                <th style="padding: var(--space-3);">Registered</th>
                <th style="padding: var(--space-3); text-align: right;">Action</th>
              </tr>
            </thead>
            <tbody>
              ${list.length === 0 ? `
                <tr><td colspan="8" style="text-align: center; padding: var(--space-8); color: var(--color-text-secondary);">No candidate accounts found matching your search.</td></tr>
              ` : list.map(c => `
                <tr class="candidate-row-item" data-user-id="${Utils.escapeHtml(c.user_id)}" style="border-bottom: 1px solid var(--color-border); font-size: var(--font-size-sm); cursor: pointer; transition: background 0.15s ease;">
                  <td style="padding: var(--space-3);">
                    <div style="display: flex; align-items: center; gap: var(--space-3);">
                      <div style="width: 34px; height: 34px; border-radius: 50%; background: linear-gradient(135deg, var(--color-primary), var(--color-accent)); color: white; display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 14px; flex-shrink: 0;">
                        ${Utils.escapeHtml(c.name ? c.name.charAt(0).toUpperCase() : 'C')}
                      </div>
                      <div>
                        <div style="font-weight: 700; color: var(--color-text);">${Utils.escapeHtml(c.name)}</div>
                        <div style="font-size: var(--font-size-xs); color: var(--color-text-secondary);">${Utils.escapeHtml(c.email)}</div>
                      </div>
                    </div>
                  </td>
                  <td style="padding: var(--space-3);">
                    <span class="badge" style="font-size: 10px;">${c.target_exam || 'General Track'}</span>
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
                  <td style="padding: var(--space-3); text-align: right;">
                    <button class="btn btn-xs btn-primary btn-view-candidate-360" data-user-id="${Utils.escapeHtml(c.user_id)}" style="font-weight: 700;">
                      👤 View 360°
                    </button>
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>

        <!-- Pagination Controls -->
        <div style="display: flex; justify-content: space-between; align-items: center; margin-top: var(--space-4); flex-wrap: wrap; gap: var(--space-2);">
          <span style="font-size: var(--font-size-xs); color: var(--color-text-secondary);">
            Page ${page} of ${totalPages} (${totalCount} candidates)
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
              Unified real-time feed of exam simulations and practice drills. Click "Inspect" to view questions & answers.
            </p>
          </div>
          <span class="badge badge-success" style="font-size: 11px;">● Real-Time Telemetry</span>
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
                <th style="padding: var(--space-3); text-align: right;">Audit</th>
              </tr>
            </thead>
            <tbody>
              ${feed.length === 0 ? `
                <tr><td colspan="8" style="text-align: center; padding: var(--space-8);">No candidate activity events recorded yet.</td></tr>
              ` : feed.map(ev => `
                <tr style="border-bottom: 1px solid var(--color-border); font-size: var(--font-size-sm);">
                  <td style="padding: var(--space-3);">
                    <strong style="color: var(--color-text); cursor: pointer;" class="live-feed-user-link" data-user-id="${Utils.escapeHtml(ev.user_id)}">
                      ${Utils.escapeHtml(ev.user_name)} ↗
                    </strong>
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
                  <td style="padding: var(--space-3); text-align: right;">
                    <button class="btn btn-xs btn-secondary btn-inspect-session" data-session-id="${Utils.escapeHtml(ev.session_id)}" title="Inspect question audit">
                      🔍 Inspect
                    </button>
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      </div>
    `;
  },

  /* ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
     CANDIDATE 360° DRAWER MODAL (Feature F14)
     ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ */
  async openCandidateDrawer(userId) {
    const container = document.getElementById('candidate-360-modal-container');
    if (!container) return;

    Utils.showLoading('Candidate 360', 'Fetching candidate history & telemetry...');
    try {
      const data = await API.getAdminCandidateDetail(userId, this.state.adminKey);
      this.state.selectedCandidateDetail = data;
      Utils.hideLoading();
      this.renderCandidateDrawerContent();
    } catch (err) {
      Utils.hideLoading();
      Utils.toast(`Failed to load candidate: ${err.message}`, 'error');
    }
  },

  renderCandidateDrawerContent() {
    const container = document.getElementById('candidate-360-modal-container');
    const c = this.state.selectedCandidateDetail;
    if (!container || !c) return;

    const initial = c.name ? c.name.charAt(0).toUpperCase() : 'C';
    const filter = this.state.candidateHistoryFilter || 'all';
    const filteredSessions = (c.sessions || []).filter(s => {
      if (filter === 'simulation') return s.mode === 'simulation';
      if (filter === 'practice') return s.mode === 'practice' || s.mode === 'rank_climb';
      return true;
    });

    const hours = Math.floor((c.total_time_spent_seconds || 0) / 3600);
    const mins = Math.floor(((c.total_time_spent_seconds || 0) % 3600) / 60);
    const studyTimeFormatted = hours > 0 ? `${hours}h ${mins}m` : `${mins}m`;

    container.innerHTML = `
      <div class="modal-backdrop" id="candidate-drawer-backdrop" style="display: flex; z-index: var(--z-modal-backdrop); align-items: stretch; justify-content: flex-end;">
        <div class="modal animate-slide-in-right" style="width: 100%; max-width: 820px; height: 100vh; max-height: 100vh; border-radius: 0; padding: 0; display: flex; flex-direction: column; overflow: hidden; background: var(--color-bg);">
          
          <!-- Drawer Header -->
          <div style="padding: var(--space-5); background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%); color: #ffffff; display: flex; justify-content: space-between; align-items: flex-start; border-bottom: 1px solid var(--color-border); flex-shrink: 0;">
            <div style="display: flex; align-items: center; gap: var(--space-4);">
              <div style="width: 54px; height: 54px; border-radius: 50%; background: linear-gradient(135deg, #3b82f6, #ec4899); color: white; display: flex; align-items: center; justify-content: center; font-size: 24px; font-weight: 800; box-shadow: var(--shadow-md); flex-shrink: 0;">
                ${initial}
              </div>
              <div>
                <div style="display: flex; align-items: center; gap: var(--space-2); flex-wrap: wrap;">
                  <h2 style="font-size: var(--font-size-xl); font-weight: 800; color: #ffffff; margin: 0;">
                    ${Utils.escapeHtml(c.name)}
                  </h2>
                  <span class="badge" style="background: rgba(59, 130, 246, 0.3); color: #93c5fd; font-size: 11px;">
                    ${c.rank_title}
                  </span>
                </div>
                <div style="font-size: var(--font-size-xs); color: #94a3b8; margin-top: 2px;">
                  📧 ${Utils.escapeHtml(c.email)} · ID: <code>${c.user_id}</code>
                </div>
              </div>
            </div>

            <button type="button" class="btn btn-ghost btn-sm" id="close-candidate-drawer" style="color: #ffffff; font-size: 20px; line-height: 1;">✕</button>
          </div>

          <!-- Drawer Body (Scrollable) -->
          <div style="padding: var(--space-6); overflow-y: auto; flex: 1; display: flex; flex-direction: column; gap: var(--space-6);">
            
            <!-- Quick Meta Badges & Admin Action Buttons -->
            <div class="card" style="padding: var(--space-4); background: var(--color-bg-alt); display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: var(--space-3);">
              <div style="display: flex; gap: var(--space-2); flex-wrap: wrap; align-items: center;">
                <span class="badge badge-primary" style="font-size: 11px;">🎯 Target: ${c.target_exam_title || c.target_exam || 'General'}</span>
                <span class="badge ${c.auth_provider === 'google' ? 'badge-accent' : 'badge-secondary'}" style="font-size: 11px;">
                  ${c.auth_provider === 'google' ? '🔴 Google Account' : '🔑 Email/Pass'}
                </span>
                <span class="badge badge-secondary" style="font-size: 11px;">🗣️ Lang: ${c.preferred_language.toUpperCase()}</span>
                <span class="badge badge-success" style="font-size: 11px;">⚡ ${c.total_xp} Total XP</span>
              </div>

              <div style="display: flex; gap: var(--space-2); flex-wrap: wrap;">
                <button class="btn btn-xs btn-secondary" id="btn-admin-reset-pwd" data-user-id="${c.user_id}">
                  🔐 Reset Password
                </button>
                <button class="btn btn-xs btn-secondary" id="btn-admin-change-exam" data-user-id="${c.user_id}">
                  🎯 Change Target Exam
                </button>
                <button class="btn btn-xs btn-secondary" id="btn-admin-export-dossier">
                  📥 Export JSON
                </button>
              </div>
            </div>

            <!-- Performance Overview Grid (6 Cards) -->
            <div>
              <h3 class="section-title" style="font-size: var(--font-size-base); margin-bottom: var(--space-3);">
                📊 Performance Analytics & Study Telemetry
              </h3>
              <div class="grid-3" style="gap: var(--space-3);">
                <div class="card stat-card">
                  <div class="stat-value" style="color: var(--color-primary); font-size: var(--font-size-xl);">${c.total_tests_taken}</div>
                  <div class="stat-label">Total Tests Attempted</div>
                  <div style="font-size: 10px; color: var(--color-text-secondary); margin-top: 2px;">
                    ${c.total_simulations} Full Mocks · ${c.total_practice_drills} Drills
                  </div>
                </div>

                <div class="card stat-card">
                  <div class="stat-value" style="color: #059669; font-size: var(--font-size-xl);">${c.overall_accuracy_percentage}%</div>
                  <div class="stat-label">Overall Accuracy</div>
                  <div style="font-size: 10px; color: var(--color-text-secondary); margin-top: 2px;">
                    ${c.total_correct} Correct / ${c.total_questions_solved} Solved
                  </div>
                </div>

                <div class="card stat-card">
                  <div class="stat-value" style="color: var(--color-accent); font-size: var(--font-size-xl);">${studyTimeFormatted}</div>
                  <div class="stat-label">Total Test Time Spent</div>
                  <div style="font-size: 10px; color: var(--color-text-secondary); margin-top: 2px;">
                    Best Streak: ${c.all_time_best_streak} in a row
                  </div>
                </div>

                <div class="card stat-card">
                  <div class="stat-value" style="color: #7c3aed; font-size: var(--font-size-xl);">${c.average_score}</div>
                  <div class="stat-label">Average Score</div>
                  <div style="font-size: 10px; color: var(--color-text-secondary); margin-top: 2px;">
                    All sessions combined
                  </div>
                </div>

                <div class="card stat-card">
                  <div class="stat-value" style="color: #d97706; font-size: var(--font-size-xl);">${c.best_score}</div>
                  <div class="stat-label">Highest Score Achieved</div>
                  <div style="font-size: 10px; color: var(--color-text-secondary); margin-top: 2px;">
                    Personal record
                  </div>
                </div>

                <div class="card stat-card">
                  <div class="stat-value" style="color: #dc2626; font-size: var(--font-size-xl);">${c.total_wrong}</div>
                  <div class="stat-label">Wrong Answers Count</div>
                  <div style="font-size: 10px; color: var(--color-text-secondary); margin-top: 2px;">
                    Opportunities for revision
                  </div>
                </div>
              </div>
            </div>

            <!-- Subject Mastery Section -->
            ${c.subject_mastery && c.subject_mastery.length > 0 ? `
              <div>
                <h3 class="section-title" style="font-size: var(--font-size-base); margin-bottom: var(--space-3);">
                  🧠 Subject & Domain Mastery Breakdown
                </h3>
                <div style="display: flex; flex-direction: column; gap: var(--space-3);">
                  ${c.subject_mastery.map(s => `
                    <div style="padding: var(--space-3); background: var(--color-bg-alt); border-radius: var(--radius-md);">
                      <div style="display: flex; justify-content: space-between; align-items: center; font-size: var(--font-size-xs); margin-bottom: 4px;">
                        <strong style="color: var(--color-text);">${Utils.escapeHtml(s.subject)}</strong>
                        <span style="font-weight: 700; color: ${s.accuracy_percentage >= 70 ? '#059669' : (s.accuracy_percentage >= 50 ? '#d97706' : '#dc2626')};">
                          ${s.accuracy_percentage}% (${s.correct}/${s.attempted} correct)
                        </span>
                      </div>
                      <div style="height: 6px; background: var(--color-border); border-radius: var(--radius-full); overflow: hidden;">
                        <div style="width: ${s.accuracy_percentage}%; height: 100%; background: ${s.accuracy_percentage >= 70 ? '#10b981' : (s.accuracy_percentage >= 50 ? '#f59e0b' : '#ef4444')};"></div>
                      </div>
                    </div>
                  `).join('')}
                </div>
              </div>
            ` : ''}

            <!-- Chronological Session History Section -->
            <div>
              <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-3); flex-wrap: wrap; gap: var(--space-2);">
                <h3 class="section-title" style="font-size: var(--font-size-base); margin: 0;">
                  📋 Complete Examination & Drill History (${c.sessions.length})
                </h3>

                <div style="display: flex; gap: 4px;">
                  <button class="btn btn-xs ${filter === 'all' ? 'btn-primary' : 'btn-secondary'} btn-filter-drawer-sessions" data-filter="all">All</button>
                  <button class="btn btn-xs ${filter === 'simulation' ? 'btn-primary' : 'btn-secondary'} btn-filter-drawer-sessions" data-filter="simulation">Mocks (${c.total_simulations})</button>
                  <button class="btn btn-xs ${filter === 'practice' ? 'btn-primary' : 'btn-secondary'} btn-filter-drawer-sessions" data-filter="practice">Drills (${c.total_practice_drills})</button>
                </div>
              </div>

              <div class="history-table-wrapper" style="max-height: 360px; overflow-y: auto;">
                <table class="table" style="width: 100%; border-collapse: collapse; font-size: var(--font-size-xs);">
                  <thead>
                    <tr style="border-bottom: 2px solid var(--color-border); color: var(--color-text-secondary); text-align: left;">
                      <th style="padding: var(--space-2);">Exam Title</th>
                      <th style="padding: var(--space-2);">Mode</th>
                      <th style="padding: var(--space-2);">Score / Marks</th>
                      <th style="padding: var(--space-2);">Accuracy</th>
                      <th style="padding: var(--space-2);">Date</th>
                      <th style="padding: var(--space-2); text-align: right;">Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    ${filteredSessions.length === 0 ? `
                      <tr><td colspan="6" style="text-align: center; padding: var(--space-6);">No test sessions found under this filter.</td></tr>
                    ` : filteredSessions.map(s => `
                      <tr style="border-bottom: 1px solid var(--color-border);">
                        <td style="padding: var(--space-2); font-weight: 700; color: var(--color-text);">
                          ${Utils.escapeHtml(s.exam_title)}
                          ${s.topic ? `<div style="font-size: 10px; color: var(--color-text-secondary); font-weight: normal;">Topic: ${Utils.escapeHtml(s.topic)}</div>` : ''}
                        </td>
                        <td style="padding: var(--space-2);">
                          <span class="badge ${s.mode === 'simulation' ? 'badge-accent' : (s.mode === 'rank_climb' ? 'badge-warning' : 'badge-primary')}" style="font-size: 9px;">
                            ${s.mode === 'simulation' ? '⏱️ Mock' : (s.mode === 'rank_climb' ? '🏆 Rank' : '⚡ Drill')}
                          </span>
                        </td>
                        <td style="padding: var(--space-2); font-weight: 800; color: var(--color-primary);">
                          ${s.score.toFixed(1)} / ${s.total_marks.toFixed(0)}
                        </td>
                        <td style="padding: var(--space-2);">
                          <span class="badge ${s.accuracy_percentage >= 65 ? 'badge-success' : 'badge-warning'}" style="font-size: 10px;">
                            ${s.accuracy_percentage}%
                          </span>
                        </td>
                        <td style="padding: var(--space-2); color: var(--color-text-secondary);">
                          ${new Date(s.started_at).toLocaleDateString()}
                        </td>
                        <td style="padding: var(--space-2); text-align: right;">
                          <div style="display: flex; gap: 4px; justify-content: flex-end;">
                            <button class="btn btn-xs btn-primary btn-inspect-session" data-session-id="${s.session_id}" title="Inspect full test report">
                              🔍 Inspect
                            </button>
                            <button class="btn btn-xs btn-danger btn-delete-session" data-session-id="${s.session_id}" title="Delete session">
                              🗑️
                            </button>
                          </div>
                        </td>
                      </tr>
                    `).join('')}
                  </tbody>
                </table>
              </div>
            </div>

          </div>

          <!-- Drawer Footer -->
          <div style="padding: var(--space-4); background: var(--color-bg-alt); border-top: 1px solid var(--color-border); display: flex; justify-content: flex-end; flex-shrink: 0;">
            <button type="button" class="btn btn-secondary btn-sm" id="btn-close-candidate-drawer-footer">
              Close Dossier
            </button>
          </div>

        </div>
      </div>
    `;

    this.bindCandidateDrawerEvents();
  },

  bindCandidateDrawerEvents() {
    const container = document.getElementById('candidate-360-modal-container');
    const c = this.state.selectedCandidateDetail;
    if (!container || !c) return;

    const closeDrawer = () => {
      container.innerHTML = '';
    };

    container.querySelector('#close-candidate-drawer')?.addEventListener('click', closeDrawer);
    container.querySelector('#btn-close-candidate-drawer-footer')?.addEventListener('click', closeDrawer);
    container.querySelector('#candidate-drawer-backdrop')?.addEventListener('click', (e) => {
      if (e.target.id === 'candidate-drawer-backdrop') closeDrawer();
    });

    // History filter buttons
    container.querySelectorAll('.btn-filter-drawer-sessions').forEach(btn => {
      btn.addEventListener('click', (e) => {
        this.state.candidateHistoryFilter = e.currentTarget.dataset.filter;
        this.renderCandidateDrawerContent();
      });
    });

    // Inspect Session from drawer
    container.querySelectorAll('.btn-inspect-session').forEach(btn => {
      btn.addEventListener('click', (e) => {
        const sid = e.currentTarget.dataset.sessionId;
        if (sid) this.openSessionAudit(sid);
      });
    });

    // Delete Session from drawer
    container.querySelectorAll('.btn-delete-session').forEach(btn => {
      btn.addEventListener('click', async (e) => {
        const sid = e.currentTarget.dataset.sessionId;
        if (!sid) return;
        if (!confirm(`Are you sure you want to delete test session ${sid}? This cannot be undone.`)) return;

        try {
          await API.adminDeleteSession(sid, this.state.adminKey);
          Utils.toast('Session deleted successfully.', 'success');
          await this.openCandidateDrawer(c.user_id);
        } catch (err) {
          Utils.toast(`Failed to delete session: ${err.message}`, 'error');
        }
      });
    });

    // Admin Reset Password
    container.querySelector('#btn-admin-reset-pwd')?.addEventListener('click', async () => {
      const newPwd = prompt(`Enter new password for ${c.name} (min 6 characters):`);
      if (!newPwd) return;
      if (newPwd.length < 6) {
        alert('Password must be at least 6 characters.');
        return;
      }

      try {
        await API.adminResetCandidatePassword(c.user_id, newPwd, this.state.adminKey);
        Utils.toast(`Password for ${c.name} updated successfully.`, 'success');
      } catch (err) {
        Utils.toast(`Password reset failed: ${err.message}`, 'error');
      }
    });

    // Admin Change Target Exam
    container.querySelector('#btn-admin-change-exam')?.addEventListener('click', async () => {
      const exams = [
        'gsssb_staff_nurse',
        'gpsc_class_1_2',
        'gpssb_talati',
        'gujarat_police_lrd',
        'tat_tet',
        'phc_staff_nurse_gujarat',
        'gmers_staff_nurse',
        'civil_hospital_staff_nurse_gujarat',
        'nuhm_urban_health_gujarat',
        'gpssb_fhw_anm',
        'amc_smc_staff_nurse',
        'nhm_gujarat_cho',
        'aiims_norcet',
        'rrb_staff_nurse',
        'esic_nursing_officer',
      ];
      const selected = prompt(`Enter new target exam ID for ${c.name}:\nAvailable: ${exams.join(', ')}`, c.target_exam || 'gsssb_staff_nurse');
      if (!selected) return;

      try {
        await API.adminUpdateCandidateTargetExam(c.user_id, selected.trim(), this.state.adminKey);
        Utils.toast(`Target exam updated to ${selected}.`, 'success');
        await this.openCandidateDrawer(c.user_id);
      } catch (err) {
        Utils.toast(`Target exam update failed: ${err.message}`, 'error');
      }
    });

    // Export JSON Dossier
    container.querySelector('#btn-admin-export-dossier')?.addEventListener('click', () => {
      const jsonStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(c, null, 2));
      const downloadAnchor = document.createElement('a');
      downloadAnchor.setAttribute("href", jsonStr);
      downloadAnchor.setAttribute("download", `candidate_${c.user_id}_dossier.json`);
      document.body.appendChild(downloadAnchor);
      downloadAnchor.click();
      downloadAnchor.remove();
      Utils.toast('Candidate dossier exported.', 'success');
    });
  },

  /* ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
     SESSION QUESTION INSPECTOR AUDIT MODAL (Feature F14)
     ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ */
  async openSessionAudit(sessionId) {
    const container = document.getElementById('session-audit-modal-container');
    if (!container) return;

    Utils.showLoading('Session Audit', 'Loading question breakdown & explanations...');
    try {
      const audit = await API.getAdminSessionInspection(sessionId, this.state.adminKey);
      this.state.selectedSessionAudit = audit;
      Utils.hideLoading();
      this.renderSessionAuditModalContent();
    } catch (err) {
      Utils.hideLoading();
      Utils.toast(`Failed to load session audit: ${err.message}`, 'error');
    }
  },

  renderSessionAuditModalContent() {
    const container = document.getElementById('session-audit-modal-container');
    const a = this.state.selectedSessionAudit;
    if (!container || !a) return;

    const questions = a.questions || [];

    container.innerHTML = `
      <div class="modal-backdrop" id="session-audit-backdrop" style="display: flex; z-index: calc(var(--z-modal-backdrop) + 10); align-items: center; justify-content: center; padding: var(--space-4);">
        <div class="modal animate-fade-in" style="width: 100%; max-width: 900px; max-height: 90vh; display: flex; flex-direction: column; overflow: hidden; padding: 0;">
          
          <!-- Header Banner -->
          <div style="padding: var(--space-5); background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%); color: #ffffff; display: flex; justify-content: space-between; align-items: flex-start; border-bottom: 1px solid var(--color-border); flex-shrink: 0;">
            <div>
              <div style="display: flex; align-items: center; gap: var(--space-2); margin-bottom: 4px;">
                <span class="badge ${a.mode === 'simulation' ? 'badge-accent' : 'badge-primary'}" style="font-size: 10px;">
                  ${a.mode === 'simulation' ? '⏱️ Simulation Mock' : '⚡ Practice Drill'}
                </span>
                <span class="badge ${a.status === 'Completed' || a.status === 'Submitted' ? 'badge-success' : 'badge-secondary'}" style="font-size: 10px;">
                  ${a.status}
                </span>
              </div>
              <h2 style="font-size: var(--font-size-lg); font-weight: 800; color: #ffffff; margin: 0;">
                ${Utils.escapeHtml(a.exam_title)}
              </h2>
              <p style="font-size: var(--font-size-xs); color: #94a3b8; margin: 2px 0 0;">
                Candidate: <strong>${Utils.escapeHtml(a.user_name)}</strong> (${Utils.escapeHtml(a.user_email)}) · Session: <code>${a.session_id}</code>
              </p>
            </div>

            <button type="button" class="btn btn-ghost btn-sm" id="close-session-audit" style="color: #ffffff; font-size: 20px; line-height: 1;">✕</button>
          </div>

          <!-- Score Card Strip -->
          <div style="padding: var(--space-3) var(--space-5); background: var(--color-bg-alt); border-bottom: 1px solid var(--color-border); display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: var(--space-3); flex-shrink: 0; font-size: var(--font-size-xs);">
            <div>Score: <strong style="font-size: 14px; color: var(--color-primary);">${a.score.toFixed(1)} / ${a.total_marks.toFixed(0)}</strong></div>
            <div>Accuracy: <strong style="color: ${a.accuracy_percentage >= 70 ? '#059669' : '#d97706'}; font-size: 14px;">${a.accuracy_percentage}%</strong></div>
            <div>Correct: <strong style="color: #059669;">${a.correct_count}</strong> · Wrong: <strong style="color: #dc2626;">${a.wrong_count}</strong> · Skipped: <strong>${a.unattempted_count}</strong></div>
            <div>Questions: <strong>${a.total_questions}</strong></div>
          </div>

          <!-- Question-by-Question List (Scrollable) -->
          <div style="padding: var(--space-6); overflow-y: auto; flex: 1; display: flex; flex-direction: column; gap: var(--space-6);">
            ${questions.length === 0 ? `
              <div style="text-align: center; padding: var(--space-12); color: var(--color-text-secondary);">
                No question items found in this session record.
              </div>
            ` : questions.map(q => {
              const opts = q.options || [];
              return `
                <div class="card" style="padding: var(--space-5); border-left: 4px solid ${q.is_correct === true ? '#10b981' : (q.is_correct === false ? '#ef4444' : '#94a3b8')};">
                  
                  <!-- Question Meta Bar -->
                  <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-3); flex-wrap: wrap; gap: var(--space-2);">
                    <div style="display: flex; align-items: center; gap: var(--space-2);">
                      <span style="font-weight: 800; font-size: var(--font-size-sm); color: var(--color-text);">Q${q.index}</span>
                      <span class="badge badge-secondary" style="font-size: 10px;">${Utils.escapeHtml(q.subject)}</span>
                      ${q.topic ? `<span class="badge" style="font-size: 10px;">${Utils.escapeHtml(q.topic)}</span>` : ''}
                    </div>

                    <div>
                      ${q.is_correct === true ? `
                        <span class="badge badge-success" style="font-size: 11px; font-weight: 700;">✅ Correct (+Marks)</span>
                      ` : (q.is_correct === false ? `
                        <span class="badge badge-danger" style="font-size: 11px; font-weight: 700; background: rgba(239, 68, 68, 0.15); color: #dc2626;">❌ Incorrect (-Penalty)</span>
                      ` : `
                        <span class="badge" style="font-size: 11px;">⚪ Unattempted</span>
                      `)}
                    </div>
                  </div>

                  <!-- Question Text -->
                  <p style="font-size: var(--font-size-base); font-weight: 700; color: var(--color-text); line-height: 1.6; margin-bottom: var(--space-4);">
                    ${Utils.escapeHtml(q.question_text)}
                  </p>

                  <!-- Options Grid -->
                  <div style="display: grid; grid-template-columns: 1fr 1fr; gap: var(--space-3); margin-bottom: var(--space-4);">
                    ${opts.map(opt => {
                      const optId = String(opt.id || '').toUpperCase();
                      const isCandidateSelected = (optId === q.selected_option_id);
                      const isOfficialCorrect = (optId === q.correct_option_id);

                      let bg = 'var(--color-bg-alt)';
                      let border = '1px solid var(--color-border)';
                      let tag = '';

                      if (isOfficialCorrect) {
                        bg = 'rgba(16, 185, 129, 0.1)';
                        border = '2px solid #10b981';
                        tag = '<span style="color: #059669; font-weight: 800; font-size: 10px; margin-left: 6px;">✓ Official Correct</span>';
                      }

                      if (isCandidateSelected && !isOfficialCorrect) {
                        bg = 'rgba(239, 68, 68, 0.1)';
                        border = '2px solid #ef4444';
                        tag = '<span style="color: #dc2626; font-weight: 800; font-size: 10px; margin-left: 6px;">✗ Candidate Answer</span>';
                      } else if (isCandidateSelected && isOfficialCorrect) {
                        tag += ' <span style="color: #059669; font-weight: 800; font-size: 10px; margin-left: 4px;">(Candidate Selected)</span>';
                      }

                      return `
                        <div style="padding: var(--space-3); border-radius: var(--radius-md); background: ${bg}; border: ${border}; font-size: var(--font-size-xs); line-height: 1.4;">
                          <strong style="color: var(--color-text); margin-right: 4px;">${optId}.</strong>
                          <span>${Utils.escapeHtml(opt.text || opt.option_text || '')}</span>
                          ${tag}
                        </div>
                      `;
                    }).join('')}
                  </div>

                  <!-- AI Explanation Callout -->
                  ${q.explanation ? `
                    <div style="padding: var(--space-3); background: rgba(59, 130, 246, 0.08); border-left: 3px solid var(--color-primary); border-radius: 0 var(--radius-md) var(--radius-md) 0; font-size: var(--font-size-xs); color: var(--color-text-secondary); line-height: 1.5;">
                      <strong style="color: var(--color-primary);">💡 Detailed Solution & Explanation:</strong><br>
                      ${Utils.escapeHtml(q.explanation)}
                    </div>
                  ` : ''}

                </div>
              `;
            }).join('')}
          </div>

          <!-- Footer -->
          <div style="padding: var(--space-4); background: var(--color-bg-alt); border-top: 1px solid var(--color-border); display: flex; justify-content: flex-end; flex-shrink: 0;">
            <button type="button" class="btn btn-secondary btn-sm" id="btn-close-session-audit-footer">
              Close Audit Review
            </button>
          </div>

        </div>
      </div>
    `;

    const closeAudit = () => {
      container.innerHTML = '';
    };

    container.querySelector('#close-session-audit')?.addEventListener('click', closeAudit);
    container.querySelector('#btn-close-session-audit-footer')?.addEventListener('click', closeAudit);
    container.querySelector('#session-audit-backdrop')?.addEventListener('click', (e) => {
      if (e.target.id === 'session-audit-backdrop') closeAudit();
    });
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

    // 7. Export Candidates CSV Button
    outlet.querySelector('#btn-export-candidates-csv')?.addEventListener('click', () => {
      const exportUrl = API.getAdminCandidatesCSVUrl(this.state.adminKey);
      window.open(exportUrl, '_blank');
      Utils.toast('Downloading candidate directory CSV...', 'info');
    });

    // 8. Open Candidate 360 Drawer on Row or Button Click
    outlet.querySelectorAll('.btn-view-candidate-360').forEach(btn => {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        const uid = e.currentTarget.dataset.userId;
        if (uid) this.openCandidateDrawer(uid);
      });
    });

    outlet.querySelectorAll('.candidate-row-item').forEach(row => {
      row.addEventListener('click', (e) => {
        const uid = row.dataset.userId;
        if (uid) this.openCandidateDrawer(uid);
      });
    });

    // 9. Inspect Session from Live Feed or Table
    outlet.querySelectorAll('.btn-inspect-session').forEach(btn => {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        const sid = e.currentTarget.dataset.sessionId;
        if (sid) this.openSessionAudit(sid);
      });
    });

    outlet.querySelectorAll('.live-feed-user-link').forEach(link => {
      link.addEventListener('click', (e) => {
        e.stopPropagation();
        const uid = link.dataset.userId;
        if (uid) this.openCandidateDrawer(uid);
      });
    });
  },
};
