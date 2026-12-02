/**
 * Simulation exam page — timed test interface
 */
const SimulationExamPage = {
  state: null,
  timerInterval: null,
  sessionData: null,
  _beforeUnloadHandler: null,

  async render(outlet, params) {
    const { examId, sessionId } = params;
    const stored = Storage.getSimSession();
    let resumedMeta = null;

    if (stored?.fullSession?.session_id === sessionId) {
      this.sessionData = stored.fullSession;
    } else {
      Utils.showLoading('Loading Exam', 'Restoring your question paper and saved progress...');
      try {
        const resumed = await API.resumeSimulation(sessionId);
        if (resumed?.status === 'submitted') {
          Utils.hideLoading();
          if (resumed.report) {
            sessionStorage.setItem(`report_${sessionId}`, JSON.stringify(resumed.report));
          }
          Router.navigate(`/exam/${examId}/simulation/report/${sessionId}`);
          return;
        }
        this.sessionData = resumed;
        resumedMeta = resumed;
      } catch {
        Utils.hideLoading();
        throw new Error('Session not found. Please start a new exam from the setup page.');
      }
      Utils.hideLoading();
    }

    if (!this.sessionData?.questions?.length) {
      throw new Error('No questions in session. Please start a new exam.');
    }

    const timeLimitSec = this.sessionData.time_limit_seconds || stored?.timeLimitSeconds || 3600;
    const initialRemaining = resumedMeta?.remaining_seconds != null
      ? resumedMeta.remaining_seconds
      : (stored?.remainingSeconds != null ? stored.remainingSeconds : timeLimitSec);

    this.state = {
      examId,
      sessionId,
      questions: this.sessionData.questions,
      currentIndex: resumedMeta?.current_index ?? stored?.currentIndex ?? 0,
      answers: resumedMeta?.answers || stored?.answers || {},
      marked: resumedMeta?.marked || stored?.marked || {},
      timeSpent: resumedMeta?.time_spent || stored?.timeSpent || {},
      questionStartTime: Date.now(),
      timeLimitSeconds: timeLimitSec,
      remainingSeconds: Math.max(1, initialRemaining),
      startedAt: stored?.startedAt || Date.now(),
      title: this.sessionData.title || 'Mock Exam',
      negativeMarking: this.sessionData.negative_marking || 0.33,
      submitting: false,
    };

    this.persistState();

    this.renderUI(outlet);
    this.startTimer();
    this.bindEvents(outlet);
    this.registerExitGuards();

    return () => this.cleanup();
  },

  registerExitGuards() {
    this._beforeUnloadHandler = (e) => {
      if (this.state && !this.state.submitting) {
        this.persistState();
        e.preventDefault();
        e.returnValue = '';
      }
    };
    window.addEventListener('beforeunload', this._beforeUnloadHandler);

    Router.setLeaveGuard(async () => {
      if (!this.state || this.state.submitting) return true;
      const ok = await Utils.confirm(
        'Pause & Leave Exam?',
        'Your answers and remaining time are saved. You will NOT lose progress and can resume this test anytime from History or Dashboard.'
      );
      if (!ok) return false;
      await this.pauseAndSave();
      return true;
    });
  },

  async pauseAndSave() {
    if (!this.state) return;
    this.persistState();
    try {
      await API.pauseSimulation({
        session_id: this.state.sessionId,
        remaining_seconds: this.state.remainingSeconds,
        current_index: this.state.currentIndex,
      });
    } catch {
      // Best-effort sync; localStorage still holds latest state
    }
  },

  renderPaletteButtons() {
    const idx = this.state.currentIndex;
    return this.state.questions.map((ques, i) => {
      let cls = 'unvisited';
      if (this.state.answers[ques.id]) cls = 'answered';
      if (this.state.marked[ques.id]) cls = 'marked';
      if (i === idx) cls += ' current';
      return `<button class="palette-btn ${cls}" data-index="${i}">${i + 1}</button>`;
    }).join('');
  },

  renderUI(outlet) {
    const q = this.state.questions[this.state.currentIndex];
    const total = this.state.questions.length;
    const idx = this.state.currentIndex;
    const selected = this.state.answers[q.id];
    const isMarked = this.state.marked[q.id];
    const remaining = Math.max(0, this.state.remainingSeconds);
    const answeredCount = Object.keys(this.state.answers).length;
    const paletteHtml = this.renderPaletteButtons();

    outlet.innerHTML = `
      <div class="container page-wrapper" style="padding-top: var(--space-4)">
        <div class="exam-layout">
          <div class="exam-main">
            <div class="exam-toolbar">
              <div>
                <h2 style="font-size: var(--font-size-lg); font-weight: 700; line-height: 1.3;">${Utils.escapeHtml(this.state.title)}</h2>
                <p class="text-muted" style="font-size: var(--font-size-xs)">Session: ${this.state.sessionId}</p>
              </div>

              <div style="display: flex; align-items: center; gap: var(--space-2); flex-wrap: wrap;">
                <button class="btn btn-sm btn-secondary" id="btn-pause-exam" title="Save progress and resume later">
                  ⏸️ Save &amp; Exit
                </button>
                <button class="btn btn-sm btn-secondary hide-on-desktop" id="mobile-palette-toggle-btn" style="font-weight: 700; border-color: var(--color-primary-light);">
                  📑 Palette (${answeredCount}/${total})
                </button>
                <div class="timer-display" id="timer-display" role="timer" aria-live="polite">
                  ⏱️ <span id="timer-text">${Utils.formatTime(remaining)}</span>
                </div>
              </div>
            </div>

            <div class="question-header">
              <span class="question-number">Question ${idx + 1} of ${total}</span>
              <div class="question-meta">
                <span class="badge badge-info">${Utils.escapeHtml(q.subject || '')}</span>
                <span class="badge badge-warning">${Utils.escapeHtml(q.difficulty || 'medium')}</span>
                ${isMarked ? '<span class="badge badge-warning">Marked for Review</span>' : ''}
              </div>
            </div>

            <p class="question-text" id="question-text">${Utils.escapeHtml(q.question_text)}</p>

            <div class="option-list" id="option-list" role="radiogroup" aria-label="Answer options">
              ${(q.options || []).map(opt => `
                <div class="option-item ${selected === opt.id ? 'selected' : ''}"
                     data-option-id="${opt.id}" role="radio" aria-checked="${selected === opt.id}"
                     tabindex="0">
                  <span class="option-label">${opt.id}</span>
                  <span class="option-text">${Utils.escapeHtml(opt.text)}</span>
                </div>
              `).join('')}
            </div>

            <div class="exam-nav-buttons">
              <button class="btn btn-secondary" id="btn-prev" ${idx === 0 ? 'disabled' : ''}>
                ← Previous
              </button>
              <div class="flex gap-3">
                <button class="btn btn-ghost" id="btn-mark">
                  ${isMarked ? '✓ Marked' : '🔖 Mark for Review'}
                </button>
                ${idx < total - 1
                  ? `<button class="btn btn-primary" id="btn-next">Next →</button>`
                  : `<button class="btn btn-success" id="btn-submit">Submit Exam</button>`}
              </div>
            </div>
          </div>

          <!-- Desktop Sidebar Palette -->
          <aside class="exam-sidebar desktop-palette">
            <h3 style="font-size: var(--font-size-sm); font-weight: 700; margin-bottom: var(--space-4)">Question Palette</h3>
            <div class="question-palette" id="question-palette-desktop">
              ${paletteHtml}
            </div>
            <div class="palette-legend">
              <span class="legend-item"><span class="legend-dot" style="background: var(--q-unvisited)"></span> Not visited</span>
              <span class="legend-item"><span class="legend-dot" style="background: var(--q-answered)"></span> Answered</span>
              <span class="legend-item"><span class="legend-dot" style="background: var(--q-marked)"></span> Marked</span>
            </div>

            <div class="mt-6">
              <div class="progress-bar mb-2">
                <div class="progress-fill" style="width: ${(answeredCount / total) * 100}%"></div>
              </div>
              <p class="text-muted" style="font-size: var(--font-size-xs)">
                ${answeredCount} of ${total} answered
              </p>
            </div>

            <button class="btn btn-success btn-lg mt-6" style="width: 100%" id="btn-submit-sidebar">
              Submit Exam
            </button>
          </aside>
        </div>
      </div>

      <!-- Mobile Palette Bottom Sheet Modal -->
      <div class="mobile-palette-modal-backdrop" id="mobile-palette-backdrop">
        <div class="mobile-palette-bottom-sheet" id="mobile-palette-sheet">
          <div class="palette-sheet-header">
            <div>
              <h3 style="font-size: var(--font-size-base); font-weight: 700; margin-bottom: 2px;">Question Palette</h3>
              <p class="text-secondary" style="font-size: var(--font-size-xs); margin: 0;">${answeredCount} of ${total} answered</p>
            </div>
            <button class="btn btn-ghost btn-icon" id="close-mobile-palette-btn" style="font-size: 18px;">✕</button>
          </div>

          <div class="progress-bar mb-4">
            <div class="progress-fill" style="width: ${(answeredCount / total) * 100}%"></div>
          </div>

          <div class="question-palette" id="question-palette-mobile" style="margin-bottom: var(--space-4);">
            ${paletteHtml}
          </div>

          <div class="palette-legend" style="margin-bottom: var(--space-4);">
            <span class="legend-item"><span class="legend-dot" style="background: var(--q-unvisited)"></span> Not visited</span>
            <span class="legend-item"><span class="legend-dot" style="background: var(--q-answered)"></span> Answered</span>
            <span class="legend-item"><span class="legend-dot" style="background: var(--q-marked)"></span> Marked</span>
          </div>

          <button class="btn btn-success btn-lg" id="mobile-submit-palette-btn" style="width: 100%;">
            Submit Exam
          </button>
        </div>
      </div>`;
  },

  bindEvents(outlet) {
    outlet.querySelector('#option-list')?.addEventListener('click', e => {
      const item = e.target.closest('.option-item');
      if (!item) return;
      this.selectAnswer(item.dataset.optionId);
    });

    outlet.querySelector('#option-list')?.addEventListener('keydown', e => {
      if (e.key === 'Enter' || e.key === ' ') {
        const item = e.target.closest('.option-item');
        if (item) { e.preventDefault(); this.selectAnswer(item.dataset.optionId); }
      }
    });

    outlet.querySelector('#btn-pause-exam')?.addEventListener('click', async () => {
      const ok = await Utils.confirm(
        'Save & Exit Exam?',
        'Your answers and remaining time are saved. You can resume this test anytime from History or Dashboard.'
      );
      if (!ok) return;
      await this.pauseAndSave();
      Router.clearLeaveGuard();
      Utils.toast('Progress saved! You can resume this exam from History.', 'success');
      Router.navigate('/history');
    });
    outlet.querySelector('#btn-prev')?.addEventListener('click', () => this.goTo(this.state.currentIndex - 1));
    outlet.querySelector('#btn-next')?.addEventListener('click', () => this.goTo(this.state.currentIndex + 1));
    outlet.querySelector('#btn-mark')?.addEventListener('click', () => this.toggleMark());
    outlet.querySelector('#btn-submit')?.addEventListener('click', () => this.submitExam());
    outlet.querySelector('#btn-submit-sidebar')?.addEventListener('click', () => this.submitExam());
    outlet.querySelector('#mobile-submit-palette-btn')?.addEventListener('click', () => {
      this.closeMobilePalette();
      this.submitExam();
    });

    // Desktop palette clicks
    outlet.querySelector('#question-palette-desktop')?.addEventListener('click', e => {
      const btn = e.target.closest('.palette-btn');
      if (btn) this.goTo(parseInt(btn.dataset.index, 10));
    });

    // Mobile palette bottom-sheet clicks & controls
    outlet.querySelector('#mobile-palette-toggle-btn')?.addEventListener('click', () => this.openMobilePalette());
    outlet.querySelector('#close-mobile-palette-btn')?.addEventListener('click', () => this.closeMobilePalette());
    outlet.querySelector('#mobile-palette-backdrop')?.addEventListener('click', e => {
      if (e.target.id === 'mobile-palette-backdrop') this.closeMobilePalette();
    });

    outlet.querySelector('#question-palette-mobile')?.addEventListener('click', e => {
      const btn = e.target.closest('.palette-btn');
      if (btn) {
        this.closeMobilePalette();
        this.goTo(parseInt(btn.dataset.index, 10));
      }
    });
  },

  openMobilePalette() {
    document.getElementById('mobile-palette-backdrop')?.classList.add('active');
  },

  closeMobilePalette() {
    document.getElementById('mobile-palette-backdrop')?.classList.remove('active');
  },

  selectAnswer(optionId) {
    const q = this.state.questions[this.state.currentIndex];
    const timeSpent = Math.floor((Date.now() - this.state.questionStartTime) / 1000);

    this.state.answers[q.id] = optionId;
    this.state.timeSpent[q.id] = (this.state.timeSpent[q.id] || 0) + timeSpent;
    this.persistState();

    API.saveAnswer({
      session_id: this.state.sessionId,
      question_id: q.id,
      selected_option_id: optionId,
      time_spent_seconds: timeSpent,
      is_marked_for_review: !!this.state.marked[q.id],
      remaining_seconds: this.state.remainingSeconds,
      current_index: this.state.currentIndex,
    }).catch(() => Utils.toast('Failed to auto-save answer', 'warning'));

    const outlet = document.getElementById('app-outlet');
    this.renderUI(outlet);
    this.bindEvents(outlet);
    this.updateTimerDisplay();
  },

  toggleMark() {
    const q = this.state.questions[this.state.currentIndex];
    this.state.marked[q.id] = !this.state.marked[q.id];
    this.persistState();

    if (this.state.answers[q.id]) {
      API.saveAnswer({
        session_id: this.state.sessionId,
        question_id: q.id,
        selected_option_id: this.state.answers[q.id],
        time_spent_seconds: 0,
        is_marked_for_review: this.state.marked[q.id],
      }).catch(() => {});
    }

    const outlet = document.getElementById('app-outlet');
    this.renderUI(outlet);
    this.bindEvents(outlet);
    this.updateTimerDisplay();
  },

  goTo(index) {
    if (index < 0 || index >= this.state.questions.length) return;
    const q = this.state.questions[this.state.currentIndex];
    const timeSpent = Math.floor((Date.now() - this.state.questionStartTime) / 1000);
    if (timeSpent > 0 && !this.state.timeSpent[q.id]) {
      this.state.timeSpent[q.id] = timeSpent;
    }
    this.state.currentIndex = index;
    this.state.questionStartTime = Date.now();
    this.persistState();

    const outlet = document.getElementById('app-outlet');
    this.renderUI(outlet);
    this.bindEvents(outlet);
    this.updateTimerDisplay();
  },

  persistState() {
    const stored = Storage.getSimSession() || {};
    Storage.saveSimSession({
      ...stored,
      sessionId: this.state.sessionId,
      examId: this.state.examId,
      currentIndex: this.state.currentIndex,
      answers: this.state.answers,
      marked: this.state.marked,
      timeSpent: this.state.timeSpent,
      startedAt: this.state.startedAt,
      timeLimitSeconds: this.state.timeLimitSeconds,
      remainingSeconds: this.state.remainingSeconds,
      fullSession: this.sessionData,
    });
  },

  startTimer() {
    this.updateTimerDisplay();
    this.timerInterval = setInterval(() => {
      this.state.remainingSeconds = Math.max(0, this.state.remainingSeconds - 1);
      if (this.state.remainingSeconds % 5 === 0) {
        this.persistState();
      }

      if (this.state.remainingSeconds <= 0) {
        this.cleanup();
        Utils.toast('Time is up! Auto-submitting your exam.', 'warning');
        this.submitExam(true);
        return;
      }
      this.updateTimerDisplay();
    }, 1000);
  },

  updateTimerDisplay() {
    const remaining = Math.max(0, this.state.remainingSeconds);
    const timerEl = document.getElementById('timer-display');
    const timerText = document.getElementById('timer-text');
    if (!timerText) return;

    timerText.textContent = Utils.formatTime(remaining);
    timerEl.classList.remove('warning', 'danger');
    if (remaining <= 60) timerEl.classList.add('danger');
    else if (remaining <= 300) timerEl.classList.add('warning');
  },

  async submitExam(auto = false) {
    if (this.state.submitting) return;

    if (!auto) {
      const unanswered = this.state.questions.length - Object.keys(this.state.answers).length;
      let msg = 'Are you sure you want to submit your exam?';
      if (unanswered > 0) msg += ` You have ${unanswered} unanswered question(s).`;
      const ok = await Utils.confirm('Submit Exam', msg);
      if (!ok) return;
    }

    this.state.submitting = true;
    this.cleanup();
    Utils.showLoading('Submitting Exam', 'Calculating your score and generating report...');

    try {
      const report = await API.submitSimulation({
        session_id: this.state.sessionId,
        answers: this.state.answers,
      });

      Storage.clearSimSession();
      Router.clearLeaveGuard();
      Utils.hideLoading();
      sessionStorage.setItem(`report_${this.state.sessionId}`, JSON.stringify(report));
      Router.navigate(`/exam/${this.state.examId}/simulation/report/${this.state.sessionId}`);
    } catch (err) {
      Utils.hideLoading();
      this.state.submitting = false;
      Utils.toast(err.message, 'error');
      this.startTimer();
    }
  },

  cleanup() {
    if (this.timerInterval) {
      clearInterval(this.timerInterval);
      this.timerInterval = null;
    }
    if (this._beforeUnloadHandler) {
      window.removeEventListener('beforeunload', this._beforeUnloadHandler);
      this._beforeUnloadHandler = null;
    }
    Router.clearLeaveGuard();
  },
};
