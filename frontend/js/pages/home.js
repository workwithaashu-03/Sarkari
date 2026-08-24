/**
 * Home page — exam listing with categorized filter tracks & hero
 */
const HomePage = {
  activeCategory: 'all',

  async render(outlet) {
    let exams = [];
    let health = null;

    try {
      [exams, health] = await Promise.all([
        API.listBlueprints(),
        API.health().catch(() => null),
      ]);
    } catch (err) {
      outlet.innerHTML = `
        <div class="container page-wrapper">
          <div class="empty-state">
            <div class="empty-icon">🔌</div>
            <h2 class="empty-title">Backend Offline</h2>
            <p class="empty-desc">${Utils.escapeHtml(err.message)}</p>
            <p class="text-muted mt-4" style="font-size: var(--font-size-sm)">
              Start the backend with: <code>python index.py</code>
            </p>
            <button class="btn btn-primary mt-6" onclick="location.reload()">Retry Connection</button>
          </div>
        </div>`;
      return;
    }

    const examCount = exams.length;
    const totalQuestions = exams.reduce((s, e) => s + (e.total_questions || 0), 0);

    const counts = {
      all: examCount,
      nursing_gujarat: exams.filter(e => this.getExamCategory(e.exam_id) === 'nursing_gujarat').length,
      admin_police: exams.filter(e => this.getExamCategory(e.exam_id) === 'admin_police').length,
      nursing_pg: exams.filter(e => this.getExamCategory(e.exam_id) === 'nursing_pg').length,
      nursing_central: exams.filter(e => this.getExamCategory(e.exam_id) === 'nursing_central').length,
    };

    outlet.innerHTML = `
      <section class="hero">
        <div class="container hero-content animate-fade-in">
          <span class="hero-badge">🇮🇳 Gujarat Government & Nursing Recruitment Portal</span>
          <h1 class="hero-title">Practice Smart. Score Higher.</h1>
          <p class="hero-subtitle">
            AI-powered exam simulation & targeted topic practice with instant feedback.
            Specialized tracks for <strong>Gujarat State Nursing (GSSSB, CHO, AMC/SMC, FHW)</strong>, 
            <strong>Administrative (GPSC, CCE, Talati, Police)</strong>, <strong>MSc Nursing PG</strong>, and <strong>Central Exams (AIIMS NORCET, RRB, ESIC)</strong>.
          </p>
          <div class="hero-stats">
            <div class="hero-stat">
              <div class="hero-stat-value">${examCount}</div>
              <div class="hero-stat-label">Supported Exams</div>
            </div>
            <div class="hero-stat">
              <div class="hero-stat-value">${totalQuestions}+</div>
              <div class="hero-stat-label">Full Syllabus MCQs</div>
            </div>
            <div class="hero-stat">
              <div class="hero-stat-value">⚡ AI Engine</div>
              <div class="hero-stat-label">Map-Reduce Generator</div>
            </div>
          </div>

          <div style="margin-top: var(--space-6); display: flex; gap: var(--space-4); justify-content: center; flex-wrap: wrap;">
            <button class="btn btn-accent btn-lg" id="hero-custom-builder-btn" style="box-shadow: 0 4px 14px rgba(245, 158, 11, 0.35); font-weight: 700;">
              ✨ Build 100% Custom Test / Drill
            </button>
            <button class="btn btn-secondary btn-lg" id="hero-guide-btn" style="background: rgba(255, 255, 255, 0.15); color: #ffffff; border: 1px solid rgba(255, 255, 255, 0.3); font-weight: 600;">
              📖 How to Use Guide
            </button>
          </div>
        </div>
      </section>

      <div class="container animate-fade-in" style="margin-top: var(--space-6);">
        <div style="display: flex; justify-content: space-between; align-items: flex-end; flex-wrap: wrap; gap: var(--space-3); margin-bottom: var(--space-4);">
          <div>
            <h2 class="section-title" style="margin-bottom: 2px;">Choose Your Examination</h2>
            <p class="text-secondary" style="font-size: var(--font-size-sm);">Select an exam track below to start full paper simulation or topic drills.</p>
          </div>
          
          <!-- Category Filter Tabs with horizontal scroll fade wrapper -->
          <div class="filter-tabs-wrap">
            <div class="filter-tabs" id="category-filter-bar">
              <button class="btn btn-sm ${this.activeCategory === 'all' ? 'btn-primary' : 'btn-secondary'}" data-cat="all">All (${counts.all})</button>
              <button class="btn btn-sm ${this.activeCategory === 'nursing_gujarat' ? 'btn-primary' : 'btn-secondary'}" data-cat="nursing_gujarat">🩺 Gujarat Nursing (${counts.nursing_gujarat})</button>
              <button class="btn btn-sm ${this.activeCategory === 'admin_police' ? 'btn-primary' : 'btn-secondary'}" data-cat="admin_police">🏛️ Admin & Police (${counts.admin_police})</button>
              <button class="btn btn-sm ${this.activeCategory === 'nursing_pg' ? 'btn-primary' : 'btn-secondary'}" data-cat="nursing_pg">🎓 MSc PG (${counts.nursing_pg})</button>
              <button class="btn btn-sm ${this.activeCategory === 'nursing_central' ? 'btn-primary' : 'btn-secondary'}" data-cat="nursing_central">🏥 Central (${counts.nursing_central})</button>
            </div>
          </div>
        </div>

        <div class="grid-2" id="exam-grid">
          ${this.renderFilteredExams(exams)}
        </div>
      </div>`;

    // Filter button handlers
    outlet.querySelectorAll('#category-filter-bar button').forEach(btn => {
      btn.addEventListener('click', () => {
        this.activeCategory = btn.dataset.cat;
        outlet.querySelectorAll('#category-filter-bar button').forEach(b => {
          b.className = `btn btn-sm ${b.dataset.cat === this.activeCategory ? 'btn-primary' : 'btn-secondary'}`;
        });
        const grid = outlet.querySelector('#exam-grid');
        grid.innerHTML = this.renderFilteredExams(exams);
        this.attachCardListeners(outlet);
      });
    });

    // Hero custom builder button handler
    outlet.querySelector('#hero-custom-builder-btn')?.addEventListener('click', () => {
      Router.navigate('/custom-builder');
    });

    // Hero guide button handler
    outlet.querySelector('#hero-guide-btn')?.addEventListener('click', () => {
      Router.navigate('/how-to-use');
    });

    this.attachCardListeners(outlet);
  },

  getExamCategory(examId) {
    if (!examId) return 'admin_police';
    const id = String(examId).toLowerCase();

    // 1. Central / All-India Central Govt Medical & Nursing
    if (['aiims_norcet', 'rrb_staff_nurse', 'esic_nursing_officer'].includes(id) ||
        id.includes('aiims') || id.includes('norcet') || id.includes('rrb') || id.includes('esic') || id.includes('upsc')) {
      return 'nursing_central';
    }

    // 2. Higher Education & Postgraduate Nursing Entrance
    if (['gujarat_msc_nursing'].includes(id) ||
        id.includes('msc') || id.includes('post_basic') || id.includes('mphil') || id.includes('pg_entrance')) {
      return 'nursing_pg';
    }

    // 3. Gujarat State Nursing & Paramedical / Health Recruitment
    if (['gsssb_staff_nurse', 'phc_staff_nurse_gujarat', 'gmers_staff_nurse', 'civil_hospital_staff_nurse_gujarat', 'nuhm_urban_health_gujarat', 'gpssb_fhw_anm', 'amc_smc_staff_nurse', 'gpsc_nursing_tutor', 'nhm_gujarat_cho'].includes(id) ||
        id.includes('nurse') || id.includes('fhw') || id.includes('anm') || id.includes('cho') || id.includes('tutor') || id.includes('health') || id.includes('gmers') || id.includes('nuhm') || id.includes('phc') || id.includes('civil')) {
      return 'nursing_gujarat';
    }

    // 4. Gujarat State Administration, Police, Education & Civil Services
    if (['gpsc_class_1_2', 'gsssb_cce_group_ab', 'gpssb_talati', 'gujarat_police_lrd', 'tat_tet'].includes(id) ||
        id.includes('gpsc') || id.includes('cce') || id.includes('talati') || id.includes('police') || id.includes('constable') || id.includes('tet') || id.includes('tat') || id.includes('clerk')) {
      return 'admin_police';
    }

    return 'admin_police';
  },

  getCategoryBadge(examId) {
    const cat = this.getExamCategory(examId);
    if (cat === 'nursing_gujarat') return '<span class="badge" style="background: rgba(16, 185, 129, 0.15); color: #059669;">🩺 Gujarat State Nursing</span>';
    if (cat === 'admin_police') return '<span class="badge" style="background: rgba(59, 130, 246, 0.15); color: #2563eb;">🏛️ Admin & Police</span>';
    if (cat === 'nursing_pg') return '<span class="badge" style="background: rgba(168, 85, 247, 0.15); color: #7c3aed;">🎓 Higher Ed / PG Entrance</span>';
    if (cat === 'nursing_central') return '<span class="badge" style="background: rgba(236, 72, 153, 0.15); color: #db2777;">🏥 Central / All-India</span>';
    return '<span class="badge">Government</span>';
  },

  renderFilteredExams(exams) {
    const filtered = exams.filter(e => {
      if (this.activeCategory === 'all') return true;
      return this.getExamCategory(e.exam_id) === this.activeCategory;
    });

    if (!filtered.length) {
      return `<div class="empty-state" style="grid-column: 1 / -1;"><p>No exams found in this category.</p></div>`;
    }

    return filtered.map(exam => this.renderExamCard(exam)).join('');
  },

  attachCardListeners(outlet) {
    outlet.querySelectorAll('[data-exam-id]').forEach(card => {
      card.addEventListener('click', () => {
        Router.navigate(`/exam/${card.dataset.examId}`);
      });
    });
  },

  renderExamCard(exam) {
    const langs = (exam.supported_languages || []).map(l => l.toUpperCase()).join(', ');
    const badgeHtml = this.getCategoryBadge(exam.exam_id);

    return `
      <article class="card card-hover exam-card" data-exam-id="${exam.exam_id}" tabindex="0" role="button"
               aria-label="Open ${Utils.escapeHtml(exam.title)}" style="position: relative; transition: all 0.2s ease;">
        <div class="card-body">
          <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: var(--space-2); margin-bottom: var(--space-2);">
            <span class="exam-card-badge">${Utils.escapeHtml(exam.conducting_body || 'Gujarat')}</span>
            ${badgeHtml}
          </div>
          <h3 class="exam-card-title">${Utils.escapeHtml(exam.title)}</h3>
          ${exam.title_gu ? `<p class="text-secondary" style="font-size: var(--font-size-sm); margin-top: var(--space-1);">${Utils.escapeHtml(exam.title_gu)}</p>` : ''}
          <div class="exam-meta-item mt-4">
            <span>📅</span> <span>${Utils.escapeHtml(exam.notification_cycle || '2025-26')}</span>
          </div>
          <div class="exam-card-meta">
            <div class="exam-meta-item">
              <span>📝</span> <strong>${exam.total_questions}</strong> Questions
            </div>
            <div class="exam-meta-item">
              <span>⏱️</span> <strong>${exam.duration_minutes}</strong> min
            </div>
            <div class="exam-meta-item">
              <span>📊</span> <strong>${exam.negative_marking}</strong> neg.
            </div>
            <div class="exam-meta-item">
              <span>🌐</span> ${langs}
            </div>
          </div>
        </div>
      </article>`;
  },
};
