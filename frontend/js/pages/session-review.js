/**
 * Session Review Page — Full Question-by-Question Paper Review with Solutions
 */
const SessionReviewPage = {
  currentFilter: 'all', // 'all' | 'correct' | 'wrong' | 'unattempted'

  async render(outlet, params = {}) {
    const sessionId = params.sessionId;
    if (!sessionId) {
      Router.navigate('/history');
      return;
    }

    Utils.showLoading('Loading Paper Review', 'Fetching test questions, candidate choices, and solutions...');

    try {
      const data = await API.getSessionReview(sessionId);
      Utils.hideLoading();

      outlet.innerHTML = `
        <div class="container page-wrapper animate-fade-in">
          ${Utils.renderBreadcrumb([
            { label: 'Home', href: '#/' },
            { label: 'Test History', href: '#/history' },
            { label: 'Paper Review' },
          ])}

          <!-- Header Score Banner -->
          <div class="card" style="background: var(--color-bg-card); padding: var(--space-6); border-radius: var(--radius-lg); margin-bottom: var(--space-6); box-shadow: var(--shadow-md); border-top: 4px solid var(--color-primary);">
            <div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: var(--space-4);">
              <div>
                <div style="display: flex; align-items: center; gap: var(--space-2); margin-bottom: var(--space-1);">
                  <span class="badge badge-primary">${data.mode === 'simulation' ? '⏱️ Mock Simulation' : '⚡ Practice Drill'}</span>
                  <span class="badge" style="background: var(--color-bg-alt); font-size: 11px;">Session: ${data.session_id}</span>
                </div>
                <h1 style="font-size: var(--font-size-2xl); font-weight: 800; color: var(--color-text); margin-bottom: var(--space-1);">
                  ${data.exam_title}
                </h1>
                <p class="text-secondary" style="font-size: var(--font-size-xs); margin: 0;">
                  Attempted on ${new Date(data.started_at).toLocaleString()}
                </p>
              </div>

              <!-- Score Summary Badges -->
              <div class="review-score-grid">
                <div style="text-align: center; padding: var(--space-2) var(--space-3); background: var(--color-bg-alt); border-radius: var(--radius-md);">
                  <div style="font-size: var(--font-size-xs); color: var(--color-text-secondary);">Score</div>
                  <div style="font-size: var(--font-size-xl); font-weight: 800; color: var(--color-primary);">
                    ${data.score.toFixed(1)} <span style="font-size: var(--font-size-xs); font-weight: 400;">/ ${data.total_marks.toFixed(0)}</span>
                  </div>
                </div>
                <div style="text-align: center; padding: var(--space-2) var(--space-3); background: var(--color-bg-alt); border-radius: var(--radius-md);">
                  <div style="font-size: var(--font-size-xs); color: var(--color-text-secondary);">Accuracy</div>
                  <div style="font-size: var(--font-size-xl); font-weight: 800; color: ${data.accuracy_percentage >= 70 ? 'var(--color-success)' : 'var(--color-warning)'};">
                    ${data.accuracy_percentage}%
                  </div>
                </div>
                <div style="text-align: center; padding: var(--space-2) var(--space-3); background: rgba(16, 185, 129, 0.1); border-radius: var(--radius-md);">
                  <div style="font-size: var(--font-size-xs); color: #059669;">Correct</div>
                  <div style="font-size: var(--font-size-xl); font-weight: 800; color: #059669;">${data.correct_count}</div>
                </div>
                <div style="text-align: center; padding: var(--space-2) var(--space-3); background: rgba(239, 68, 68, 0.1); border-radius: var(--radius-md);">
                  <div style="font-size: var(--font-size-xs); color: #dc2626;">Wrong</div>
                  <div style="font-size: var(--font-size-xl); font-weight: 800; color: #dc2626;">${data.wrong_count}</div>
                </div>
                <div style="text-align: center; padding: var(--space-2) var(--space-3); background: var(--color-bg-alt); border-radius: var(--radius-md);">
                  <div style="font-size: var(--font-size-xs); color: var(--color-text-secondary);">Skipped</div>
                  <div style="font-size: var(--font-size-xl); font-weight: 800; color: var(--color-text);">${data.unattempted_count}</div>
                </div>
              </div>
            </div>

            <!-- Filter Buttons -->
            <div class="filter-tabs" style="margin-top: var(--space-6);" id="review-filter-bar">
              <button class="btn btn-sm ${this.currentFilter === 'all' ? 'btn-primary' : 'btn-secondary'}" data-filter="all">All Questions (${data.questions.length})</button>
              <button class="btn btn-sm ${this.currentFilter === 'correct' ? 'btn-primary' : 'btn-secondary'}" data-filter="correct">✅ Correct (${data.correct_count})</button>
              <button class="btn btn-sm ${this.currentFilter === 'wrong' ? 'btn-primary' : 'btn-secondary'}" data-filter="wrong">❌ Wrong (${data.wrong_count})</button>
              <button class="btn btn-sm ${this.currentFilter === 'unattempted' ? 'btn-primary' : 'btn-secondary'}" data-filter="unattempted">⚪ Skipped (${data.unattempted_count})</button>
            </div>
          </div>

          <!-- Questions List -->
          <div id="review-questions-container" style="display: flex; flex-direction: column; gap: var(--space-6); margin-bottom: var(--space-12);">
            ${this.renderQuestions(data.questions)}
          </div>

        </div>`;

      this.setupListeners(outlet, data.questions);

    } catch (err) {
      Utils.hideLoading();
      outlet.innerHTML = `
        <div class="container page-wrapper text-center">
          <h2>Could not load session review</h2>
          <p class="text-secondary">${err.message}</p>
          <button class="btn btn-primary mt-4" onclick="Router.navigate('/history')">Back to History</button>
        </div>`;
    }
  },

  renderQuestions(questions) {
    const filtered = this.currentFilter === 'all'
      ? questions
      : questions.filter(q => {
          if (this.currentFilter === 'correct') return q.is_correct;
          if (this.currentFilter === 'wrong') return !q.is_correct && !q.is_unattempted;
          if (this.currentFilter === 'unattempted') return q.is_unattempted;
          return true;
        });

    if (filtered.length === 0) {
      return `
        <div class="card text-center" style="padding: var(--space-8);">
          <p class="text-secondary">No questions in this filter category.</p>
        </div>`;
    }

    return filtered.map(q => {
      let statusBadge = '';
      let borderLeftColor = 'var(--color-border)';

      if (q.is_correct) {
        statusBadge = '<span class="badge badge-success">✅ Correct (+ ' + q.marks_obtained + ')</span>';
        borderLeftColor = 'var(--color-success)';
      } else if (q.is_unattempted) {
        statusBadge = '<span class="badge">⚪ Skipped (0.0)</span>';
        borderLeftColor = 'var(--color-text-secondary)';
      } else {
        statusBadge = '<span class="badge badge-danger">❌ Incorrect (' + q.marks_obtained + ')</span>';
        borderLeftColor = 'var(--color-danger)';
      }

      return `
        <div class="card" style="padding: var(--space-6); border-left: 5px solid ${borderLeftColor}; box-shadow: var(--shadow-sm);">
          
          <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: var(--space-2); margin-bottom: var(--space-3);">
            <div style="display: flex; align-items: center; gap: var(--space-2); flex-wrap: wrap;">
              <span style="font-weight: 800; color: var(--color-primary);">Question ${q.index}</span>
              <span class="badge" style="background: var(--color-bg-alt); font-size: 11px;">${q.subject}</span>
              <span class="badge" style="background: var(--color-bg-alt); font-size: 11px;">${q.topic}</span>
            </div>
            <div>${statusBadge}</div>
          </div>

          <div style="font-size: var(--font-size-md); font-weight: 600; line-height: 1.6; color: var(--color-text); margin-bottom: var(--space-4);">
            ${q.question_text}
          </div>

          <!-- Options Grid -->
          <div style="display: flex; flex-direction: column; gap: var(--space-2); margin-bottom: var(--space-4);">
            ${(q.options || []).map(opt => {
              const optId = opt.id || opt.option_id;
              const isSelected = q.selected_option_id === optId;
              const isCorrectOpt = q.correct_option_id === optId;

              let optBg = 'var(--color-bg-alt)';
              let optBorder = 'transparent';
              let optTag = '';

              if (isCorrectOpt && isSelected) {
                optBg = 'rgba(16, 185, 129, 0.12)';
                optBorder = 'var(--color-success)';
                optTag = '<span class="badge badge-success" style="font-size: 10px; margin-left: auto;">✅ Your Answer (Correct)</span>';
              } else if (isCorrectOpt && !isSelected) {
                optBg = 'rgba(16, 185, 129, 0.12)';
                optBorder = 'var(--color-success)';
                optTag = '<span class="badge badge-success" style="font-size: 10px; margin-left: auto;">✅ Correct Answer</span>';
              } else if (isSelected && !isCorrectOpt) {
                optBg = 'rgba(239, 68, 68, 0.1)';
                optBorder = 'var(--color-danger)';
                optTag = '<span class="badge badge-danger" style="font-size: 10px; margin-left: auto;">❌ Your Answer</span>';
              }

              return `
                <div style="display: flex; align-items: center; gap: var(--space-3); padding: var(--space-3) var(--space-4); border-radius: var(--radius-md); background: ${optBg}; border: 1.5px solid ${optBorder};">
                  <div style="width: 26px; height: 26px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: var(--font-size-xs); background: ${isCorrectOpt ? 'var(--color-success)' : (isSelected ? 'var(--color-danger)' : 'var(--color-border)')}; color: #ffffff;">
                    ${optId}
                  </div>
                  <div style="font-size: var(--font-size-sm); color: var(--color-text); flex: 1;">
                    ${opt.text || opt.option_text}
                  </div>
                  ${optTag}
                </div>
              `;
            }).join('')}
          </div>

          <!-- Explanation Box -->
          <div style="background: rgba(30, 64, 175, 0.04); border-left: 3px solid var(--color-primary); padding: var(--space-4); border-radius: 0 var(--radius-md) var(--radius-md) 0;">
            <div style="font-weight: 700; font-size: var(--font-size-xs); color: var(--color-primary); margin-bottom: var(--space-1); display: flex; align-items: center; gap: var(--space-1);">
              <span>💡 In-Depth Solution & Clinical Rationale:</span>
            </div>
            <div style="font-size: var(--font-size-sm); color: var(--color-text); line-height: 1.6;">
              ${q.explanation}
            </div>
          </div>

        </div>
      `;
    }).join('');
  },

  setupListeners(outlet, questions) {
    const filterButtons = outlet.querySelectorAll('#review-filter-bar button');
    filterButtons.forEach(btn => {
      btn.addEventListener('click', () => {
        this.currentFilter = btn.dataset.filter;
        filterButtons.forEach(b => {
          b.className = `btn btn-sm ${b.dataset.filter === this.currentFilter ? 'btn-primary' : 'btn-secondary'}`;
        });
        const container = outlet.querySelector('#review-questions-container');
        container.innerHTML = this.renderQuestions(questions);
      });
    });
  },
};
