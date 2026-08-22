/**
 * Sarkari Safar: Rank Climb Gamification Page (Feature: Gamified Sarkari Rank Progression)
 */
const RankClimbPage = {
  RANKS: [
    { index: 0, name: "Talati-cum-Mantri", name_gu: "તલાટી-કમ-મંત્રી", xp: 0, badge: "🌱", desc: "Village Panchayat Secretary" },
    { index: 1, name: "Junior Clerk", name_gu: "જુનિયર ક્લાર્ક", xp: 150, badge: "📜", desc: "District Office Support" },
    { index: 2, name: "Senior Clerk", name_gu: "સિનીયર ક્લાર્ક", xp: 350, badge: "📁", desc: "Departmental Supervisor" },
    { index: 3, name: "Nayab Mamlatdar", name_gu: "નાયબ મામલતદાર", xp: 600, badge: "⚖️", desc: "Sub-Divisional Revenue Officer" },
    { index: 4, name: "Mamlatdar", name_gu: "મામલતદાર", xp: 900, badge: "🏛️", desc: "Taluka Executive Magistrate" },
    { index: 5, name: "Section Officer", name_gu: "સેક્શન ઓફિસર", xp: 1300, badge: "🏢", desc: "State Secretariat Branch Officer" },
    { index: 6, name: "Deputy Collector", name_gu: "નાયબ કલેક્ટર", xp: 1800, badge: "⭐", desc: "Sub-Divisional Magistrate (GAS)" },
    { index: 7, name: "District Collector", name_gu: "જિલ્લા કલેક્ટર", xp: 2500, badge: "👑", desc: "District Magistrate & Apex Leader (IAS)" },
  ],

  state: {
    view: 'hub', // 'hub' | 'playing' | 'round_end'
    blueprints: [],
    selectedExamId: 'gsssb_staff_nurse',
    selectedLanguage: 'gu',
    profile: null,
    leaderboard: null,
    activeSession: null,
    currentQuestion: null,
    questionIndex: 0,
    totalQuestions: 10,
    streak: 0,
    roundBestStreak: 0,
    roundCorrectCount: 0,
    roundWrongCount: 0,
    roundXpGained: 0,
    roundXpPenalty: 0,
    isAnswered: false,
    timeLeft: 15.0,
    timerInterval: null,
    startTime: null,
    isLoading: false,
    errorMessage: null,
  },

  async render(outlet) {
    if (!Storage.isLoggedIn()) {
      outlet.innerHTML = `
        <div class="container page-wrapper animate-fade-in" style="max-width: 560px; margin: var(--space-12) auto; text-align: center;">
          <div class="card" style="padding: var(--space-8); box-shadow: var(--shadow-lg);">
            <div style="font-size: 48px; margin-bottom: var(--space-3);">🏆</div>
            <h1 style="font-size: var(--font-size-2xl); font-weight: 800; margin-bottom: var(--space-2);">Sarkari Safar: Rank Climb</h1>
            <p class="text-secondary" style="margin-bottom: var(--space-6);">
              Sign in to play daily speed rounds, earn XP, and climb the Gujarat administrative hierarchy from Talati to District Collector!
            </p>
            <button class="btn btn-primary btn-lg" style="width: 100%; font-weight: 700;" onclick="Router.navigate('/login')">
              🔑 Sign In to Play
            </button>
          </div>
        </div>
      `;
      return;
    }

    this.state.view = 'hub';
    this.clearIntervalTimer();

    outlet.innerHTML = `
      <div class="container page-wrapper animate-fade-in">
        <div style="text-align: center; padding: var(--space-16);">
          <div class="spinner" style="margin: 0 auto var(--space-4);"></div>
          <p style="font-weight: 700; color: var(--color-text);">Loading Sarkari Safar Rank Hub...</p>
        </div>
      </div>
    `;

    try {
      const [blueprints, profile, leaderboard] = await Promise.all([
        API.listBlueprints(),
        API.getRankClimbProfile(),
        API.getRankClimbLeaderboard(15).catch(() => ({ leaderboard: [], total_players: 0 })),
      ]);

      this.state.blueprints = blueprints || [];
      this.state.profile = profile;
      this.state.leaderboard = leaderboard;

      // Default selected exam to user's target exam if available
      const user = Storage.getUser();
      if (user && user.target_exam) {
        this.state.selectedExamId = user.target_exam;
      } else if (this.state.blueprints.length > 0) {
        this.state.selectedExamId = this.state.blueprints[0].exam_id;
      }

      this.renderHubView(outlet);
    } catch (err) {
      console.error('[RankClimb] Failed to load hub:', err);
      outlet.innerHTML = `
        <div class="container page-wrapper">
          <div class="empty-state">
            <div class="empty-icon">⚠️</div>
            <h2 class="empty-title">Could not load Sarkari Safar</h2>
            <p class="empty-desc">${Utils.escapeHtml(err.message)}</p>
            <button class="btn btn-primary" onclick="RankClimbPage.render(document.getElementById('app-outlet'))">Try Again</button>
          </div>
        </div>
      `;
    }
  },

  renderHubView(outlet) {
    const prof = this.state.profile || {
      total_xp: 0,
      rank_index: 0,
      rank_name: "Talati-cum-Mantri",
      rank_name_gu: "તલાટી-કમ-મંત્રી",
      rank_badge: "🌱",
      next_rank_name: "Junior Clerk",
      xp_needed_for_next: 150,
      progress_percentage: 0.0,
      all_time_best_streak: 0,
      total_sessions_played: 0,
    };

    const curIdx = prof.rank_index || 0;
    const leaderboardEntries = this.state.leaderboard?.leaderboard || [];

    outlet.innerHTML = `
      <div class="container page-wrapper animate-fade-in">
        ${Utils.renderBreadcrumb([
          { label: 'Home', href: '#/' },
          { label: 'Sarkari Safar: Rank Climb' },
        ])}

        <!-- Header Hero Banner -->
        <div class="card" style="background: linear-gradient(135deg, #172341 0%, #1f2e54 100%); color: #f6f1e4; padding: var(--space-8); border-radius: var(--radius-lg); margin-bottom: var(--space-6); box-shadow: var(--shadow-lg); border: 1px solid rgba(231, 166, 60, 0.2);">
          <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: var(--space-4);">
            <div>
              <div style="font-size: 11px; letter-spacing: 0.14em; text-transform: uppercase; color: #e7a63c; font-weight: 700; margin-bottom: 4px;">
                ⚡ Speed Arena · Daily Round
              </div>
              <h1 style="font-size: clamp(24px, 3.5vw, 36px); font-weight: 800; color: #ffffff; margin: 0 0 6px;">
                Sarkari Safar — Rank Climb
              </h1>
              <p style="font-size: var(--font-size-sm); color: #93a0be; margin: 0; max-width: 580px;">
                Answer fast under 15 seconds, maintain streaks, and climb from <strong>Talati</strong> to <strong>District Collector</strong>!
              </p>
            </div>

            <div style="text-align: right; background: rgba(0,0,0,0.25); padding: var(--space-3) var(--space-5); border-radius: var(--radius-md); border: 1px solid rgba(255,255,255,0.08);">
              <div style="font-size: 12px; color: #e7a63c; font-weight: 700;">YOUR SARKARI RANK</div>
              <div style="font-size: var(--font-size-xl); font-weight: 800; color: #ffffff;">
                ${prof.rank_badge} ${prof.rank_name}
              </div>
              <div style="font-size: var(--font-size-xs); color: #93a0be;">
                ${prof.total_xp} Total XP · ${prof.next_rank_name ? `${prof.xp_needed_for_next} XP to ${prof.next_rank_name}` : 'Top Rank Reached'}
              </div>
            </div>
          </div>
        </div>

        <div style="display: grid; grid-template-columns: 1.4fr 1fr; gap: var(--space-6);" class="dashboard-main-grid">
          
          <!-- Left Column: Start Round Setup -->
          <div style="display: flex; flex-direction: column; gap: var(--space-6);">
            
            <div class="card" style="padding: var(--space-6);">
              <h2 class="section-title" style="font-size: var(--font-size-lg); margin-bottom: var(--space-4);">
                🎮 Launch New Speed Round
              </h2>

              <div class="form-group">
                <label class="form-label" for="rc-exam-select">Select Exam Blueprint Track</label>
                <select class="form-select" id="rc-exam-select">
                  ${this.state.blueprints.map(bp => `
                    <option value="${bp.exam_id}" ${bp.exam_id === this.state.selectedExamId ? 'selected' : ''}>
                      ${Utils.escapeHtml(bp.title)} (${bp.total_questions || 100} Qs Blueprint)
                    </option>
                  `).join('')}
                </select>
              </div>

              <div style="display: grid; grid-template-columns: 1fr 1fr; gap: var(--space-4);" class="setup-grid">
                <div class="form-group">
                  <label class="form-label" for="rc-lang-select">Language</label>
                  <select class="form-select" id="rc-lang-select">
                    <option value="gu" ${this.state.selectedLanguage === 'gu' ? 'selected' : ''}>ગુજરાતી (Gujarati)</option>
                    <option value="en" ${this.state.selectedLanguage === 'en' ? 'selected' : ''}>English</option>
                  </select>
                </div>

                <div class="form-group">
                  <label class="form-label" for="rc-count-select">Questions per Round</label>
                  <select class="form-select" id="rc-count-select">
                    <option value="10" selected>10 Questions (Standard Round)</option>
                    <option value="5">5 Questions (Quick Blitz)</option>
                    <option value="15">15 Questions (Endurance)</option>
                  </select>
                </div>
              </div>

              <!-- Scoring Guide Banner -->
              <div style="background: var(--color-bg-alt); padding: var(--space-4); border-radius: var(--radius-md); margin-bottom: var(--space-6); font-size: var(--font-size-xs); color: var(--color-text-secondary); line-height: 1.6;">
                <strong style="color: var(--color-text);">⚡ XP Scoring Rules:</strong><br>
                • <strong>+20 XP:</strong> Correct Answer Base<br>
                • <strong>Up to +15 XP:</strong> Speed Bonus (Faster answers = Higher XP!)<br>
                • <strong>Up to +20 XP:</strong> Streak Multiplier (Consecutive correct answers)<br>
                • <strong>-5 XP:</strong> Wrong answer or 15s countdown timeout
              </div>

              <button class="btn btn-primary btn-lg" id="btn-start-rank-round" style="width: 100%; font-weight: 800; font-size: var(--font-size-base); box-shadow: var(--shadow-md);">
                🚀 Start 10-Question Rank Climb Round
              </button>
            </div>

            <!-- Global Leaderboard Card -->
            <div class="card" style="padding: var(--space-6);">
              <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-4);">
                <h2 class="section-title" style="font-size: var(--font-size-base); margin: 0;">
                  👑 Top Sarkari Officers Leaderboard
                </h2>
                <span class="badge badge-accent" style="font-size: 11px;">${this.state.leaderboard?.total_players || 0} Candidates</span>
              </div>

              <div class="history-table-wrapper" style="max-height: 320px; overflow-y: auto;">
                <table class="table" style="width: 100%; border-collapse: collapse; font-size: var(--font-size-xs);">
                  <thead>
                    <tr style="text-align: left; border-bottom: 2px solid var(--color-border); color: var(--color-text-secondary);">
                      <th style="padding: var(--space-2);">#</th>
                      <th style="padding: var(--space-2);">Candidate</th>
                      <th style="padding: var(--space-2);">Rank</th>
                      <th style="padding: var(--space-2);">Total XP</th>
                      <th style="padding: var(--space-2);">Best Streak</th>
                    </tr>
                  </thead>
                  <tbody>
                    ${leaderboardEntries.length === 0 ? `
                      <tr><td colspan="5" style="text-align: center; padding: var(--space-6); color: var(--color-text-secondary);">No ranked players yet. Be the first to climb!</td></tr>
                    ` : leaderboardEntries.map((e, idx) => `
                      <tr style="border-bottom: 1px solid var(--color-border);">
                        <td style="padding: var(--space-2); font-weight: 800; color: ${idx === 0 ? '#e7a63c' : idx === 1 ? '#94a3b8' : idx === 2 ? '#b45309' : 'inherit'};">
                          ${idx === 0 ? '🥇' : idx === 1 ? '🥈' : idx === 2 ? '🥉' : e.rank_position}
                        </td>
                        <td style="padding: var(--space-2); font-weight: 700; color: var(--color-text);">
                          ${Utils.escapeHtml(e.name)}
                        </td>
                        <td style="padding: var(--space-2);">
                          <span class="badge" style="font-size: 10px;">${e.rank_badge} ${e.rank_name}</span>
                        </td>
                        <td style="padding: var(--space-2); font-weight: 800; color: var(--color-primary);">
                          ${e.total_xp} XP
                        </td>
                        <td style="padding: var(--space-2); color: #e7a63c; font-weight: 700;">
                          🔥 ${e.all_time_best_streak}
                        </td>
                      </tr>
                    `).join('')}
                  </tbody>
                </table>
              </div>
            </div>

          </div>

          <!-- Right Column: Interactive Sarkari Rank Ladder -->
          <div class="card" style="padding: var(--space-6); background: var(--color-bg); border: 1px solid var(--color-border);">
            <div style="margin-bottom: var(--space-4);">
              <div style="font-size: var(--font-size-lg); font-weight: 800; color: var(--color-text);">
                🏛️ Administrative Cadre Ladder
              </div>
              <div style="font-size: var(--font-size-xs); color: var(--color-text-secondary); margin-top: 2px;">
                ${prof.total_xp} XP Total · ${prof.next_rank_name ? `${prof.xp_needed_for_next} XP to ${prof.next_rank_name}` : 'Top Rank Reached'}
              </div>
              
              <!-- Progress Bar -->
              <div style="height: 8px; border-radius: 999px; background: var(--color-bg-alt); margin-top: var(--space-3); overflow: hidden; border: 1px solid var(--color-border);">
                <div style="height: 100%; background: linear-gradient(90deg, #e7a63c, #2f8f62); width: ${prof.progress_percentage}%; transition: width 0.6s ease;"></div>
              </div>
            </div>

            <!-- Hierarchy Rungs -->
            <div style="display: flex; flex-direction: column-reverse; gap: var(--space-2); border-left: 3px solid var(--color-border); margin-left: 12px; padding-left: 18px; position: relative;">
              ${this.RANKS.map((r, i) => {
                const isReached = i < curIdx;
                const isCurrent = i === curIdx;
                return `
                  <div style="position: relative; padding: 10px 12px; border-radius: var(--radius-md); background: ${isCurrent ? 'rgba(231, 166, 60, 0.12)' : isReached ? 'var(--color-bg-alt)' : 'transparent'}; border: 1px solid ${isCurrent ? '#e7a63c' : 'transparent'};">
                    <!-- Dot indicator -->
                    <div style="position: absolute; left: -26px; top: 50%; transform: translateY(-50%); width: 14px; height: 14px; border-radius: 50%; background: ${isCurrent ? '#e7a63c' : isReached ? '#2f8f62' : 'var(--color-bg-alt)'}; border: 2px solid #ffffff; box-shadow: ${isCurrent ? '0 0 0 3px rgba(231, 166, 60, 0.3)' : 'none'};"></div>
                    
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                      <div>
                        <strong style="font-size: var(--font-size-sm); color: ${isCurrent ? '#e7a63c' : isReached ? 'var(--color-text)' : 'var(--color-text-secondary)'};">
                          ${r.badge} ${r.name}
                        </strong>
                        <div style="font-size: 10px; color: var(--color-text-secondary);">${r.desc}</div>
                      </div>
                      <span class="badge" style="font-size: 10px; font-weight: 700; ${isCurrent ? 'background: #e7a63c; color: #172341;' : ''}">
                        ${r.xp} XP
                      </span>
                    </div>
                  </div>
                `;
              }).join('')}
            </div>

          </div>

        </div>

      </div>
    `;

    // Bind Hub Events
    outlet.querySelector('#rc-exam-select')?.addEventListener('change', (e) => {
      this.state.selectedExamId = e.target.value;
    });

    outlet.querySelector('#rc-lang-select')?.addEventListener('change', (e) => {
      this.state.selectedLanguage = e.target.value;
    });

    outlet.querySelector('#btn-start-rank-round')?.addEventListener('click', async () => {
      const examId = outlet.querySelector('#rc-exam-select').value;
      const lang = outlet.querySelector('#rc-lang-select').value;
      const count = parseInt(outlet.querySelector('#rc-count-select').value, 10) || 10;

      await this.startRound(outlet, { exam_id: examId, language: lang, question_count: count });
    });
  },

  async startRound(outlet, payload) {
    this.state.isLoading = true;
    this.state.roundBestStreak = 0;
    this.state.roundCorrectCount = 0;
    this.state.roundWrongCount = 0;
    this.state.roundXpGained = 0;
    this.state.roundXpPenalty = 0;
    this.state.streak = 0;
    this.state.isAnswered = false;

    outlet.innerHTML = `
      <div class="container page-wrapper animate-fade-in" style="max-width: 600px; margin: var(--space-12) auto; text-align: center;">
        <div class="card" style="padding: var(--space-8);">
          <div class="spinner" style="margin: 0 auto var(--space-4);"></div>
          <h2 style="font-size: var(--font-size-xl); font-weight: 800; margin-bottom: var(--space-2);">Preparing Sarkari Safar Round...</h2>
          <p class="text-secondary" style="font-size: var(--font-size-sm);">
            LangGraph Multi-Agent Engine is generating 10 fresh, psychometrically verified MCQs for ${payload.exam_id}...
          </p>
        </div>
      </div>
    `;

    try {
      const res = await API.startRankClimb(payload);
      this.state.activeSession = res;
      this.state.currentQuestion = res.first_question;
      this.state.questionIndex = 0;
      this.state.totalQuestions = res.total_questions;
      this.state.view = 'playing';

      this.renderGameStage(outlet);
    } catch (err) {
      console.error('[RankClimb] Failed to start:', err);
      Utils.toast(`Failed to start: ${err.message}`, 'danger');
      this.render(outlet);
    }
  },

  renderGameStage(outlet) {
    const q = this.state.currentQuestion;
    if (!q) return;

    const prof = this.state.profile;
    const curIdx = prof?.rank_index || 0;

    outlet.innerHTML = `
      <div class="container page-wrapper animate-fade-in" style="max-width: 960px; margin: 0 auto;">
        
        <!-- Header status bar -->
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-4); flex-wrap: wrap; gap: var(--space-2);">
          <button class="btn btn-ghost btn-sm" id="btn-quit-round">← Quit Round</button>
          
          <div style="display: flex; align-items: center; gap: var(--space-3);">
            <div style="font-size: var(--font-size-sm); color: var(--color-text-secondary);">
              Rank: <strong style="color: #e7a63c;">${prof.rank_badge} ${prof.rank_name}</strong>
            </div>
            <span class="badge badge-primary" id="rc-live-total-xp">${prof.total_xp} XP Total</span>
          </div>
        </div>

        <div style="display: grid; grid-template-columns: 1.5fr 1fr; gap: var(--space-6);" class="dashboard-main-grid">
          
          <!-- Left Question Card -->
          <div class="card" style="padding: var(--space-6); background: var(--color-bg); border-radius: var(--radius-lg); box-shadow: var(--shadow-md);">
            
            <!-- Top Card Action Bar -->
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-4);">
              <span class="badge badge-accent" style="font-size: 11px; text-transform: uppercase;">
                ${Utils.escapeHtml(q.subject || 'General Knowledge')}
              </span>

              <div style="display: flex; align-items: center; gap: var(--space-4);">
                <!-- Streak Badge -->
                <div style="font-size: var(--font-size-sm); font-weight: 700; color: #e7a63c; display: flex; align-items: center; gap: 4px;">
                  🔥 Streak <span id="rc-streak-val" style="font-size: 16px;">${this.state.streak}</span>
                </div>

                <!-- 15-Second Circular Timer Ring -->
                <div id="rc-timer-ring" style="--pct: 100; width: 44px; height: 44px; border-radius: 50%; background: conic-gradient(#e7a63c calc(var(--pct)*1%), var(--color-bg-alt) 0); display: flex; align-items: center; justify-content: center; flex-shrink: 0; transition: background 0.1s linear;">
                  <span id="rc-timer-val" style="width: 34px; height: 34px; border-radius: 50%; background: var(--color-bg); display: flex; align-items: center; justify-content: center; font-size: 13px; font-weight: 800; color: var(--color-text);">
                    15
                  </span>
                </div>
              </div>
            </div>

            <!-- Question Box -->
            <div style="background: var(--color-bg-alt); padding: var(--space-5); border-radius: var(--radius-md); margin-bottom: var(--space-4);">
              <p style="font-size: var(--font-size-lg); font-weight: 700; line-height: 1.4; color: var(--color-text); margin: 0;">
                ${Utils.escapeHtml(q.question_text)}
              </p>
            </div>

            <!-- 4 Option Buttons -->
            <div style="display: flex; flex-direction: column; gap: var(--space-3);" id="rc-options-container">
              ${q.options.map(opt => `
                <button 
                  class="btn btn-secondary opt-btn" 
                  data-opt-id="${opt.id}" 
                  style="text-align: left; justify-content: flex-start; padding: var(--space-3) var(--space-4); font-size: var(--font-size-base); font-weight: 600; border-radius: var(--radius-md); transition: transform 0.1s ease, border-color 0.1s ease; border: 1.5px solid var(--color-border); background: var(--color-bg); color: var(--color-text);"
                >
                  <span style="display: inline-flex; width: 26px; height: 26px; border-radius: 50%; background: var(--color-bg-alt); align-items: center; justify-content: center; font-size: 12px; font-weight: 800; margin-right: var(--space-3); flex-shrink: 0;">
                    ${opt.id}
                  </span>
                  <span>${Utils.escapeHtml(opt.text)}</span>
                </button>
              `).join('')}
            </div>

            <!-- Floating Feedback & Explanation Container -->
            <div id="rc-feedback-box" style="margin-top: var(--space-4); min-height: 24px;"></div>

            <!-- Card Footer -->
            <div style="display: flex; justify-content: space-between; align-items: center; margin-top: var(--space-4); font-size: var(--font-size-xs); color: var(--color-text-secondary); border-top: 1px solid var(--color-border); padding-top: var(--space-3);">
              <span>Question ${this.state.questionIndex + 1} of ${this.state.totalQuestions}</span>
              <span id="rc-xp-delta"></span>
            </div>

          </div>

          <!-- Right Column Ladder -->
          <div class="card" style="padding: var(--space-6); background: var(--color-bg); border: 1px solid var(--color-border);">
            <div style="margin-bottom: var(--space-4);">
              <div style="font-size: var(--font-size-base); font-weight: 800; color: var(--color-text);">
                🏛️ Rank Ladder
              </div>
              <div style="font-size: var(--font-size-xs); color: var(--color-text-secondary);" id="rc-ladder-sub">
                ${prof.total_xp} XP · ${prof.next_rank_name ? `${prof.xp_needed_for_next} XP to ${prof.next_rank_name}` : 'Top Rank'}
              </div>
              <div style="height: 6px; border-radius: 999px; background: var(--color-bg-alt); margin-top: var(--space-2); overflow: hidden;">
                <div id="rc-ladder-progress" style="height: 100%; background: #e7a63c; width: ${prof.progress_percentage}%; transition: width 0.4s ease;"></div>
              </div>
            </div>

            <div style="display: flex; flex-direction: column-reverse; gap: var(--space-2); border-left: 2px solid var(--color-border); margin-left: 8px; padding-left: 14px;" id="rc-ladder-rungs">
              ${this.renderLadderRungs(curIdx)}
            </div>
          </div>

        </div>

      </div>
    `;

    // Start 15-second countdown timer
    this.startQuestionTimer(outlet);

    // Bind Quit button
    outlet.querySelector('#btn-quit-round')?.addEventListener('click', () => {
      if (confirm('Are you sure you want to quit this round? Incomplete questions will not earn XP.')) {
        this.clearIntervalTimer();
        this.render(outlet);
      }
    });

    // Bind Option Clicks
    outlet.querySelectorAll('#rc-options-container .opt-btn').forEach(btn => {
      btn.addEventListener('click', async (e) => {
        const optId = e.currentTarget.dataset.optId;
        await this.handleAnswerSelect(outlet, optId);
      });
    });
  },

  renderLadderRungs(curIdx) {
    return this.RANKS.map((r, i) => {
      const isReached = i < curIdx;
      const isCurrent = i === curIdx;
      return `
        <div style="position: relative; padding: 6px 8px; border-radius: var(--radius-sm); background: ${isCurrent ? 'rgba(231, 166, 60, 0.15)' : 'transparent'};">
          <div style="position: absolute; left: -20px; top: 50%; transform: translateY(-50%); width: 10px; height: 10px; border-radius: 50%; background: ${isCurrent ? '#e7a63c' : isReached ? '#2f8f62' : 'var(--color-bg-alt)'}; border: 1.5px solid #ffffff; box-shadow: ${isCurrent ? '0 0 0 2px rgba(231, 166, 60, 0.4)' : 'none'};"></div>
          <div style="display: flex; justify-content: space-between; font-size: 11px;">
            <span style="font-weight: ${isCurrent ? '700' : '500'}; color: ${isCurrent ? '#e7a63c' : isReached ? 'var(--color-text)' : 'var(--color-text-secondary)'};">
              ${r.badge} ${r.name}
            </span>
            <span style="color: var(--color-text-secondary); font-size: 10px;">${r.xp} XP</span>
          </div>
        </div>
      `;
    }).join('');
  },

  startQuestionTimer(outlet) {
    this.clearIntervalTimer();
    this.state.timeLeft = 15.0;
    this.state.startTime = Date.now();
    this.state.isAnswered = false;

    const ring = outlet.querySelector('#rc-timer-ring');
    const val = outlet.querySelector('#rc-timer-val');

    this.state.timerInterval = setInterval(() => {
      const elapsed = (Date.now() - this.state.startTime) / 1000.0;
      this.state.timeLeft = Math.max(0.0, 15.0 - elapsed);

      const pct = (this.state.timeLeft / 15.0) * 100;
      if (ring) ring.style.setProperty('--pct', pct.toFixed(1));
      if (val) val.textContent = Math.ceil(this.state.timeLeft);

      if (this.state.timeLeft <= 0) {
        this.clearIntervalTimer();
        if (!this.state.isAnswered) {
          this.handleAnswerSelect(outlet, 'TIMEOUT');
        }
      }
    }, 100);
  },

  clearIntervalTimer() {
    if (this.state.timerInterval) {
      clearInterval(this.state.timerInterval);
      this.state.timerInterval = null;
    }
  },

  async handleAnswerSelect(outlet, selectedOptId) {
    if (this.state.isAnswered) return;
    this.state.isAnswered = true;
    this.clearIntervalTimer();

    const timeSpent = Math.min(15.0, (Date.now() - this.state.startTime) / 1000.0);
    const q = this.state.currentQuestion;

    // Disable all option buttons
    const optButtons = outlet.querySelectorAll('#rc-options-container .opt-btn');
    optButtons.forEach(b => {
      b.disabled = true;
      b.style.cursor = 'default';
    });

    try {
      const res = await API.submitRankClimbAnswer({
        session_id: this.state.activeSession.session_id,
        question_id: q.id,
        selected_option_id: selectedOptId,
        time_spent_seconds: timeSpent,
      });

      // Highlight options
      optButtons.forEach(b => {
        const id = b.dataset.optId;
        if (id === res.correct_option_id) {
          b.style.background = 'rgba(47, 143, 98, 0.15)';
          b.style.borderColor = '#2f8f62';
          b.style.color = '#2f8f62';
        } else if (id === selectedOptId && !res.is_correct) {
          b.style.background = 'rgba(178, 58, 46, 0.15)';
          b.style.borderColor = '#b23a2e';
          b.style.color = '#b23a2e';
        }
      });

      // Update round metrics
      this.state.streak = res.current_streak;
      this.state.roundBestStreak = Math.max(this.state.roundBestStreak, res.current_streak);
      if (res.is_correct) {
        this.state.roundCorrectCount++;
        this.state.roundXpGained += res.net_xp_gained;
      } else {
        this.state.roundWrongCount++;
        this.state.roundXpPenalty += res.penalty_xp;
      }

      // Update UI Counters
      const streakEl = outlet.querySelector('#rc-streak-val');
      if (streakEl) streakEl.textContent = res.current_streak;

      const totalXpEl = outlet.querySelector('#rc-live-total-xp');
      if (totalXpEl) totalXpEl.textContent = `${res.total_xp_now} XP Total`;

      // Floating Feedback Message
      const fbBox = outlet.querySelector('#rc-feedback-box');
      if (fbBox) {
        if (res.is_correct) {
          fbBox.innerHTML = `
            <div class="card" style="padding: var(--space-3) var(--space-4); background: rgba(47, 143, 98, 0.12); border: 1px solid #2f8f62; color: #2f8f62; border-radius: var(--radius-md); font-size: var(--font-size-sm); margin-bottom: var(--space-2);">
              <div style="font-weight: 800;">✓ Correct! +${res.net_xp_gained} XP (Base: ${res.base_xp} · Speed Bonus: +${res.speed_bonus_xp} · Streak Bonus: +${res.streak_bonus_xp})</div>
              ${res.explanation ? `<div style="font-size: var(--font-size-xs); color: var(--color-text); margin-top: 4px;"><strong>Explanation:</strong> ${Utils.escapeHtml(res.explanation)}</div>` : ''}
            </div>
          `;
        } else {
          fbBox.innerHTML = `
            <div class="card" style="padding: var(--space-3) var(--space-4); background: rgba(178, 58, 46, 0.12); border: 1px solid #b23a2e; color: #b23a2e; border-radius: var(--radius-md); font-size: var(--font-size-sm); margin-bottom: var(--space-2);">
              <div style="font-weight: 800;">✗ ${selectedOptId === 'TIMEOUT' ? 'Time Expired!' : 'Incorrect!'} -${res.penalty_xp} XP Penalty · Streak Reset</div>
              ${res.explanation ? `<div style="font-size: var(--font-size-xs); color: var(--color-text); margin-top: 4px;"><strong>Explanation:</strong> ${Utils.escapeHtml(res.explanation)}</div>` : ''}
            </div>
          `;
        }
      }

      // If Rank Up! Trigger Toast / Flash
      if (res.rank_up) {
        Utils.toast(`🎉 PROMOTION ACHIEVED! You are now a ${res.new_rank_name}!`, 'success');
      }

      // Update right ladder progress
      const curTierIdx = this.RANKS.findIndex(r => r.name === (res.new_rank_name || this.state.profile.rank_name));
      const ladderContainer = outlet.querySelector('#rc-ladder-rungs');
      if (ladderContainer && curTierIdx !== -1) {
        ladderContainer.innerHTML = this.renderLadderRungs(curTierIdx);
      }

      // Transition to next question or complete round after short delay
      setTimeout(async () => {
        if (res.is_round_completed) {
          await this.endRound(outlet);
        } else {
          this.state.currentQuestion = res.next_question;
          this.state.questionIndex = res.next_index;
          this.renderGameStage(outlet);
        }
      }, 1600);

    } catch (err) {
      console.error('[RankClimb] Submit answer error:', err);
      Utils.toast(`Error: ${err.message}`, 'danger');
    }
  },

  async endRound(outlet) {
    this.clearIntervalTimer();
    this.state.view = 'round_end';

    outlet.innerHTML = `
      <div class="container page-wrapper animate-fade-in" style="max-width: 680px; margin: var(--space-8) auto;">
        <div class="spinner" style="margin: var(--space-8) auto;"></div>
      </div>
    `;

    try {
      const summary = await API.getRankClimbSummary(this.state.activeSession.session_id);
      this.state.profile = summary.xp_profile;

      outlet.innerHTML = `
        <div class="container page-wrapper animate-fade-in" style="max-width: 680px; margin: var(--space-8) auto;">
          <div class="card" style="padding: var(--space-8); text-align: center; box-shadow: var(--shadow-lg); border-top: 4px solid #e7a63c;">
            
            <div style="font-size: 11px; letter-spacing: 0.14em; text-transform: uppercase; color: #e7a63c; font-weight: 700; margin-bottom: 6px;">
              Round Complete
            </div>
            
            <div style="font-size: 48px; margin-bottom: 2px;">
              ${summary.final_rank_badge}
            </div>

            <h1 style="font-size: var(--font-size-2xl); font-weight: 800; margin: 0 0 var(--space-1); color: var(--color-text);">
              ${summary.final_rank_name}
            </h1>

            <div style="font-size: var(--font-size-sm); color: var(--color-text-secondary); margin-bottom: var(--space-6);">
              ${summary.next_rank_name ? `${summary.xp_to_next_rank} XP to reach <strong>${summary.next_rank_name}</strong>` : 'Apex Rank Achieved! Maintain your daily streak.'}
            </div>

            <!-- Stats Row -->
            <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: var(--space-4); margin-bottom: var(--space-6); background: var(--color-bg-alt); padding: var(--space-4); border-radius: var(--radius-md);">
              <div>
                <div style="font-size: var(--font-size-2xl); font-weight: 800; color: #2f8f62;">+${summary.net_round_xp}</div>
                <div style="font-size: var(--font-size-xs); color: var(--color-text-secondary); text-transform: uppercase;">Net XP Earned</div>
              </div>
              <div>
                <div style="font-size: var(--font-size-2xl); font-weight: 800; color: var(--color-primary);">${summary.accuracy_percentage}%</div>
                <div style="font-size: var(--font-size-xs); color: var(--color-text-secondary); text-transform: uppercase;">Accuracy (${summary.correct_count}/${summary.total_questions})</div>
              </div>
              <div>
                <div style="font-size: var(--font-size-2xl); font-weight: 800; color: #e7a63c;">🔥 ${summary.best_streak_this_session}</div>
                <div style="font-size: var(--font-size-xs); color: var(--color-text-secondary); text-transform: uppercase;">Best Streak</div>
              </div>
            </div>

            <!-- Actions -->
            <div style="display: flex; gap: var(--space-3); justify-content: center; flex-wrap: wrap;">
              <button class="btn btn-primary btn-lg" id="btn-play-again" style="font-weight: 800;">
                🎮 Play Another Round
              </button>
              <button class="btn btn-secondary btn-lg" id="btn-back-hub">
                🏠 Back to Sarkari Hub
              </button>
            </div>

          </div>
        </div>
      `;

      outlet.querySelector('#btn-play-again')?.addEventListener('click', async () => {
        await this.startRound(outlet, {
          exam_id: summary.exam_id,
          language: 'gu',
          question_count: 10
        });
      });

      outlet.querySelector('#btn-back-hub')?.addEventListener('click', () => {
        this.render(outlet);
      });

    } catch (err) {
      console.error('[RankClimb] Summary load error:', err);
      this.render(outlet);
    }
  }
};
