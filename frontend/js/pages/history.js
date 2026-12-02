/**
 * Candidate Past Test History & Archive page
 */
const HistoryPage = {
  activeFilter: 'all', // 'all' | 'simulation' | 'practice'

  async render(outlet) {
    const userId = Storage.getUserId();
    Utils.showLoading('Loading History', 'Fetching past test records...');

    try {
      const history = await API.getHistory(userId);
      Utils.hideLoading();

      outlet.innerHTML = `
        <div class="container page-wrapper animate-fade-in">
          ${Utils.renderBreadcrumb([
            { label: 'Home', href: '#/' },
            { label: 'Dashboard', href: '#/dashboard' },
            { label: 'Test History Archive' },
          ])}

          <div style="display: flex; justify-content: space-between; align-items: flex-end; flex-wrap: wrap; gap: var(--space-4); margin-bottom: var(--space-6);">
            <div>
              <h1 class="page-title" style="display: flex; align-items: center; gap: var(--space-3);">
                <span>📋 Candidate Test Archive</span>
                <span class="badge badge-accent" style="font-size: 12px;">${history.length} Sessions</span>
              </h1>
              <p class="page-subtitle">
                Review your past mock exams and targeted drills with full question-by-question explanations.
              </p>
            </div>

            <!-- Filter tabs -->
            <div class="filter-tabs" id="history-filter-bar">
              <button class="btn btn-sm ${this.activeFilter === 'all' ? 'btn-primary' : 'btn-secondary'}" data-filter="all">All (${history.length})</button>
              <button class="btn btn-sm ${this.activeFilter === 'simulation' ? 'btn-primary' : 'btn-secondary'}" data-filter="simulation">⏱️ Simulations</button>
              <button class="btn btn-sm ${this.activeFilter === 'practice' ? 'btn-primary' : 'btn-secondary'}" data-filter="practice">⚡ Practice Drills</button>
            </div>
          </div>

          <div class="card" style="padding: 0; overflow: hidden; box-shadow: var(--shadow-md);">
            <div id="history-table-container" class="history-table-wrapper">
              ${this.renderContent(history)}
            </div>
          </div>

        </div>`;

      this.setupListeners(outlet, history);

    } catch (err) {
      Utils.hideLoading();
      outlet.innerHTML = `
        <div class="container page-wrapper text-center">
          <h2>Could not load test history</h2>
          <p class="text-secondary">${err.message}</p>
          <button class="btn btn-primary mt-4" onclick="Router.navigate('/')">Go to Home</button>
        </div>`;
    }
  },

  renderContent(history) {
    if (window.innerWidth <= 640) {
      return this.renderCards(history);
    }
    return this.renderTable(history);
  },

  renderCards(history) {
    const filtered = this.activeFilter === 'all' 
      ? history 
      : history.filter(s => s.mode === this.activeFilter);

    if (filtered.length === 0) {
      return `
        <div style="padding: var(--space-8); text-align: center;">
          <div style="font-size: 32px; margin-bottom: var(--space-2);">📝</div>
          <h3 style="margin-bottom: var(--space-1); font-size: var(--font-size-base);">No tests found</h3>
          <p class="text-secondary" style="font-size: var(--font-size-xs); margin-bottom: var(--space-4);">
            You haven't completed any ${this.activeFilter === 'all' ? '' : this.activeFilter} sessions yet.
          </p>
          <button class="btn btn-primary btn-sm" onclick="Router.navigate('/')">Start a Test</button>
        </div>`;
    }

    return `
      <div class="history-cards-container">
        ${filtered.map(s => {
          const dt = new Date(s.timestamp);
          const dateStr = isNaN(dt.getTime()) ? s.timestamp : dt.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric', hour: '2-digit', minute: '2-digit' });
          const acc = s.accuracy_percentage;
          let badgeClass = 'badge-danger';
          if (acc >= 75) badgeClass = 'badge-success';
          else if (acc >= 50) badgeClass = 'badge-warning';

          return `
            <div class="history-card">
              <div class="history-card-header">
                <span class="history-card-date">📅 ${dateStr}</span>
                <span class="badge" style="background: var(--color-bg-alt); font-size: 11px; font-weight: 600;">
                  ${s.mode === 'simulation' ? '⏱️ Simulation' : '⚡ Drill'}
                </span>
              </div>

              <div>
                <div class="history-card-title">${Utils.escapeHtml(s.exam_title)}</div>
                <div class="history-card-subject">${Utils.escapeHtml(s.subject || 'Full Syllabus Mock')}</div>
              </div>

              <div class="history-card-footer">
                <div class="history-card-score">
                  ${s.score.toFixed(1)} <small>/ ${s.total_marks.toFixed(0)} pts</small>
                </div>
                <div style="display: flex; align-items: center; gap: var(--space-2);">
                  <span class="badge ${badgeClass}" style="font-size: 11px;">
                    ${s.status === 'Pending' || s.status === 'In Progress' ? '⏳ Pending' : `${acc}%`}
                  </span>
                  ${s.status === 'Pending' || s.status === 'In Progress'
                    ? `<button class="btn btn-sm btn-accent" onclick="Router.navigate('/exam/${s.exam_id}/${s.mode === 'simulation' ? 'simulation' : 'practice'}/${s.session_id}')" style="font-size: 11px; padding: 4px 10px; min-height: 32px; font-weight: 700;">
                        ▶ Resume
                       </button>`
                    : `<button class="btn btn-sm btn-primary" onclick="Router.navigate('/review/${s.session_id}')" style="font-size: 11px; padding: 4px 10px; min-height: 32px;">
                        🔍 Review
                       </button>`}
                </div>
              </div>
            </div>
          `;
        }).join('')}
      </div>`;
  },

  renderTable(history) {
    const filtered = this.activeFilter === 'all' 
      ? history 
      : history.filter(s => s.mode === this.activeFilter);

    if (filtered.length === 0) {
      return `
        <div style="padding: var(--space-12); text-align: center;">
          <div style="font-size: 36px; margin-bottom: var(--space-2);">📝</div>
          <h3 style="margin-bottom: var(--space-1);">No tests found</h3>
          <p class="text-secondary" style="font-size: var(--font-size-sm); margin-bottom: var(--space-4);">
            You haven't completed any ${this.activeFilter === 'all' ? '' : this.activeFilter} sessions yet.
          </p>
          <button class="btn btn-primary btn-sm" onclick="Router.navigate('/')">Start a Test</button>
        </div>`;
    }

    return `
      <div style="overflow-x: auto;">
        <table class="report-table" style="margin: 0;">
          <thead>
            <tr>
              <th>Date & Time</th>
              <th>Examination Track</th>
              <th>Mode & Subject</th>
              <th style="text-align: right;">Score</th>
              <th style="text-align: center;">Accuracy</th>
              <th style="text-align: center;">Status</th>
              <th style="text-align: right;">Action</th>
            </tr>
          </thead>
          <tbody>
            ${filtered.map(s => {
              const dt = new Date(s.timestamp);
              const dateStr = isNaN(dt.getTime()) ? s.timestamp : dt.toLocaleString();
              const acc = s.accuracy_percentage;
              let badgeClass = 'badge-danger';
              if (acc >= 75) badgeClass = 'badge-success';
              else if (acc >= 50) badgeClass = 'badge-warning';

              return `
                <tr>
                  <td style="font-size: var(--font-size-xs); color: var(--color-text-secondary); white-space: nowrap;">
                    ${dateStr}
                  </td>
                  <td>
                    <strong style="color: var(--color-text); font-size: var(--font-size-sm);">${s.exam_title}</strong>
                  </td>
                  <td style="font-size: var(--font-size-xs);">
                    <span class="badge" style="background: var(--color-bg-alt); margin-right: 4px;">
                      ${s.mode === 'simulation' ? '⏱️ Simulation' : '⚡ Drill'}
                    </span>
                    ${s.subject || 'Full Paper'}
                  </td>
                  <td style="text-align: right; font-weight: 700;">
                    ${s.score.toFixed(1)} <span style="font-weight: 400; font-size: var(--font-size-xs); color: var(--color-text-secondary);">/ ${s.total_marks.toFixed(0)}</span>
                  </td>
                  <td style="text-align: center;">
                    <span class="badge ${badgeClass}" style="font-size: 11px;">
                      ${acc}%
                    </span>
                  </td>
                  <td style="text-align: center;">
                    <span class="badge" style="font-size: 10px; ${s.status === 'Pending' || s.status === 'In Progress' ? 'background: rgba(245, 158, 11, 0.15); color: #b45309;' : 'background: rgba(16, 185, 129, 0.1); color: #059669;'}">
                      ${s.status === 'Pending' || s.status === 'In Progress' ? '⏳ Pending' : s.status}
                    </span>
                  </td>
                  <td style="text-align: right;">
                    ${s.status === 'Pending' || s.status === 'In Progress'
                      ? `<button class="btn btn-sm btn-accent" onclick="Router.navigate('/exam/${s.exam_id}/${s.mode === 'simulation' ? 'simulation' : 'practice'}/${s.session_id}')" style="font-size: 11px; padding: 4px 10px; font-weight: 700;">
                          ▶ Resume Test
                         </button>`
                      : `<button class="btn btn-sm btn-secondary" onclick="Router.navigate('/review/${s.session_id}')" style="font-size: 11px; padding: 4px 10px;">
                          🔍 Review Paper
                         </button>`}
                  </td>
                </tr>
              `;
            }).join('')}
          </tbody>
        </table>
      </div>`;
  },

  setupListeners(outlet, history) {
    const filterButtons = outlet.querySelectorAll('#history-filter-bar button');
    filterButtons.forEach(btn => {
      btn.addEventListener('click', () => {
        this.activeFilter = btn.dataset.filter;
        filterButtons.forEach(b => {
          b.className = `btn btn-sm ${b.dataset.filter === this.activeFilter ? 'btn-primary' : 'btn-secondary'}`;
        });
        const container = outlet.querySelector('#history-table-container');
        container.innerHTML = this.renderContent(history);
      });
    });

    let resizeTimer;
    window.addEventListener('resize', () => {
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(() => {
        const container = outlet.querySelector('#history-table-container');
        if (container) {
          container.innerHTML = this.renderContent(history);
        }
      }, 150);
    });
  },
};
