/**
 * Practice summary page
 */
const PracticeSummaryPage = {
  async render(outlet, params) {
    const { examId, sessionId } = params;
    let summary;

    const cached = sessionStorage.getItem(`prac_summary_${sessionId}`);
    if (cached) {
      summary = JSON.parse(cached);
    } else {
      throw new Error('Practice summary not found.');
    }

    const accuracy = summary.accuracy_percentage || 0;

    outlet.innerHTML = `
      <div class="container page-wrapper animate-fade-in">
        ${Utils.renderBreadcrumb([
          { label: 'Home', href: '#/' },
          { label: 'Practice Summary' },
        ])}

        <div class="report-header">
          <div class="report-score-circle" style="--score-deg: ${Math.min(360, (accuracy / 100) * 360)}deg">
            <span class="report-score-value">${Utils.formatPercent(accuracy)}</span>
          </div>
          <h1 class="report-title">Practice Complete!</h1>
          <p class="text-secondary">${Utils.escapeHtml(summary.subject)}${summary.topic ? ` · ${Utils.escapeHtml(summary.topic)}` : ''}</p>
        </div>

        <div class="stats-grid mb-8">
          <div class="stat-card">
            <div class="stat-value">${summary.attempted_count}/${summary.total_questions}</div>
            <div class="stat-label">Attempted</div>
          </div>
          <div class="stat-card">
            <div class="stat-value text-success">${summary.correct_count}</div>
            <div class="stat-label">Correct</div>
          </div>
          <div class="stat-card">
            <div class="stat-value text-danger">${summary.wrong_count}</div>
            <div class="stat-label">Wrong</div>
          </div>
          <div class="stat-card">
            <div class="stat-value">${Utils.formatMarks(summary.final_score)}</div>
            <div class="stat-label">Final Score</div>
          </div>
          <div class="stat-card">
            <div class="stat-value">🔥 ${summary.max_streak || 0}</div>
            <div class="stat-label">Best Streak</div>
          </div>
        </div>

        <div class="flex gap-4 justify-center flex-wrap">
          <button class="btn btn-primary btn-lg" onclick="Router.navigate('/review/${sessionId}')">
            🔍 Review All Questions & Solutions
          </button>
          <button class="btn btn-accent btn-lg" onclick="Router.navigate('/dashboard')">
            📊 View Performance Dashboard
          </button>
          <button class="btn btn-secondary btn-lg" onclick="Router.navigate('/exam/${examId}/practice/setup')">
            Practice Again
          </button>
        </div>
      </div>`;
  },
};
