/**
 * Custom Exam Builder page — 100% user-defined exam generator
 */
const CustomExamBuilderPage = {
  currentMode: 'practice',

  async render(outlet) {
    outlet.innerHTML = `
      <div class="container page-wrapper animate-fade-in">
        ${Utils.renderBreadcrumb([
          { label: 'Home', href: '#/' },
          { label: 'Custom Exam Builder' },
        ])}

        <div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: var(--space-4); margin-bottom: var(--space-6);">
          <div>
            <h1 class="page-title" style="display: flex; align-items: center; gap: var(--space-3);">
              <span>✨ 100% Custom Exam Builder</span>
              <span class="badge badge-accent" style="font-size: 11px;">AI Dynamic Creator</span>
            </h1>
            <p class="page-subtitle">
              Build your own custom exam paper or targeted practice drill with custom subjects, topics, marks, negative marking, and source notes.
            </p>
          </div>

          <!-- Quick Presets -->
          <div style="display: flex; gap: var(--space-2); flex-wrap: wrap; align-self: center;">
            <button type="button" class="btn btn-sm btn-secondary" id="preset-quick-10">⚡ Quick 10 Qs Drill</button>
            <button type="button" class="btn btn-sm btn-secondary" id="preset-deep-25">🎯 25 Qs Clinical Drill</button>
            <button type="button" class="btn btn-sm btn-secondary" id="preset-mock-50">⏱️ 50 Qs Timed Paper</button>
          </div>
        </div>

        <div class="setup-grid">
          <div class="card setup-form-card">
            <form id="custom-exam-form">
              
              <!-- 1. Exam Title -->
              <div class="form-group">
                <label class="form-label" for="custom-title">Exam / Paper Title *</label>
                <input 
                  type="text" 
                  class="form-input" 
                  id="custom-title" 
                  placeholder="e.g. AIIMS Trauma & Emergency Nursing Special Drill" 
                  required
                  value="Custom Nursing & Clinical Practice Test"
                >
                <p class="form-hint">Give any custom name to your test paper.</p>
              </div>

              <!-- 2. Delivery Mode -->
              <div class="form-group">
                <label class="form-label">Delivery Mode *</label>
                <div class="builder-mode-grid">
                  <div class="card card-hover" id="mode-card-practice" style="padding: var(--space-4); cursor: pointer; border: 2px solid var(--color-primary); background: rgba(30, 64, 175, 0.05); border-radius: var(--radius-md);">
                    <div style="font-weight: 700; color: var(--color-primary); margin-bottom: var(--space-1);">⚡ Instant Practice Drill</div>
                    <div style="font-size: var(--font-size-xs); color: var(--color-text-secondary);">Instant answer evaluation, deep solution explanation after each question & streak tracking.</div>
                  </div>
                  <div class="card card-hover" id="mode-card-simulation" style="padding: var(--space-4); cursor: pointer; border: 2px solid transparent; background: var(--color-bg-alt); border-radius: var(--radius-md);">
                    <div style="font-weight: 700; margin-bottom: var(--space-1);">⏱️ Timed Exam Simulation</div>
                    <div style="font-size: var(--font-size-xs); color: var(--color-text-secondary);">Real exam environment with countdown timer, question palette, review flags & full report card.</div>
                  </div>
                </div>
              </div>

              <!-- 3. Subject Name -->
              <div class="form-group">
                <label class="form-label" for="custom-subject">Subject Domain *</label>
                <input 
                  type="text" 
                  class="form-input" 
                  id="custom-subject" 
                  placeholder="e.g. Medical-Surgical Nursing, Pharmacology, Gujarat History, or General Science" 
                  required
                  value="Medical-Surgical & Critical Care Nursing"
                >
              </div>

              <!-- 4. Specific Focus Topics -->
              <div class="form-group" style="background: rgba(30, 64, 175, 0.03); padding: var(--space-4); border-radius: var(--radius-md); border: 1px dashed var(--color-primary-light);">
                <label class="form-label" for="custom-topics" style="display: flex; justify-content: space-between; align-items: center;">
                  <span>🎯 Specific Topics / Sub-areas (Comma or Newline Separated)</span>
                  <span class="badge badge-accent" style="font-size: 10px;">⚡ Top Priority</span>
                </label>
                <textarea 
                  class="form-input" 
                  id="custom-topics" 
                  rows="3" 
                  placeholder="e.g. Arterial Blood Gas (ABG) analysis, Eclampsia MgSO4 protocol, BLS CPR Guidelines 2025, Parkland Formula in Burns, Biomedical Waste Yellow Bins"
                  style="resize: vertical; font-family: inherit; font-size: var(--font-size-sm); margin-top: var(--space-2);"
                >Arterial Blood Gas (ABG) interpretation, Eclampsia MgSO4 dosage, CPR BLS Algorithms, Parkland Formula Burns</textarea>
                <p class="form-hint" style="margin-top: var(--space-2);">The AI will focus directly on generating high-yield questions for these exact topics.</p>
              </div>

              <!-- 5. Question Count & Marks -->
              <div class="form-row">
                <div class="form-group">
                  <label class="form-label" for="custom-count">Number of Questions (Any: 1 – 200) *</label>
                  <input
                    type="number"
                    class="form-input"
                    id="custom-count"
                    min="1"
                    max="200"
                    step="1"
                    value="10"
                    placeholder="Enter any number (e.g. 7, 15, 35, 120)"
                    required
                  >
                  <div style="display: flex; gap: 6px; flex-wrap: wrap; margin-top: 8px;" id="count-quick-chips">
                    ${[5, 10, 20, 25, 50, 100].map(n => `<button type="button" class="btn btn-sm btn-secondary count-chip-btn" data-count="${n}" style="padding: 2px 10px; font-size: 11px; min-height: 26px;">${n}</button>`).join('')}
                  </div>
                  <p class="form-hint">Type any custom number of questions (1–200) or tap a quick preset.</p>
                </div>

                <div class="form-group">
                  <label class="form-label" for="custom-marks-per-q">Marks per Question</label>
                  <select class="form-select" id="custom-marks-per-q">
                    <option value="1.0" selected>1.0 Mark</option>
                    <option value="2.0">2.0 Marks</option>
                    <option value="3.0">3.0 Marks</option>
                    <option value="4.0">4.0 Marks</option>
                  </select>
                </div>
              </div>

              <!-- 6. Negative Marking & Duration -->
              <div class="form-row">
                <div class="form-group">
                  <label class="form-label" for="custom-neg-marks">Negative Marking Penalty</label>
                  <select class="form-select" id="custom-neg-marks">
                    <option value="0.0">No Negative Marking (0.00)</option>
                    <option value="0.25" selected>0.25 (1/4th Mark Deduction)</option>
                    <option value="0.333">0.33 (1/3rd Mark Deduction - AIIMS / GPSC)</option>
                    <option value="0.5">0.50 (1/2 Mark Deduction)</option>
                    <option value="1.0">1.00 (Full Mark Deduction)</option>
                  </select>
                </div>

                <div class="form-group" id="duration-group" style="display: none;">
                  <label class="form-label" for="custom-duration">Duration (Minutes)</label>
                  <input type="number" class="form-input" id="custom-duration" min="5" max="300" value="30">
                  <p class="form-hint">Time limit for simulation mode.</p>
                </div>
              </div>

              <!-- 7. Language & Difficulty -->
              <div class="form-row">
                <div class="form-group">
                  <label class="form-label" for="custom-language">Language</label>
                  <select class="form-select" id="custom-language">
                    <option value="gu">ગુજરાતી (Gujarati)</option>
                    <option value="en" selected>English</option>
                    <option value="hi">हिंदी (Hindi)</option>
                  </select>
                </div>

                <div class="form-group">
                  <label class="form-label" for="custom-difficulty">Difficulty Tier</label>
                  <select class="form-select" id="custom-difficulty">
                    <option value="easy">Easy (Foundational)</option>
                    <option value="medium" selected>Medium (Standard Exam Level)</option>
                    <option value="hard">Hard (Advanced Clinical / Analytical)</option>
                  </select>
                </div>
              </div>

              <!-- 8. Optional Reference Study Notes / Grounding Material -->
              <div class="form-group" style="margin-top: var(--space-4);">
                <label class="form-label" for="custom-notes" style="display: flex; justify-content: space-between;">
                  <span>📖 Reference Study Notes / Grounding Material (Optional)</span>
                  <span class="badge" style="font-size: 10px;">Grounding Source</span>
                </label>
                <textarea 
                  class="form-input" 
                  id="custom-notes" 
                  rows="3" 
                  placeholder="Paste any specific textbook notes, clinical protocols, table data, or syllabus points here. The AI will synthesize questions strictly adhering to your provided reference material."
                  style="resize: vertical; font-family: inherit; font-size: var(--font-size-sm);"
                ></textarea>
                <p class="form-hint">Leave blank to use comprehensive medical/nursing and general exam knowledge bases.</p>
              </div>

              <!-- Submit Buttons -->
              <div class="flex gap-4 mt-8">
                <button type="submit" class="btn btn-accent btn-lg" id="generate-custom-btn" style="flex: 1;">
                  🚀 Generate & Launch Test
                </button>
                <button type="button" class="btn btn-secondary btn-lg" onclick="Router.navigate('/')">
                  Cancel
                </button>
              </div>
            </form>
          </div>

          <!-- Live Summary Card -->
          <div class="setup-info-card" id="custom-summary-card">
            <h3 style="font-weight: 700; margin-bottom: var(--space-4); display: flex; align-items: center; justify-content: space-between;">
              <span>Live Test Summary</span>
              <span class="badge badge-accent" id="summary-mode-badge">⚡ Practice Drill</span>
            </h3>
            
            <ul class="info-list">
              <li><span>Total Questions</span><strong id="sum-count">10 Qs</strong></li>
              <li><span>Marks per Correct</span><strong id="sum-marks-each">1.0 Mark</strong></li>
              <li><span>Total Marks</span><strong id="sum-total-marks">10.0 Marks</strong></li>
              <li><span>Negative Penalty</span><strong id="sum-neg">0.25 Marks</strong></li>
              <li><span>Language</span><strong id="sum-lang">English</strong></li>
              <li><span>Difficulty</span><strong id="sum-diff">Medium</strong></li>
              <li><span>Duration</span><strong id="sum-dur">Unlimited</strong></li>
            </ul>

            <div class="card mt-6" style="background: var(--color-bg-alt); box-shadow: none; padding: var(--space-4); border-radius: var(--radius-md);">
              <div style="font-size: var(--font-size-xs); color: var(--color-text-secondary); line-height: 1.5;">
                ✨ <strong>AI Grounding Engine:</strong> Your custom questions will be generated using LangGraph Map-Reduce parallelism and verified for 100% topic adherence and distinctness.
              </div>
            </div>
          </div>
        </div>
      </div>`;

    this.setupInteractivity(outlet);
  },

  setupInteractivity(outlet) {
    const form = outlet.querySelector('#custom-exam-form');
    const modePractice = outlet.querySelector('#mode-card-practice');
    const modeSimulation = outlet.querySelector('#mode-card-simulation');
    const durationGroup = outlet.querySelector('#duration-group');
    const durationInput = outlet.querySelector('#custom-duration');

    const countSelect = outlet.querySelector('#custom-count');
    const marksSelect = outlet.querySelector('#custom-marks-per-q');
    const negSelect = outlet.querySelector('#custom-neg-marks');
    const langSelect = outlet.querySelector('#custom-language');
    const diffSelect = outlet.querySelector('#custom-difficulty');

    const sumModeBadge = outlet.querySelector('#summary-mode-badge');
    const sumCount = outlet.querySelector('#sum-count');
    const sumMarksEach = outlet.querySelector('#sum-marks-each');
    const sumTotalMarks = outlet.querySelector('#sum-total-marks');
    const sumNeg = outlet.querySelector('#sum-neg');
    const sumLang = outlet.querySelector('#sum-lang');
    const sumDiff = outlet.querySelector('#sum-diff');
    const sumDur = outlet.querySelector('#sum-dur');

    const updateSummary = () => {
      const parsedCount = parseInt(countSelect.value, 10);
      const count = Number.isFinite(parsedCount) && parsedCount > 0 ? parsedCount : 0;
      const marksPerQ = parseFloat(marksSelect.value);
      const negMarks = parseFloat(negSelect.value);
      const lang = langSelect.options[langSelect.selectedIndex].text;
      const diff = diffSelect.options[diffSelect.selectedIndex].text;
      const dur = durationInput.value;

      sumCount.textContent = `${count} Qs`;
      sumMarksEach.textContent = `${marksPerQ.toFixed(1)} Mark${marksPerQ > 1 ? 's' : ''}`;
      sumTotalMarks.textContent = `${(count * marksPerQ).toFixed(1)} Marks`;
      sumNeg.textContent = negMarks === 0 ? 'None (0.00)' : `${negMarks.toFixed(2)} Marks`;
      sumLang.textContent = lang.split(' ')[0];
      sumDiff.textContent = diff.split(' ')[0];

      if (this.currentMode === 'practice') {
        sumModeBadge.textContent = '⚡ Practice Drill';
        sumModeBadge.className = 'badge badge-accent';
        sumDur.textContent = 'Instant per-Q';
      } else {
        sumModeBadge.textContent = '⏱️ Exam Simulation';
        sumModeBadge.className = 'badge badge-primary';
        sumDur.textContent = `${dur} min`;
      }
    };

    // Mode Toggle
    modePractice.addEventListener('click', () => {
      this.currentMode = 'practice';
      modePractice.style.border = '2px solid var(--color-primary)';
      modePractice.style.background = 'rgba(30, 64, 175, 0.05)';
      modeSimulation.style.border = '2px solid transparent';
      modeSimulation.style.background = 'var(--color-bg-alt)';
      durationGroup.style.display = 'none';
      updateSummary();
    });

    modeSimulation.addEventListener('click', () => {
      this.currentMode = 'simulation';
      modeSimulation.style.border = '2px solid var(--color-primary)';
      modeSimulation.style.background = 'rgba(30, 64, 175, 0.05)';
      modePractice.style.border = '2px solid transparent';
      modePractice.style.background = 'var(--color-bg-alt)';
      durationGroup.style.display = 'block';
      const count = parseInt(countSelect.value, 10);
      durationInput.value = Math.max(15, Math.round(count * 0.9));
      updateSummary();
    });

    // Inputs change listeners (including live typing on dynamic question count)
    [countSelect, marksSelect, negSelect, langSelect, diffSelect, durationInput].forEach(el => {
      el.addEventListener('change', updateSummary);
      el.addEventListener('input', updateSummary);
    });

    // Quick-select count chips
    outlet.querySelectorAll('.count-chip-btn').forEach(chip => {
      chip.addEventListener('click', () => {
        countSelect.value = chip.dataset.count;
        if (this.currentMode === 'simulation') {
          durationInput.value = Math.max(5, Math.round(parseInt(chip.dataset.count, 10) * 0.9));
        }
        updateSummary();
      });
    });

    // Presets
    outlet.querySelector('#preset-quick-10').addEventListener('click', () => {
      countSelect.value = '10';
      marksSelect.value = '1.0';
      negSelect.value = '0.25';
      modePractice.click();
      updateSummary();
      Utils.toast('Loaded Quick 10 Qs Drill preset', 'info');
    });

    outlet.querySelector('#preset-deep-25').addEventListener('click', () => {
      countSelect.value = '25';
      marksSelect.value = '2.0';
      negSelect.value = '0.333';
      modePractice.click();
      updateSummary();
      Utils.toast('Loaded 25 Qs Clinical Drill preset', 'info');
    });

    outlet.querySelector('#preset-mock-50').addEventListener('click', () => {
      countSelect.value = '50';
      marksSelect.value = '1.0';
      negSelect.value = '0.25';
      durationInput.value = '45';
      modeSimulation.click();
      updateSummary();
      Utils.toast('Loaded 50 Qs Timed Mock Paper preset', 'info');
    });

    // Form Submit Handler
    form.addEventListener('submit', async e => {
      e.preventDefault();
      const btn = outlet.querySelector('#generate-custom-btn');
      btn.disabled = true;

      const title = outlet.querySelector('#custom-title').value.trim();
      const subject = outlet.querySelector('#custom-subject').value.trim();
      const topicsText = outlet.querySelector('#custom-topics').value.trim();
      const count = parseInt(countSelect.value, 10);
      if (!Number.isFinite(count) || count < 1 || count > 200) {
        Utils.toast('Please enter a valid number of questions between 1 and 200.', 'warning');
        btn.disabled = false;
        return;
      }
      const marksPerQ = parseFloat(marksSelect.value);
      const negMarks = parseFloat(negSelect.value);
      const duration = parseInt(durationInput.value, 10);
      const language = langSelect.value;
      const difficulty = diffSelect.value;
      const groundingNotes = outlet.querySelector('#custom-notes')?.value?.trim() || null;

      const topicsList = topicsText ? topicsText.split(/[\n,]+/).map(s => s.trim()).filter(Boolean) : [subject];

      Utils.showLoading('Synthesizing Custom Paper', `AI is generating ${count} authentic questions on '${subject}' with priority topics...`);

      try {
        const payload = {
          user_id: Storage.getUserId(),
          exam_title: title,
          subject,
          topics: topicsList,
          topics_text: topicsText,
          question_count: count,
          marks_per_question: marksPerQ,
          negative_marking: negMarks,
          duration_minutes: this.currentMode === 'simulation' ? duration : null,
          language,
          difficulty,
          grounding_notes: groundingNotes,
          delivery_mode: this.currentMode,
        };

        const result = await API.startCustomExam(payload);
        const { delivery_mode, session, exam_id } = result;

        if (delivery_mode === 'practice') {
          Storage.savePracSession({
            sessionId: session.session_id,
            examId: exam_id,
            subject: session.subject,
            topic: session.topic || title,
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
          Router.navigate(`/exam/${exam_id}/practice/${session.session_id}`);
        } else {
          Storage.saveSimSession({
            sessionId: session.session_id,
            examId: exam_id,
            startedAt: Date.now(),
            timeLimitSeconds: session.time_limit_seconds,
            currentIndex: 0,
            answers: {},
            marked: {},
            timeSpent: {},
            fullSession: session,
          });
          Utils.hideLoading();
          Router.navigate(`/exam/${exam_id}/simulation/${session.session_id}`);
        }

      } catch (err) {
        Utils.hideLoading();
        btn.disabled = false;
        Utils.toast(err.message, 'error');
      }
    });

    updateSummary();
  },
};
