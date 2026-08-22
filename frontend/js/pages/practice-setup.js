/**
 * Practice setup page — subject/topic selection
 */
const PracticeSetupPage = {
  async render(outlet, params) {
    const examId = params.examId;
    let exam, topicsData;

    try {
      [exam, topicsData] = await Promise.all([
        API.listBlueprints().then(list => list.find(e => e.exam_id === examId)),
        API.getTopics(examId),
      ]);
    } catch (err) {
      throw new Error(err.message);
    }
    if (!exam) throw new Error('Exam not found');

    const subjects = topicsData?.subjects || [];

    outlet.innerHTML = `
      <div class="container page-wrapper animate-fade-in">
        ${Utils.renderBreadcrumb([
          { label: 'Home', href: '#/' },
          { label: exam.title, href: `#/exam/${examId}` },
          { label: 'Practice Setup' },
        ])}

        <h1 class="page-title">Topic Practice Setup</h1>
        <p class="page-subtitle">Select a subject and topic to start focused drill practice with instant feedback.</p>

        <div class="setup-grid">
          <div class="card setup-form-card">
            <form id="prac-setup-form">
              <div class="form-group">
                <label class="form-label" for="prac-subject">Subject</label>
                <select class="form-select" id="prac-subject" name="subject" required>
                  <option value="">Select a subject...</option>
                  ${subjects.map(s => `<option value="${Utils.escapeHtml(s.name)}" data-id="${s.id}">${Utils.escapeHtml(s.name)}</option>`).join('')}
                </select>
              </div>

              <div class="form-group">
                <label class="form-label" for="prac-topic">Topic (Optional)</label>
                <select class="form-select" id="prac-topic" name="topic" disabled>
                  <option value="">All topics in subject</option>
                </select>
                <p class="form-hint">Leave blank to practice across all topics in the subject.</p>
              </div>

              <!-- Custom User Topics Input with Top Priority -->
              <div class="form-group" style="background: rgba(30, 64, 175, 0.04); padding: var(--space-4); border-radius: var(--radius-md); border: 1px dashed var(--color-primary-light);">
                <label class="form-label" for="prac-custom-topics" style="display: flex; align-items: center; justify-content: space-between;">
                  <span>🎯 Candidate's Custom Focus Topics / ખાસ વિષયો (Optional)</span>
                  <span class="badge badge-accent" style="font-size: 10px;">⚡ Top Priority</span>
                </label>
                <textarea 
                  class="form-input" 
                  id="prac-custom-topics" 
                  rows="2" 
                  placeholder="e.g. ABG Analysis, Eclampsia MgSO4 dosage, TeCHO+ Gujarat, Kangaroo Mother Care, Ventilator waveforms, BMWM Yellow Bin"
                  style="resize: vertical; font-family: inherit; font-size: var(--font-size-sm); margin-top: var(--space-2);"
                ></textarea>
                <p class="form-hint" style="margin-top: var(--space-2);">
                  Type any specific topics, diseases, procedures, or schemes you want the AI to generate questions on.
                </p>
              </div>

              <div class="form-row">
                <div class="form-group">
                  <label class="form-label" for="prac-language">Language</label>
                  <select class="form-select" id="prac-language">
                    ${CONFIG.LANGUAGES.filter(l => (exam.supported_languages || ['gu','en']).includes(l.value))
                      .map(l => `<option value="${l.value}">${l.label}</option>`).join('')}
                  </select>
                </div>
                <div class="form-group">
                  <label class="form-label" for="prac-difficulty">Difficulty</label>
                  <select class="form-select" id="prac-difficulty">
                    ${CONFIG.DIFFICULTIES.map(d => `<option value="${d.value}" ${d.value === 'medium' ? 'selected' : ''}>${d.label}</option>`).join('')}
                  </select>
                </div>
              </div>

              <div class="form-group">
                <label class="form-label" for="prac-count">Number of Questions</label>
                <select class="form-select" id="prac-count">
                  ${CONFIG.PRACTICE_COUNTS.map(q => `<option value="${q.value}">${q.label}</option>`).join('')}
                </select>
              </div>

              <div class="flex gap-4 mt-8">
                <button type="submit" class="btn btn-accent btn-lg" id="start-prac-btn">
                  🎯 Start Practice
                </button>
                <button type="button" class="btn btn-secondary btn-lg" onclick="Router.navigate('/exam/${examId}')">
                  Back
                </button>
              </div>
            </form>
          </div>

          <div class="setup-info-card">
            <h3 style="font-weight: 700; margin-bottom: var(--space-4)">Practice Mode</h3>
            <ul class="info-list">
              <li><span>Feedback</span><span>Instant</span></li>
              <li><span>Timer</span><span>None</span></li>
              <li><span>Explanations</span><span>After each answer</span></li>
              <li><span>Streak Tracking</span><span>Yes</span></li>
            </ul>
            <p class="text-muted mt-6" style="font-size: var(--font-size-xs)">
              ⏳ Questions are AI-generated. First load may take 15–60 seconds.
            </p>
          </div>
        </div>
      </div>`;

    const subjectSelect = outlet.querySelector('#prac-subject');
    const topicSelect = outlet.querySelector('#prac-topic');

    subjectSelect.addEventListener('change', () => {
      const selectedName = subjectSelect.value;
      const subject = subjects.find(s => s.name === selectedName);
      topicSelect.innerHTML = '<option value="">All topics in subject</option>';
      topicSelect.disabled = !subject;

      if (subject?.topics) {
        subject.topics.forEach(t => {
          const opt = document.createElement('option');
          opt.value = t.name;
          opt.textContent = t.name;
          topicSelect.appendChild(opt);
        });
      }
    });

    outlet.querySelector('#prac-setup-form').addEventListener('submit', async e => {
      e.preventDefault();
      const btn = outlet.querySelector('#start-prac-btn');
      btn.disabled = true;

      const subject = subjectSelect.value;
      if (!subject) {
        Utils.toast('Please select a subject', 'warning');
        btn.disabled = false;
        return;
      }

      const topic = topicSelect.value || null;
      const customTopicsText = outlet.querySelector('#prac-custom-topics')?.value?.trim() || null;
      const language = outlet.querySelector('#prac-language').value;
      const difficulty = outlet.querySelector('#prac-difficulty').value;
      const questionCount = parseInt(outlet.querySelector('#prac-count').value, 10);

      Utils.showLoading('Generating Questions', 'Creating personalized practice questions for your selected topics...');

      try {
        const session = await API.startPractice({
          user_id: Storage.getUserId(),
          exam_id: examId,
          subject,
          topic,
          difficulty,
          language,
          question_count: questionCount,
          custom_topics_text: customTopicsText,
          custom_topics: customTopicsText ? customTopicsText.split(/[\n,]+/).map(s => s.trim()).filter(Boolean) : null,
        });

        Storage.savePracSession({
          sessionId: session.session_id,
          examId,
          subject: session.subject,
          topic: session.topic,
          totalQuestions: session.total_questions,
          currentQuestion: session.first_question,
          currentIndex: 0,
          stats: {
            correct: 0,
            wrong: 0,
            streak: 0,
            maxStreak: 0,
            score: 0,
          },
          answered: false,
        });

        Utils.hideLoading();
        Router.navigate(`/exam/${examId}/practice/${session.session_id}`);
      } catch (err) {
        Utils.hideLoading();
        btn.disabled = false;
        Utils.toast(err.message, 'error');
      }
    });
  },
};
