/**
 * Practice exam page — one question at a time with instant feedback
 */
const PracticeExamPage = {
  state: null,

  async render(outlet, params) {
    const { examId, sessionId } = params;
    const stored = Storage.getPracSession();

    if (!stored || stored.sessionId !== sessionId) {
      throw new Error('Practice session not found. Please start a new practice session.');
    }

    this.state = {
      examId,
      sessionId,
      subject: stored.subject,
      topic: stored.topic,
      totalQuestions: stored.totalQuestions,
      currentIndex: stored.currentIndex || 0,
      currentQuestion: stored.currentQuestion,
      nextQuestion: stored.nextQuestion || null,
      stats: stored.stats || { correct: 0, wrong: 0, streak: 0, maxStreak: 0, score: 0 },
      feedback: stored.feedback || null,
      answered: stored.answered || false,
      submitting: false,
      completed: stored.completed || false,
    };

    if (!this.state.currentQuestion) {
      throw new Error('No question loaded. Please restart practice.');
    }

    this.renderUI(outlet);
    this.bindEvents(outlet);

    return () => {};
  },

  renderUI(outlet) {
    const q = this.state.currentQuestion;
    const stats = this.state.stats;
    const fb = this.state.feedback;
    const progress = ((this.state.currentIndex + (this.state.answered ? 1 : 0)) / this.state.totalQuestions) * 100;

    outlet.innerHTML = `
      <div class="container page-wrapper animate-fade-in">
        ${Utils.renderBreadcrumb([
          { label: 'Home', href: '#/' },
          { label: 'Practice', href: `#/exam/${this.state.examId}/practice/setup` },
          { label: this.state.subject },
        ])}

        <div class="flex justify-between items-center mb-6 flex-wrap gap-4">
          <div>
            <h1 class="page-title" style="font-size: var(--font-size-2xl); margin-bottom: var(--space-1)">Topic Practice</h1>
            <p class="text-secondary">${Utils.escapeHtml(this.state.subject)}${this.state.topic ? ` · ${Utils.escapeHtml(this.state.topic)}` : ''}</p>
          </div>
          ${stats.streak > 0 ? `<span class="streak-badge">🔥 ${stats.streak} Streak</span>` : ''}
        </div>

        <div class="progress-bar mb-6">
          <div class="progress-fill" style="width: ${progress}%"></div>
        </div>

        <div class="stats-grid mb-6">
          <div class="stat-card">
            <div class="stat-value">${this.state.currentIndex + 1}/${this.state.totalQuestions}</div>
            <div class="stat-label">Question</div>
          </div>
          <div class="stat-card">
            <div class="stat-value text-success">${stats.correct}</div>
            <div class="stat-label">Correct</div>
          </div>
          <div class="stat-card">
            <div class="stat-value text-danger">${stats.wrong}</div>
            <div class="stat-label">Wrong</div>
          </div>
          <div class="stat-card">
            <div class="stat-value">${Utils.formatMarks(stats.score)}</div>
            <div class="stat-label">Score</div>
          </div>
        </div>

        ${fb ? `
          <div class="feedback-banner ${fb.is_correct ? 'correct' : 'wrong'}">
            ${fb.is_correct ? '✓ Correct!' : '✗ Incorrect'}
            ${!fb.is_correct ? ` — Correct answer: ${fb.correct_option_id}` : ''}
          </div>
        ` : ''}

        <div class="exam-main" style="max-width: 900px; margin: 0 auto">
          <div class="question-header">
            <span class="question-number">Question ${this.state.currentIndex + 1}</span>
            <div class="question-meta">
              <span class="badge badge-info">${Utils.escapeHtml(q.subject || '')}</span>
              <span class="badge badge-warning">${Utils.escapeHtml(q.difficulty || 'medium')}</span>
            </div>
          </div>

          <p class="question-text">${Utils.escapeHtml(q.question_text)}</p>

          <div class="option-list" id="option-list" role="radiogroup">
            ${(q.options || []).map(opt => {
              let cls = '';
              if (this.state.answered && fb) {
                if (opt.id === fb.correct_option_id) cls = 'correct';
                else if (opt.id === fb.selected_option_id && !fb.is_correct) cls = 'wrong';
                cls += ' disabled';
              }
              return `
                <div class="option-item ${cls}" data-option-id="${opt.id}" role="radio"
                     tabindex="${this.state.answered ? -1 : 0}">
                  <span class="option-label">${opt.id}</span>
                  <span class="option-text">${Utils.escapeHtml(opt.text)}</span>
                </div>`;
            }).join('')}
          </div>

          ${fb?.explanation ? `
            <div class="explanation-box">
              <div class="explanation-title">💡 Explanation</div>
              <div class="explanation-text">${Utils.escapeHtml(fb.explanation)}</div>
            </div>
          ` : ''}

          <div class="exam-nav-buttons">
            <button class="btn btn-ghost" id="btn-end-practice">End Session</button>
            ${this.state.answered
              ? `<button class="btn btn-primary btn-lg" id="btn-next-q">
                  ${this.state.completed ? 'View Summary' : 'Next Question →'}
                </button>`
              : `<button class="btn btn-accent btn-lg" id="btn-submit-answer" disabled>
                  Select an Answer
                </button>`}
          </div>
        </div>
      </div>`;
  },

  bindEvents(outlet) {
    let selectedOption = null;

    if (!this.state.answered) {
      const optionList = outlet.querySelector('#option-list');
      const submitBtn = outlet.querySelector('#btn-submit-answer');

      optionList?.addEventListener('click', e => {
        const item = e.target.closest('.option-item');
        if (!item || this.state.answered) return;

        optionList.querySelectorAll('.option-item').forEach(el => el.classList.remove('selected'));
        item.classList.add('selected');
        selectedOption = item.dataset.optionId;
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.textContent = 'Submit Answer';
        }
      });

      submitBtn?.addEventListener('click', () => {
        if (selectedOption) this.submitAnswer(selectedOption);
      });
    } else {
      outlet.querySelector('#btn-next-q')?.addEventListener('click', () => {
        if (this.state.completed || !this.state.nextQuestion) {
          this.endSession(true); // Auto-end without prompting confirmation modal
        } else {
          this.loadNextQuestion();
        }
      });
    }

    // Manual End Session button explicitly asks for confirmation
    outlet.querySelector('#btn-end-practice')?.addEventListener('click', () => this.endSession(false));
  },

  async submitAnswer(optionId) {
    if (this.state.submitting || this.state.answered) return;
    this.state.submitting = true;

    const q = this.state.currentQuestion;

    try {
      const result = await API.submitPracticeAnswer({
        session_id: this.state.sessionId,
        question_id: q.id,
        selected_option_id: optionId,
        time_spent_seconds: 15,
      });

      this.state.feedback = result;
      this.state.answered = true;
      this.state.stats = {
        correct: result.correct_count,
        wrong: result.wrong_count,
        streak: result.current_streak,
        maxStreak: Math.max(this.state.stats.maxStreak, result.current_streak),
        score: result.running_score,
      };

      if (result.is_session_completed || !result.next_question) {
        this.state.completed = true;
        this.state.nextQuestion = null;
      } else {
        this.state.completed = false;
        this.state.nextQuestion = result.next_question;
      }

      this.persistState();

      const outlet = document.getElementById('app-outlet');
      this.renderUI(outlet);
      this.bindEvents(outlet);

      if (result.is_correct) {
        Utils.toast(`Correct! Streak: ${result.current_streak}`, 'success');
      }
    } catch (err) {
      Utils.toast(err.message, 'error');
    } finally {
      this.state.submitting = false;
    }
  },

  loadNextQuestion() {
    if (this.state.completed || !this.state.nextQuestion) {
      this.endSession(true); // Auto-conclude without showing 'Are you sure?' confirmation
      return;
    }

    this.state.currentIndex++;
    this.state.currentQuestion = this.state.nextQuestion;
    this.state.nextQuestion = null;
    this.state.feedback = null;
    this.state.answered = false;
    this.state.completed = false;
    this.persistState();

    const outlet = document.getElementById('app-outlet');
    this.renderUI(outlet);
    this.bindEvents(outlet);
  },

  async endSession(auto = false) {
    if (!auto) {
      const ok = await Utils.confirm('End Practice', 'Are you sure you want to end this practice session?');
      if (!ok) return;
    }

    Utils.showLoading('Ending Session', 'Calculating your results...');

    try {
      const summary = await API.endPractice({ session_id: this.state.sessionId });
      Storage.clearPracSession();
      Utils.hideLoading();
      sessionStorage.setItem(`prac_summary_${this.state.sessionId}`, JSON.stringify(summary));
      Router.navigate(`/exam/${this.state.examId}/practice/summary/${this.state.sessionId}`);
    } catch (err) {
      Utils.hideLoading();
      Utils.toast(err.message, 'error');
    }
  },

  persistState() {
    Storage.savePracSession({
      sessionId: this.state.sessionId,
      examId: this.state.examId,
      subject: this.state.subject,
      topic: this.state.topic,
      totalQuestions: this.state.totalQuestions,
      currentQuestion: this.state.currentQuestion,
      nextQuestion: this.state.nextQuestion,
      currentIndex: this.state.currentIndex,
      stats: this.state.stats,
      feedback: this.state.feedback,
      answered: this.state.answered,
      completed: this.state.completed,
    });
  },
};
