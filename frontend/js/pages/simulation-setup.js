/**
 * Simulation setup page
 */
const SimulationSetupPage = {
  async render(outlet, params) {
    const examId = params.examId;
    let exam;

    try {
      const list = await API.listBlueprints();
      exam = list.find(e => e.exam_id === examId);
    } catch (err) {
      throw new Error(err.message);
    }
    if (!exam) throw new Error('Exam not found');

    outlet.innerHTML = `
      <div class="container page-wrapper animate-fade-in">
        ${Utils.renderBreadcrumb([
          { label: 'Home', href: '#/' },
          { label: exam.title, href: `#/exam/${examId}` },
          { label: 'Simulation Setup' },
        ])}

        <h1 class="page-title">Exam Simulation Setup</h1>
        <p class="page-subtitle">Configure your mock test before starting the timed exam.</p>

        <div class="setup-grid">
          <div class="card setup-form-card">
            <form id="sim-setup-form">
              <div class="form-group">
                <label class="form-label" for="sim-language">Language</label>
                <select class="form-select" id="sim-language" name="language">
                  ${CONFIG.LANGUAGES.filter(l => (exam.supported_languages || ['gu','en']).includes(l.value))
                    .map(l => `<option value="${l.value}">${l.label}</option>`).join('')}
                </select>
              </div>

              <div class="form-group">
                <label class="form-label" for="sim-difficulty">Difficulty</label>
                <select class="form-select" id="sim-difficulty" name="difficulty">
                  ${CONFIG.DIFFICULTIES.map(d => `<option value="${d.value}" ${d.value === 'medium' ? 'selected' : ''}>${d.label}</option>`).join('')}
                </select>
              </div>

              <div class="form-group">
                <label class="form-label" for="sim-count">Number of Questions</label>
                <select class="form-select" id="sim-count" name="question_count">
                  ${CONFIG.QUESTION_COUNTS.map(q => `<option value="${q.value ?? 'full'}">${q.label}</option>`).join('')}
                </select>
                <p class="form-hint">Use fewer questions for quick testing. Full paper uses official blueprint count.</p>
              </div>

              <!-- Custom User Topics Input with Top Priority -->
              <div class="form-group" style="background: rgba(30, 64, 175, 0.04); padding: var(--space-4); border-radius: var(--radius-md); border: 1px dashed var(--color-primary-light);">
                <label class="form-label" for="sim-custom-topics" style="display: flex; align-items: center; justify-content: space-between;">
                  <span>🎯 Candidate's Custom Focus Topics / ખાસ વિષયો (Optional)</span>
                  <span class="badge badge-accent" style="font-size: 10px;">⚡ Top Priority</span>
                </label>
                <textarea 
                  class="form-input" 
                  id="sim-custom-topics" 
                  rows="2" 
                  placeholder="e.g. Acid-Base Disorders, MgSO4 protocol in Eclampsia, PMJAY-MA Gujarat, APGAR Score, Wallace Rule of 9s"
                  style="resize: vertical; font-family: inherit; font-size: var(--font-size-sm); margin-top: var(--space-2);"
                ></textarea>
                <p class="form-hint" style="margin-top: var(--space-2);">
                  The AI will allocate high-priority question slots specifically to these candidate-entered topics.
                </p>
              </div>

              <div class="card mt-6" style="background: var(--color-bg-alt); box-shadow: none">
                <div class="card-body" style="padding: var(--space-5)">
                  <h3 style="font-size: var(--font-size-sm); font-weight: 700; margin-bottom: var(--space-3)">📋 Instructions</h3>
                  <ol class="instructions-list">
                    <li>The timer starts immediately when the exam begins.</li>
                    <li>Answers are auto-saved when you select an option.</li>
                    <li>You can mark questions for review and navigate freely.</li>
                    <li>Negative marking applies: ${exam.negative_marking} marks deducted per wrong answer.</li>
                    <li>Submit before time runs out — auto-submit on timeout.</li>
                  </ol>
                </div>
              </div>

              <div class="flex gap-4 mt-8">
                <button type="submit" class="btn btn-primary btn-lg" id="start-sim-btn">
                  🚀 Start Mock Exam
                </button>
                <button type="button" class="btn btn-secondary btn-lg" onclick="Router.navigate('/exam/${examId}')">
                  Back
                </button>
              </div>
            </form>
          </div>

          <div class="setup-info-card">
            <h3 style="font-weight: 700; margin-bottom: var(--space-4)">Exam Details</h3>
            <ul class="info-list">
              <li><span>Exam</span><span>${Utils.escapeHtml(exam.title)}</span></li>
              <li><span>Full Questions</span><span>${exam.total_questions}</span></li>
              <li><span>Duration</span><span>${exam.duration_minutes} min</span></li>
              <li><span>Total Marks</span><span>${exam.total_marks || exam.total_questions}</span></li>
              <li><span>Negative Marking</span><span>${exam.negative_marking}</span></li>
              <li><span>Your ID</span><span style="font-family: var(--font-mono); font-size: var(--font-size-xs)">${Storage.getUserId()}</span></li>
            </ul>
            <p class="text-muted mt-6" style="font-size: var(--font-size-xs)">
              ⏳ Question generation uses AI and may take 30–90 seconds depending on paper size.
            </p>
          </div>
        </div>
      </div>`;

    outlet.querySelector('#sim-setup-form').addEventListener('submit', async e => {
      e.preventDefault();
      const btn = outlet.querySelector('#start-sim-btn');
      btn.disabled = true;

      const language = outlet.querySelector('#sim-language').value;
      const difficulty = outlet.querySelector('#sim-difficulty').value;
      const countVal = outlet.querySelector('#sim-count').value;
      const customCount = countVal === 'full' ? null : parseInt(countVal, 10);

      const customTopicsText = outlet.querySelector('#sim-custom-topics')?.value?.trim() || null;

      Utils.showLoading('Generating Exam Paper', 'AI is creating your personalized question paper with priority topics...');

      try {
        const session = await API.startSimulation({
          user_id: Storage.getUserId(),
          exam_id: examId,
          language,
          difficulty,
          custom_question_count: customCount,
          custom_topics_text: customTopicsText,
          custom_topics: customTopicsText ? customTopicsText.split(/[\n,]+/).map(s => s.trim()).filter(Boolean) : null,
        });

        Storage.saveSimSession({
          sessionId: session.session_id,
          examId,
          startedAt: Date.now(),
          timeLimitSeconds: session.time_limit_seconds,
          currentIndex: 0,
          answers: {},
          marked: {},
          timeSpent: {},
          fullSession: session,
        });

        Utils.hideLoading();
        Router.navigate(`/exam/${examId}/simulation/${session.session_id}`);
      } catch (err) {
        Utils.hideLoading();
        btn.disabled = false;
        Utils.toast(err.message, 'error');
      }
    });
  },
};
