/**
 * Simulation report page
 */
const SimulationReportPage = {
  async render(outlet, params) {
    const { examId, sessionId } = params;
    let report;

    const cached = sessionStorage.getItem(`report_${sessionId}`);
    if (cached) {
      report = JSON.parse(cached);
    } else {
      try {
        report = await API.getReport(sessionId);
        sessionStorage.setItem(`report_${sessionId}`, JSON.stringify(report));
      } catch (err) {
        throw new Error(`Report not found: ${err.message}`);
      }
    }

    const scoreDeg = Math.min(360, (report.percentage / 100) * 360);
    const passed = report.percentage >= 40;

    outlet.innerHTML = `
      <div class="container page-wrapper animate-fade-in">
        ${Utils.renderBreadcrumb([
          { label: 'Home', href: '#/' },
          { label: report.title || 'Exam', href: `#/exam/${examId}` },
          { label: 'Report Card' },
        ])}

        <div class="report-header">
          <div class="report-score-circle" style="--score-deg: ${scoreDeg}deg">
            <span class="report-score-value">${Utils.formatPercent(report.percentage)}</span>
          </div>
          <h1 class="report-title">${Utils.escapeHtml(report.title || 'Exam Report')}</h1>
          <p class="text-secondary">Session: ${Utils.escapeHtml(report.session_id)}</p>
          <span class="badge ${passed ? 'badge-success' : 'badge-danger'} mt-4" style="font-size: var(--font-size-sm); padding: var(--space-2) var(--space-4)">
            ${passed ? '✓ Passed' : '✗ Below Pass Mark (40%)'}
          </span>
        </div>

        <div class="stats-grid mb-8">
          <div class="stat-card">
            <div class="stat-value text-success">${report.correct_count}</div>
            <div class="stat-label">Correct</div>
          </div>
          <div class="stat-card">
            <div class="stat-value text-danger">${report.wrong_count}</div>
            <div class="stat-label">Wrong</div>
          </div>
          <div class="stat-card">
            <div class="stat-value text-muted">${report.unattempted_count}</div>
            <div class="stat-label">Unattempted</div>
          </div>
          <div class="stat-card">
            <div class="stat-value">${Utils.formatMarks(report.marks_obtained)}</div>
            <div class="stat-label">Marks Obtained</div>
          </div>
          <div class="stat-card">
            <div class="stat-value">${Utils.formatMarks(report.total_marks)}</div>
            <div class="stat-label">Total Marks</div>
          </div>
          <div class="stat-card">
            <div class="stat-value">${Utils.formatPercent(report.accuracy_percentage)}</div>
            <div class="stat-label">Accuracy</div>
          </div>
        </div>

        ${report.subject_breakdown?.length ? `
          <div class="card mb-8">
            <div class="card-header">📊 Subject-wise Performance</div>
            <div class="card-body" style="overflow-x: auto">
              <table class="data-table">
                <thead>
                  <tr>
                    <th>Subject</th>
                    <th>Attempted</th>
                    <th>Correct</th>
                    <th>Wrong</th>
                    <th>Marks</th>
                    <th>Accuracy</th>
                  </tr>
                </thead>
                <tbody>
                  ${report.subject_breakdown.map(s => `
                    <tr>
                      <td>${Utils.escapeHtml(s.subject)}</td>
                      <td>${s.attempted}/${s.total_questions}</td>
                      <td class="text-success">${s.correct}</td>
                      <td class="text-danger">${s.wrong}</td>
                      <td>${Utils.formatMarks(s.marks_obtained)}/${Utils.formatMarks(s.total_marks)}</td>
                      <td>${Utils.formatPercent(s.accuracy_percentage)}</td>
                    </tr>
                  `).join('')}
                </tbody>
              </table>
            </div>
          </div>
        ` : ''}

        <div class="card mb-8">
          <div class="card-header flex justify-between items-center">
            <span>📝 Question Review</span>
            <span class="text-muted" style="font-size: var(--font-size-sm); font-weight: 400">
              ${report.questions_evaluation?.length || 0} questions
            </span>
          </div>
          <div class="card-body">
            ${(report.questions_evaluation || []).map((q, i) => {
              let cls = 'unattempted';
              if (q.is_attempted) cls = q.is_correct ? 'correct' : 'wrong';
              return `
                <div class="review-item ${cls}">
                  <p class="review-q-text">Q${i + 1}. ${Utils.escapeHtml(q.question_text)}</p>
                  <div class="review-answers">
                    <span>Your answer: <strong>${q.selected_option_id || '—'}</strong></span>
                    <span>Correct: <strong class="text-success">${q.correct_option_id}</strong></span>
                    <span>Marks: <strong>${Utils.formatMarks(q.marks_awarded)}</strong></span>
                  </div>
                  ${q.explanation ? `
                    <div class="explanation-box mt-4">
                      <div class="explanation-title">Explanation</div>
                      <div class="explanation-text">${Utils.escapeHtml(q.explanation)}</div>
                    </div>
                  ` : ''}
                </div>`;
            }).join('')}
          </div>
        </div>

        <div class="flex gap-4 justify-center flex-wrap">
          <button class="btn btn-accent btn-lg" onclick="Router.navigate('/dashboard')">
            📊 View Performance Dashboard
          </button>
          <button class="btn btn-primary btn-lg" onclick="Router.navigate('/exam/${examId}/simulation/setup')">
            Retake Exam
          </button>
          <button class="btn btn-secondary btn-lg" onclick="Router.navigate('/')">
            Home
          </button>
        </div>
      </div>`;
  },
};
