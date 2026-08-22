/**
 * Exam detail page — mode selection
 */
const ExamDetailPage = {
  async render(outlet, params) {
    const examId = params.examId;
    let exam, blueprint;

    try {
      [exam, blueprint] = await Promise.all([
        API.listBlueprints().then(list => list.find(e => e.exam_id === examId)),
        API.getBlueprint(examId),
      ]);
    } catch (err) {
      throw new Error(`Failed to load exam: ${err.message}`);
    }

    if (!exam) throw new Error('Exam not found');

    const subjects = blueprint?.subjects || [];
    const rules = blueprint?.rules || {};

    outlet.innerHTML = `
      <div class="container page-wrapper animate-fade-in">
        ${Utils.renderBreadcrumb([
          { label: 'Home', href: '#/' },
          { label: exam.title },
        ])}

        <div class="card mb-8">
          <div class="card-body">
            <span class="exam-card-badge">${Utils.escapeHtml(exam.conducting_body)}</span>
            <h1 class="page-title">${Utils.escapeHtml(exam.title)}</h1>
            ${exam.title_gu ? `<p class="text-secondary mb-4">${Utils.escapeHtml(exam.title_gu)}</p>` : ''}

            <div class="stats-grid mt-6">
              <div class="stat-card">
                <div class="stat-value">${exam.total_questions}</div>
                <div class="stat-label">Questions</div>
              </div>
              <div class="stat-card">
                <div class="stat-value">${exam.duration_minutes}</div>
                <div class="stat-label">Minutes</div>
              </div>
              <div class="stat-card">
                <div class="stat-value">${exam.total_marks || exam.total_questions}</div>
                <div class="stat-label">Total Marks</div>
              </div>
              <div class="stat-card">
                <div class="stat-value">${exam.negative_marking}</div>
                <div class="stat-label">Negative Mark</div>
              </div>
              <div class="stat-card">
                <div class="stat-value">${rules.pass_percentage || 40}%</div>
                <div class="stat-label">Pass Mark</div>
              </div>
              <div class="stat-card">
                <div class="stat-value">${subjects.length}</div>
                <div class="stat-label">Subjects</div>
              </div>
            </div>
          </div>
        </div>

        <h2 class="section-title">Select Practice Mode</h2>
        <p class="text-secondary mb-6">Choose how you want to prepare for this exam.</p>

        <div class="grid-2 mb-8">
          <div class="card card-hover mode-card" id="mode-simulation" tabindex="0" role="button">
            <div class="mode-icon simulation">⏱️</div>
            <h3 class="mode-title">Exam Simulation</h3>
            <p class="mode-desc">
              Full timed mock test with official rules, negative marking,
              question palette, and detailed report card after submission.
            </p>
            <button class="btn btn-primary mt-6">Start Simulation</button>
          </div>

          <div class="card card-hover mode-card" id="mode-practice" tabindex="0" role="button">
            <div class="mode-icon practice">🎯</div>
            <h3 class="mode-title">Topic Practice</h3>
            <p class="mode-desc">
              Focus on specific subjects and topics with instant feedback,
              explanations, and streak tracking after each answer.
            </p>
            <button class="btn btn-accent mt-6">Start Practice</button>
          </div>
        </div>

        <div class="card">
          <div class="card-header">📚 Syllabus Overview</div>
          <div class="card-body">
            <div class="grid-3">
              ${subjects.map(s => `
                <div class="card" style="box-shadow: none">
                  <div class="card-body" style="padding: var(--space-4)">
                    <h4 style="font-size: var(--font-size-sm); font-weight: 700; margin-bottom: var(--space-2)">
                      ${Utils.escapeHtml(s.name)}
                    </h4>
                    <p class="text-muted" style="font-size: var(--font-size-xs)">
                      ${(s.topics || []).length} topics · ${s.default_question_count || '—'} questions
                    </p>
                  </div>
                </div>
              `).join('')}
            </div>
          </div>
        </div>
      </div>`;

    const goSim = () => Router.navigate(`/exam/${examId}/simulation/setup`);
    const goPrac = () => Router.navigate(`/exam/${examId}/practice/setup`);

    outlet.querySelector('#mode-simulation').addEventListener('click', goSim);
    outlet.querySelector('#mode-practice').addEventListener('click', goPrac);

    outlet.querySelector('#mode-simulation').addEventListener('keydown', e => {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); goSim(); }
    });
    outlet.querySelector('#mode-practice').addEventListener('keydown', e => {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); goPrac(); }
    });
  },
};
