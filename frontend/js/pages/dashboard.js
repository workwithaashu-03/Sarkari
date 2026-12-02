/**
 * Candidate Performance Dashboard page
 */
const DashboardPage = {
  async render(outlet) {
    const user = Storage.getUser();
    const userId = Storage.getUserId();

    Utils.showLoading('Loading Dashboard', 'Aggregating candidate performance metrics and subject mastery...');

    try {
      const data = await API.getDashboard(userId);
      Utils.hideLoading();

      const candidateName = user?.name || data.user?.name || 'Candidate';
      const targetExam = data.user?.target_exam || 'General Gujarat Govt Exams';
      const targetExamTitle = targetExam.replace(/_/g, ' ').toUpperCase();

      outlet.innerHTML = `
        <div class="container page-wrapper animate-fade-in">
          ${Utils.renderBreadcrumb([
            { label: 'Home', href: '#/' },
            { label: 'Candidate Dashboard' },
          ])}

          <!-- Welcome Header -->
          <div class="card" style="background: linear-gradient(135deg, var(--color-primary-dark) 0%, var(--color-primary) 100%); color: #ffffff; padding: var(--space-6); border-radius: var(--radius-lg); margin-bottom: var(--space-6); box-shadow: var(--shadow-md);">
            <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: var(--space-4);">
              <div style="display: flex; align-items: center; gap: var(--space-4);">
                <div style="width: 56px; height: 56px; border-radius: 50%; background: rgba(255,255,255,0.2); display: flex; align-items: center; justify-content: center; font-size: 24px; font-weight: 800; border: 2px solid rgba(255,255,255,0.4); flex-shrink: 0;">
                  ${candidateName.charAt(0).toUpperCase()}
                </div>
                <div>
                  <h1 style="font-size: var(--font-size-2xl); font-weight: 800; color: #ffffff; margin-bottom: 2px; line-height: 1.2;">
                    Welcome, ${candidateName}! 👋
                  </h1>
                  <div style="display: flex; align-items: center; gap: var(--space-2); flex-wrap: wrap;">
                    <span class="badge" style="background: rgba(255,255,255,0.25); color: #ffffff; font-size: 11px;">
                      🎯 Target: ${targetExamTitle}
                    </span>
                    <span style="font-size: var(--font-size-xs); opacity: 0.9;">
                      Candidate ID: <code>${userId.slice(0, 10)}...</code>
                    </span>
                  </div>
                </div>
              </div>

              <div style="display: flex; gap: var(--space-2); flex-wrap: wrap; width: 100%; max-width: 420px;">
                <button class="btn btn-sm btn-accent" onclick="Router.navigate('/custom-builder')" style="font-weight: 700; flex: 1; min-width: 140px;">
                  ✨ Create Custom Test
                </button>
                <button class="btn btn-sm" onclick="Router.navigate('/profile')" style="background: rgba(255,255,255,0.25); color: #ffffff; border: 1px solid rgba(255,255,255,0.4); font-weight: 600; flex: 1; min-width: 100px;">
                  👤 Edit Profile
                </button>
                <button class="btn btn-sm" onclick="Router.navigate('/history')" style="background: rgba(255,255,255,0.15); color: #ffffff; border: 1px solid rgba(255,255,255,0.3); flex: 1; min-width: 100px;">
                  📋 History
                </button>
              </div>
            </div>
          </div>

          <!-- Sarkari Safar Rank Climb Banner -->
          ${data.rank_climb_profile ? `
            <div class="card" style="background: linear-gradient(135deg, #172341 0%, #1f2e54 100%); color: #ffffff; border: 1px solid rgba(231, 166, 60, 0.3); border-radius: var(--radius-md); padding: var(--space-4) var(--space-5); margin-bottom: var(--space-6); display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: var(--space-4); box-shadow: var(--shadow-sm);">
              <div style="display: flex; align-items: center; gap: var(--space-3); flex: 1; min-width: 260px;">
                <div style="font-size: 32px; width: 48px; height: 48px; border-radius: 50%; background: rgba(231, 166, 60, 0.15); display: flex; align-items: center; justify-content: center; flex-shrink: 0;">
                  ${data.rank_climb_profile.rank_badge || '🌱'}
                </div>
                <div style="flex: 1;">
                  <div style="display: flex; align-items: center; gap: var(--space-2); margin-bottom: 2px;">
                    <span style="font-size: 11px; text-transform: uppercase; letter-spacing: 0.1em; color: #e7a63c; font-weight: 700;">Sarkari Cadre Standing</span>
                    <span class="badge" style="background: rgba(231, 166, 60, 0.2); color: #e7a63c; font-size: 10px; font-weight: 700;">${data.rank_climb_profile.total_xp || 0} XP</span>
                  </div>
                  <div style="font-size: var(--font-size-base); font-weight: 800; color: #ffffff;">
                    ${data.rank_climb_profile.rank_name} (${data.rank_climb_profile.rank_name_gu || ''})
                  </div>
                  <div style="height: 6px; border-radius: 999px; background: rgba(255,255,255,0.1); margin-top: 6px; overflow: hidden; max-width: 320px;">
                    <div style="height: 100%; background: #e7a63c; width: ${data.rank_climb_profile.progress_percentage || 0}%;"></div>
                  </div>
                </div>
              </div>
              <button class="btn btn-sm" onclick="Router.navigate('/rank-climb')" style="background: #e7a63c; color: #172341; font-weight: 800; border: none; flex-shrink: 0; box-shadow: var(--shadow-sm);">
                🏆 Play Speed Round →
              </button>
            </div>
          ` : ''}

          <!-- 4 KPI Metrics Grid -->
          <div class="grid-4" style="margin-bottom: var(--space-6);">
            <div class="card stat-card">
              <div class="stat-value" style="color: var(--color-primary);">${data.total_tests_taken}</div>
              <div class="stat-label">Total Tests Taken</div>
            </div>
            <div class="card stat-card">
              <div class="stat-value" style="color: var(--color-accent);">${data.total_questions_solved}</div>
              <div class="stat-label">Questions Solved</div>
            </div>
            <div class="card stat-card">
              <div class="stat-value" style="color: ${data.overall_accuracy_percentage >= 70 ? 'var(--color-success)' : 'var(--color-warning)'};">
                ${data.overall_accuracy_percentage}%
              </div>
              <div class="stat-label">Overall Accuracy</div>
            </div>
            <div class="card stat-card">
              <div class="stat-value" style="color: #8b5cf6;">🔥 ${data.highest_streak}</div>
              <div class="stat-label">Highest Streak</div>
            </div>
          </div>

          <!-- AI Recommendation Box -->
          <div class="card" style="background: rgba(245, 158, 11, 0.06); border: 1px solid rgba(245, 158, 11, 0.3); border-radius: var(--radius-md); padding: var(--space-4); margin-bottom: var(--space-6); display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: var(--space-4);">
            <div style="flex: 1; min-width: 260px;">
              <div style="font-weight: 700; color: #b45309; margin-bottom: 2px; display: flex; align-items: center; gap: var(--space-2);">
                <span>🤖 AI Performance Diagnostic</span>
              </div>
              <p style="font-size: var(--font-size-sm); color: var(--color-text); margin: 0;">
                ${data.ai_study_recommendation}
              </p>
            </div>
            ${data.recommended_topic ? `
              <button class="btn btn-sm btn-accent" id="launch-rec-drill-btn" style="flex-shrink: 0;">
                ⚡ Launch 10 Qs Drill on ${data.recommended_topic.slice(0, 16)}...
              </button>
            ` : ''}
          </div>

          <div class="dashboard-main-grid">
            
            <!-- Subject Mastery Radar -->
            <div class="card" style="padding: var(--space-5);">
              <h2 class="section-title" style="font-size: var(--font-size-lg); margin-bottom: var(--space-4); display: flex; justify-content: space-between; align-items: center;">
                <span>📊 Subject Mastery Radar</span>
                <span class="badge" style="font-size: 10px;">${data.subject_mastery.length} Subjects</span>
              </h2>

              ${data.subject_mastery.length === 0 ? `
                <p class="text-secondary" style="font-size: var(--font-size-sm); text-align: center; padding: var(--space-6);">
                  No subject attempts recorded yet. Take practice drills to unlock your mastery breakdown!
                </p>
              ` : `
                <div style="display: flex; flex-direction: column; gap: var(--space-4);">
                  ${data.subject_mastery.map(m => {
                    let barColor = 'var(--color-danger)';
                    let badgeClass = 'badge-danger';
                    if (m.accuracy_percentage >= 80) { barColor = 'var(--color-success)'; badgeClass = 'badge-success'; }
                    else if (m.accuracy_percentage >= 65) { barColor = 'var(--color-primary)'; badgeClass = 'badge-primary'; }
                    else if (m.accuracy_percentage >= 50) { barColor = 'var(--color-warning)'; badgeClass = 'badge-warning'; }

                    return `
                      <div>
                        <div style="display: flex; justify-content: space-between; font-size: var(--font-size-sm); margin-bottom: var(--space-1); gap: var(--space-2);">
                          <strong style="color: var(--color-text); word-break: break-word;">${m.subject}</strong>
                          <span style="font-weight: 700; color: ${barColor}; flex-shrink: 0;">${m.accuracy_percentage}% (${m.correct_count}/${m.total_attempted})</span>
                        </div>
                        <div style="height: 8px; background: var(--color-bg-alt); border-radius: var(--radius-full); overflow: hidden;">
                          <div style="width: ${m.accuracy_percentage}%; height: 100%; background: ${barColor}; transition: width 0.6s ease;"></div>
                        </div>
                      </div>
                    `;
                  }).join('')}
                </div>
              `}
            </div>

            <!-- Recent Sessions Quick-List -->
            <div class="card" style="padding: var(--space-5);">
              <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-4);">
                <h2 class="section-title" style="font-size: var(--font-size-lg); margin: 0;">Recent Test Sessions</h2>
                <button class="btn btn-ghost btn-sm" onclick="Router.navigate('/history')">View All →</button>
              </div>

              ${data.recent_sessions.length === 0 ? `
                <p class="text-secondary" style="font-size: var(--font-size-sm); text-align: center; padding: var(--space-6);">
                  No recent tests found. Launch an exam simulation to get started!
                </p>
              ` : `
                <div style="display: flex; flex-direction: column; gap: var(--space-3);">
                  ${data.recent_sessions.slice(0, 5).map(s => `
                    <div style="display: flex; justify-content: space-between; align-items: center; padding: var(--space-3); background: var(--color-bg-alt); border-radius: var(--radius-md); gap: var(--space-3); flex-wrap: wrap;">
                      <div style="min-width: 180px; flex: 1;">
                        <div style="font-weight: 700; font-size: var(--font-size-sm); color: var(--color-text);">
                          ${s.exam_title}
                        </div>
                        <div style="font-size: var(--font-size-xs); color: var(--color-text-secondary);">
                          ${s.mode === 'simulation' ? '⏱️ Simulation' : '⚡ Drill'} • ${s.subject || 'All Subjects'} • ${new Date(s.timestamp).toLocaleDateString()}
                        </div>
                      </div>
                      <div style="display: flex; align-items: center; gap: var(--space-2); flex-wrap: wrap;">
                        ${s.status === 'Pending' || s.status === 'In Progress'
                          ? `<span class="badge badge-warning" style="font-size: 11px;">⏳ Pending</span>
                             <button class="btn btn-sm btn-accent" onclick="Router.navigate('/exam/${s.exam_id}/${s.mode === 'simulation' ? 'simulation' : 'practice'}/${s.session_id}')" style="font-size: 11px; padding: 4px 10px; font-weight: 700;">
                               ▶ Resume
                             </button>`
                          : `<span class="badge ${s.accuracy_percentage >= 60 ? 'badge-success' : 'badge-warning'}" style="font-size: 11px;">
                               ${s.score.toFixed(1)} / ${s.total_marks.toFixed(0)} (${s.accuracy_percentage}%)
                             </span>
                             <button class="btn btn-sm btn-secondary" onclick="Router.navigate('/review/${s.session_id}')" style="font-size: 11px; padding: 4px 10px;">
                               🔍 Review
                             </button>`}
                      </div>
                    </div>
                  `).join('')}
                </div>
              `}
            </div>

          </div>

        </div>`;

      // Recommendation drill button
      outlet.querySelector('#launch-rec-drill-btn')?.addEventListener('click', () => {
        Router.navigate(`/custom-builder`);
      });

    } catch (err) {
      Utils.hideLoading();
      outlet.innerHTML = `
        <div class="container page-wrapper text-center">
          <h2>Could not load candidate dashboard</h2>
          <p class="text-secondary">${err.message}</p>
          <button class="btn btn-primary mt-4" onclick="Router.navigate('/')">Go to Home</button>
        </div>`;
    }
  },
};
