/**
 * How to Use Page — Complete Candidate & User Guide for SarkariAI
 * Comprehensive walkthrough of all features: Simulation, Practice, Custom Builder, Rank Climb, Dashboard, and more.
 */
const HowToUsePage = {
  async render(outlet) {
    outlet.innerHTML = `
      <div class="container page-wrapper animate-fade-in" style="max-width: 1080px; margin: 0 auto;">
        
        ${Utils.renderBreadcrumb([
          { label: 'Home', href: '#/' },
          { label: 'How to Use SarkariAI' },
        ])}

        <!-- ── HERO / HEADER SECTION ── -->
        <section class="card guide-hero" style="background: linear-gradient(135deg, var(--color-primary-dark) 0%, #1e3a8a 50%, #0f172a 100%); color: #ffffff; border-radius: var(--radius-xl); padding: var(--space-8) var(--space-6); margin-bottom: var(--space-8); box-shadow: var(--shadow-xl); position: relative; overflow: hidden;">
          <div style="position: relative; z-index: 2; text-align: center; max-width: 800px; margin: 0 auto;">
            <div class="badge" style="background: rgba(234, 88, 12, 0.25); color: #fb923c; border: 1px solid rgba(251, 146, 60, 0.4); font-size: var(--font-size-xs); font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: var(--space-3); display: inline-flex; align-items: center; gap: 6px;">
              <span>📘 User Guide & Documentation</span>
              <span>•</span>
              <span>માર્ગદર્શિકા</span>
            </div>
            
            <h1 style="font-size: clamp(1.8rem, 4vw, 2.5rem); font-weight: 800; line-height: 1.2; margin-bottom: var(--space-3); color: #ffffff;">
              Master SarkariAI in 5 Minutes
            </h1>
            
            <p style="font-size: var(--font-size-base); opacity: 0.92; line-height: 1.6; margin-bottom: var(--space-6); color: #e2e8f0;">
              Your comprehensive guide to cracking Gujarat Government & Nursing recruitment exams. 
              Learn how to run AI mock simulations, solve targeted drills, build custom test papers, and climb the Sarkari rank ladder.
            </p>

            <!-- Quick Navigation Pills / Jump Bar -->
            <div class="guide-quick-jump" style="display: flex; gap: var(--space-2); justify-content: center; flex-wrap: wrap; margin-bottom: var(--space-6);">
              <a href="#guide-getting-started" class="guide-jump-chip">🚀 Getting Started</a>
              <a href="#guide-exam-catalog" class="guide-jump-chip">📚 Exam Catalog</a>
              <a href="#guide-simulation-mode" class="guide-jump-chip">⏱️ Timed Simulation</a>
              <a href="#guide-practice-mode" class="guide-jump-chip">⚡ Practice Drills</a>
              <a href="#guide-custom-builder" class="guide-jump-chip">✨ Custom Builder</a>
              <a href="#guide-rank-climb" class="guide-jump-chip">🏆 Rank Climb</a>
              <a href="#guide-dashboard-analytics" class="guide-jump-chip">📊 Analytics & Review</a>
              <a href="#guide-faq" class="guide-jump-chip">❓ FAQs</a>
            </div>

            <!-- Call to Actions -->
            <div style="display: flex; gap: var(--space-3); justify-content: center; flex-wrap: wrap;">
              <button class="btn btn-accent btn-md" onclick="Router.navigate('/')" style="font-weight: 700; box-shadow: 0 4px 14px rgba(234, 88, 12, 0.4);">
                🚀 Explore Exam Tracks
              </button>
              ${!Storage.isLoggedIn() ? `
                <button class="btn btn-secondary btn-md" onclick="Router.navigate('/register')" style="background: rgba(255,255,255,0.15); color: #ffffff; border: 1px solid rgba(255,255,255,0.3); font-weight: 600;">
                  🔑 Create Free Account
                </button>
              ` : `
                <button class="btn btn-secondary btn-md" onclick="Router.navigate('/dashboard')" style="background: rgba(255,255,255,0.15); color: #ffffff; border: 1px solid rgba(255,255,255,0.3); font-weight: 600;">
                  📊 Go to Dashboard
                </button>
              `}
            </div>
          </div>
        </section>

        <!-- ── SECTION 1: GETTING STARTED & ACCOUNT CREATION ── -->
        <section id="guide-getting-started" class="card guide-section-card" style="margin-bottom: var(--space-8); padding: var(--space-8); box-shadow: var(--shadow-md);">
          <div class="guide-section-header">
            <div class="guide-section-icon" style="background: rgba(30, 64, 175, 0.1); color: var(--color-primary);">1</div>
            <div>
              <h2 class="guide-section-title">Getting Started & Candidate Account</h2>
              <p class="text-secondary" style="font-size: var(--font-size-sm); margin: 0;">Step 1: Set up your profile to track scores, history, and AI mastery.</p>
            </div>
          </div>

          <div class="guide-stepper-grid" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: var(--space-4); margin: var(--space-6) 0;">
            
            <div class="guide-step-card">
              <div class="guide-step-badge">Step 1</div>
              <div class="guide-step-icon">🌐</div>
              <h4 class="guide-step-heading">Browse Freely</h4>
              <p class="guide-step-desc">
                Anyone can browse the home catalog, inspect official syllabi, subject weights, and exam rules without logging in.
              </p>
            </div>

            <div class="guide-step-card">
              <div class="guide-step-badge">Step 2</div>
              <div class="guide-step-icon">🔑</div>
              <h4 class="guide-step-heading">Sign Up or Google Sign-In</h4>
              <p class="guide-step-desc">
                Click <strong>Sign In</strong> in the header. Use standard email registration or instant <strong>1-Click Google Sign-In</strong>.
              </p>
            </div>

            <div class="guide-step-card">
              <div class="guide-step-badge">Step 3</div>
              <div class="guide-step-icon">🎯</div>
              <h4 class="guide-step-heading">Set Your Target Exam</h4>
              <p class="guide-step-desc">
                Visit <strong>Profile Settings</strong> (👤) and choose your target exam (e.g., GSSSB Staff Nurse, GPSC Class 1-2) to receive personalized AI recommendations.
              </p>
            </div>

            <div class="guide-step-card">
              <div class="guide-step-badge">Step 4</div>
              <div class="guide-step-icon">🔒</div>
              <h4 class="guide-step-heading">Safe OTP Password Reset</h4>
              <p class="guide-step-desc">
                Forgot password? Request a cryptographic 6-digit OTP sent directly to your registered email address for 15-minute quick recovery.
              </p>
            </div>

          </div>

          <div class="guide-callout guide-callout-info">
            <span class="guide-callout-icon">💡</span>
            <div>
              <strong>Why create an account?</strong>
              <p style="margin: 2px 0 0; font-size: var(--font-size-xs); color: var(--color-text-secondary);">
                While browsing syllabus is public, starting mock simulations, taking practice drills, earning Sarkari XP, and viewing past paper solutions require candidate authentication to securely store your data.
              </p>
            </div>
          </div>
        </section>

        <!-- ── SECTION 2: EXAM CATALOG & BLUEPRINT TAXONOMY ── -->
        <section id="guide-exam-catalog" class="card guide-section-card" style="margin-bottom: var(--space-8); padding: var(--space-8); box-shadow: var(--shadow-md);">
          <div class="guide-section-header">
            <div class="guide-section-icon" style="background: rgba(16, 185, 129, 0.1); color: var(--color-success);">2</div>
            <div>
              <h2 class="guide-section-title">Exam Catalog & Filter Tracks</h2>
              <p class="text-secondary" style="font-size: var(--font-size-sm); margin: 0;">18+ official state & central exam blueprints categorized for fast discovery.</p>
            </div>
          </div>

          <p style="font-size: var(--font-size-sm); line-height: 1.6; color: var(--color-text-secondary); margin-bottom: var(--space-5);">
            SarkariAI houses detailed syllabi and negative marking rules for 18+ competitive examinations across Gujarat State and Indian Central healthcare boards. Use the category tabs on the Home page to filter:
          </p>

          <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: var(--space-4); margin-bottom: var(--space-6);">
            
            <div style="padding: var(--space-4); border-radius: var(--radius-md); border-left: 4px solid #059669; background: var(--color-bg-alt);">
              <h4 style="margin: 0 0 var(--space-1); font-size: var(--font-size-sm); color: #059669; font-weight: 700;">🩺 Gujarat State Nursing</h4>
              <p style="font-size: var(--font-size-xs); color: var(--color-text-secondary); margin: 0;">
                GSSSB Staff Nurse Class-3, Arogya Sathi PHC Nurse, GMERS, Civil Hospital (COH), NUHM Urban Health, AMC/SMC, NHM CHO Gujarat, GPSSB FHW/ANM, GPSC Nursing Tutor.
              </p>
            </div>

            <div style="padding: var(--space-4); border-radius: var(--radius-md); border-left: 4px solid #2563eb; background: var(--color-bg-alt);">
              <h4 style="margin: 0 0 var(--space-1); font-size: var(--font-size-sm); color: #2563eb; font-weight: 700;">🏛️ Administrative & Police</h4>
              <p style="font-size: var(--font-size-xs); color: var(--color-text-secondary); margin: 0;">
                GPSC Class 1 & 2 Gujarat Administrative Service (GAS), GSSSB CCE Group A & B, GPSSB Talati cum Mantri / Jr Clerk, Gujarat Police Constable / Lokrakshak (LRD), TET/TAT.
              </p>
            </div>

            <div style="padding: var(--space-4); border-radius: var(--radius-md); border-left: 4px solid #7c3aed; background: var(--color-bg-alt);">
              <h4 style="margin: 0 0 var(--space-1); font-size: var(--font-size-sm); color: #7c3aed; font-weight: 700;">🎓 Higher Ed / PG Entrance</h4>
              <p style="font-size: var(--font-size-xs); color: var(--color-text-secondary); margin: 0;">
                Gujarat University Post-Basic B.Sc. & M.Sc. Nursing Entrance Examination.
              </p>
            </div>

            <div style="padding: var(--space-4); border-radius: var(--radius-md); border-left: 4px solid #db2777; background: var(--color-bg-alt);">
              <h4 style="margin: 0 0 var(--space-1); font-size: var(--font-size-sm); color: #db2777; font-weight: 700;">🏥 Central / All-India</h4>
              <p style="font-size: var(--font-size-xs); color: var(--color-text-secondary); margin: 0;">
                AIIMS NORCET Nursing Officer, ESIC Nursing Officer, Indian Railways RRB Staff Nurse.
              </p>
            </div>

          </div>

          <div class="guide-callout guide-callout-warning">
            <span class="guide-callout-icon">⚖️</span>
            <div>
              <strong>Official Negative Marking Rules strictly respected:</strong>
              <p style="margin: 2px 0 0; font-size: var(--font-size-xs); color: var(--color-text-secondary);">
                Every mock exam simulates the exact negative marking rule of that recruitment board — e.g. <code>-0.25</code> for GSSSB, <code>-0.33</code> for AIIMS NORCET & Talati, and <code>0.00</code> for PHC/TET exams.
              </p>
            </div>
          </div>
        </section>

        <!-- ── SECTION 3: TIMED EXAM SIMULATION MODE ── -->
        <section id="guide-simulation-mode" class="card guide-section-card" style="margin-bottom: var(--space-8); padding: var(--space-8); box-shadow: var(--shadow-md);">
          <div class="guide-section-header">
            <div class="guide-section-icon" style="background: rgba(234, 88, 12, 0.1); color: var(--color-accent);">3</div>
            <div>
              <h2 class="guide-section-title">Timed Exam Simulation Mode (Batch Test)</h2>
              <p class="text-secondary" style="font-size: var(--font-size-sm); margin: 0;">Replicate real exam hall conditions with timer, auto-saving, and question palette.</p>
            </div>
          </div>

          <div style="display: grid; grid-template-columns: 1fr 1fr; gap: var(--space-6); margin: var(--space-6) 0;">
            <div>
              <h4 style="font-size: var(--font-size-base); font-weight: 700; margin-bottom: var(--space-3); color: var(--color-text);">
                📋 How to Run a Simulation:
              </h4>
              <ol style="padding-left: 1.25rem; font-size: var(--font-size-sm); line-height: 1.8; color: var(--color-text-secondary); margin: 0;">
                <li>Choose any exam card from Home and click <strong>"⏱️ Start Timed Simulation"</strong>.</li>
                <li>Select your language preference (<strong>English</strong> or <strong>Gujarati</strong>) on the setup page.</li>
                <li>Click <strong>"Generate & Launch"</strong>. Our Map-Reduce LangGraph AI will craft psychometrically verified questions aligned with the official blueprint.</li>
                <li>Solve questions with the live countdown clock running at the top.</li>
                <li>Click <strong>Submit Exam</strong> when finished to generate your official diagnostic report card.</li>
              </ol>
            </div>

            <!-- Visual Feature Box -->
            <div style="background: var(--color-bg-alt); padding: var(--space-4); border-radius: var(--radius-md); border: 1px solid var(--color-border);">
              <h5 style="margin: 0 0 var(--space-2); font-size: var(--font-size-sm); font-weight: 700; color: var(--color-text);">
                🎮 Simulation Interface Controls:
              </h5>
              <div style="display: flex; flex-direction: column; gap: var(--space-2); font-size: var(--font-size-xs);">
                <div style="display: flex; align-items: center; gap: var(--space-2);">
                  <span style="display: inline-block; width: 14px; height: 14px; border-radius: 4px; background: #059669;"></span>
                  <span><strong>Answered (Green):</strong> Option chosen and auto-saved to backend.</span>
                </div>
                <div style="display: flex; align-items: center; gap: var(--space-2);">
                  <span style="display: inline-block; width: 14px; height: 14px; border-radius: 4px; background: #d97706;"></span>
                  <span><strong>Marked for Review (Orange):</strong> Flagged to revisit before final submit.</span>
                </div>
                <div style="display: flex; align-items: center; gap: var(--space-2);">
                  <span style="display: inline-block; width: 14px; height: 14px; border-radius: 4px; background: #94a3b8;"></span>
                  <span><strong>Unvisited (Grey):</strong> Not opened yet.</span>
                </div>
                <div style="display: flex; align-items: center; gap: var(--space-2);">
                  <span style="display: inline-block; width: 14px; height: 14px; border-radius: 4px; background: #1e40af;"></span>
                  <span><strong>Current (Blue border):</strong> Active question on screen.</span>
                </div>
              </div>

              <div style="margin-top: var(--space-3); padding-top: var(--space-3); border-top: 1px dashed var(--color-border); font-size: var(--font-size-xs); color: var(--color-text-secondary);">
                📱 <strong>Mobile friendly:</strong> Tap the <strong>"📑 Palette (X/Y)"</strong> bottom button to open the question drawer without cluttering the screen.
              </div>
            </div>
          </div>

          <div class="guide-callout guide-callout-success">
            <span class="guide-callout-icon">🛡️</span>
            <div>
              <strong>DevTools-Safe & Auto-Saved:</strong>
              <p style="margin: 2px 0 0; font-size: var(--font-size-xs); color: var(--color-text-secondary);">
                During simulation, answer keys and explanations are cryptographically withheld on the server until submission, preventing browser DevTools tampering. Every click is auto-saved in real time.
              </p>
            </div>
          </div>
        </section>

        <!-- ── SECTION 4: INSTANT PRACTICE DRILL MODE ── -->
        <section id="guide-practice-mode" class="card guide-section-card" style="margin-bottom: var(--space-8); padding: var(--space-8); box-shadow: var(--shadow-md);">
          <div class="guide-section-header">
            <div class="guide-section-icon" style="background: rgba(124, 58, 237, 0.1); color: #7c3aed;">4</div>
            <div>
              <h2 class="guide-section-title">Instant Practice Drill Mode (Immediate Feedback)</h2>
              <p class="text-secondary" style="font-size: var(--font-size-sm); margin: 0;">Rapid topic-by-topic drilling with sub-10ms evaluation, streaks, and deep explanations.</p>
            </div>
          </div>

          <p style="font-size: var(--font-size-sm); line-height: 1.6; color: var(--color-text-secondary); margin-bottom: var(--space-5);">
            Practice Drills are designed for learning and rapid concept retention. Unlike full timed simulations, you receive immediate feedback after answering each question, along with full clinical/conceptual rationales and streak multiplier tracking.
          </p>

          <!-- Comparison Table: Simulation vs Practice -->
          <div style="overflow-x: auto; margin-bottom: var(--space-6);">
            <table class="guide-table" style="width: 100%; border-collapse: collapse; font-size: var(--font-size-sm);">
              <thead>
                <tr style="background: var(--color-bg-alt); text-align: left; border-bottom: 2px solid var(--color-border);">
                  <th style="padding: var(--space-3) var(--space-4);">Capability</th>
                  <th style="padding: var(--space-3) var(--space-4); color: var(--color-accent);">⏱️ Timed Simulation</th>
                  <th style="padding: var(--space-3) var(--space-4); color: #7c3aed;">⚡ Instant Practice Drill</th>
                </tr>
              </thead>
              <tbody>
                <tr style="border-bottom: 1px solid var(--color-border);">
                  <td style="padding: var(--space-3) var(--space-4); font-weight: 600;">Feedback Timing</td>
                  <td style="padding: var(--space-3) var(--space-4); color: var(--color-text-secondary);">After full test submission</td>
                  <td style="padding: var(--space-3) var(--space-4); color: var(--color-success); font-weight: 600;">Instant (Sub-10ms) per question</td>
                </tr>
                <tr style="border-bottom: 1px solid var(--color-border);">
                  <td style="padding: var(--space-3) var(--space-4); font-weight: 600;">Countdown Clock</td>
                  <td style="padding: var(--space-3) var(--space-4); color: var(--color-text-secondary);">Strict full-paper exam timer</td>
                  <td style="padding: var(--space-3) var(--space-4); color: var(--color-text-secondary);">No timer pressure</td>
                </tr>
                <tr style="border-bottom: 1px solid var(--color-border);">
                  <td style="padding: var(--space-3) var(--space-4); font-weight: 600;">Explanation Format</td>
                  <td style="padding: var(--space-3) var(--space-4); color: var(--color-text-secondary);">Available in Session Review</td>
                  <td style="padding: var(--space-3) var(--space-4); color: var(--color-text-secondary);">Displayed right below option choices</td>
                </tr>
                <tr style="border-bottom: 1px solid var(--color-border);">
                  <td style="padding: var(--space-3) var(--space-4); font-weight: 600;">Streak Tracking</td>
                  <td style="padding: var(--space-3) var(--space-4); color: var(--color-text-secondary);">-</td>
                  <td style="padding: var(--space-3) var(--space-4); color: #ea580c; font-weight: 700;">🔥 Live streak bonus counter</td>
                </tr>
                <tr>
                  <td style="padding: var(--space-3) var(--space-4); font-weight: 600;">Best Used For</td>
                  <td style="padding: var(--space-3) var(--space-4); color: var(--color-text-secondary);">Weekly mock exam hall rehearsal</td>
                  <td style="padding: var(--space-3) var(--space-4); color: var(--color-text-secondary);">Daily subject revisions & tricky topics</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <!-- ── SECTION 5: CUSTOM EXAM BUILDER ── -->
        <section id="guide-custom-builder" class="card guide-section-card" style="margin-bottom: var(--space-8); padding: var(--space-8); box-shadow: var(--shadow-md);">
          <div class="guide-section-header">
            <div class="guide-section-icon" style="background: rgba(245, 158, 11, 0.1); color: #d97706;">5</div>
            <div>
              <h2 class="guide-section-title">100% Dynamic Custom Exam Builder</h2>
              <p class="text-secondary" style="font-size: var(--font-size-sm); margin: 0;">Build your own test papers on any custom topic or notes with custom rules.</p>
            </div>
          </div>

          <p style="font-size: var(--font-size-sm); line-height: 1.6; color: var(--color-text-secondary); margin-bottom: var(--space-4);">
            Have a specific textbook chapter, clinical guideline, or custom topic list you want to practice? Click <strong>"✨ Create Custom Exam"</strong> in the top navbar or Home hero to create a personalized test paper on-the-fly.
          </p>

          <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: var(--space-4); margin-bottom: var(--space-6);">
            
            <div style="background: var(--color-bg-alt); padding: var(--space-4); border-radius: var(--radius-md);">
              <div style="font-weight: 700; font-size: var(--font-size-sm); color: var(--color-primary); margin-bottom: var(--space-2);">
                ⚙️ Configurable Parameters:
              </div>
              <ul style="padding-left: 1.25rem; font-size: var(--font-size-xs); line-height: 1.7; color: var(--color-text-secondary); margin: 0;">
                <li><strong>Custom Exam Title:</strong> e.g., <em>"AIIMS NORCET Emergency Nursing Drill"</em></li>
                <li><strong>Delivery Mode:</strong> Instant Practice Drill or Timed Simulation.</li>
                <li><strong>Subject & Specific Topics:</strong> Comma-separated focus topics.</li>
                <li><strong>Question Count:</strong> Anywhere from 5 to 100 questions.</li>
                <li><strong>Scoring & Negative Penalty:</strong> Set your own marks and negative deduction.</li>
                <li><strong>Source Notes (Grounding):</strong> Paste your own textbook excerpts or notes to generate questions strictly grounded in your text!</li>
              </ul>
            </div>

            <div style="background: var(--color-bg-alt); padding: var(--space-4); border-radius: var(--radius-md);">
              <div style="font-weight: 700; font-size: var(--font-size-sm); color: var(--color-accent); margin-bottom: var(--space-2);">
                ⚡ 1-Click Builder Presets:
              </div>
              <div style="display: flex; flex-direction: column; gap: var(--space-2); font-size: var(--font-size-xs);">
                <div style="padding: var(--space-2); background: var(--color-surface); border-radius: var(--radius-sm); border: 1px solid var(--color-border);">
                  <strong>⚡ Quick 10 Qs Drill:</strong> 10 questions for rapid 5-minute revision.
                </div>
                <div style="padding: var(--space-2); background: var(--color-surface); border-radius: var(--radius-sm); border: 1px solid var(--color-border);">
                  <strong>🎯 25 Qs Clinical Drill:</strong> In-depth practice for clinical case scenarios.
                </div>
                <div style="padding: var(--space-2); background: var(--color-surface); border-radius: var(--radius-sm); border: 1px solid var(--color-border);">
                  <strong>⏱️ 50 Qs Timed Paper:</strong> 60-minute standard mini mock test.
                </div>
              </div>
            </div>

          </div>

          <div style="text-align: center;">
            <button class="btn btn-accent btn-md" onclick="Router.navigate('/custom-builder')" style="font-weight: 700;">
              ✨ Try Custom Exam Builder Now
            </button>
          </div>
        </section>

        <!-- ── SECTION 6: SARKARI SAFAR RANK CLIMB ── -->
        <section id="guide-rank-climb" class="card guide-section-card" style="margin-bottom: var(--space-8); padding: var(--space-8); box-shadow: var(--shadow-md);">
          <div class="guide-section-header">
            <div class="guide-section-icon" style="background: rgba(231, 166, 60, 0.15); color: #d97706;">6</div>
            <div>
              <h2 class="guide-section-title">Sarkari Safar: Rank Climb (Gamified Cadre Progression)</h2>
              <p class="text-secondary" style="font-size: var(--font-size-sm); margin: 0;">Climb the Gujarat administrative hierarchy from Talati to District Collector.</p>
            </div>
          </div>

          <p style="font-size: var(--font-size-sm); line-height: 1.6; color: var(--color-text-secondary); margin-bottom: var(--space-5);">
            <strong>Sarkari Safar</strong> turns daily revision into an engaging gamified challenge! Play rapid 10-question speed rounds (15 seconds per question). Fast correct answers earn bonus XP and streak multipliers, while wrong answers cost XP.
          </p>

          <!-- 8 Sarkari Cadre Ranks Ladder -->
          <div style="background: var(--color-bg-alt); padding: var(--space-5); border-radius: var(--radius-lg); margin-bottom: var(--space-6);">
            <h4 style="margin: 0 0 var(--space-3); font-size: var(--font-size-sm); font-weight: 700; color: var(--color-text); text-align: center;">
              🏛️ Gujarat Sarkari Cadre Hierarchy (8 Rank Tiers)
            </h4>

            <div class="guide-rank-grid" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: var(--space-3);">
              
              <div class="guide-rank-tier" style="border-left: 3px solid #10b981;">
                <div style="display: flex; align-items: center; justify-content: space-between;">
                  <span style="font-size: 20px;">🌱</span>
                  <span class="badge" style="font-size: 10px;">0 XP</span>
                </div>
                <div style="font-weight: 700; font-size: var(--font-size-xs); color: var(--color-text); margin-top: 4px;">Talati-cum-Mantri</div>
                <div style="font-size: 11px; color: var(--color-text-secondary);">તલાટી-કમ-મંત્રી (Entry Rank)</div>
              </div>

              <div class="guide-rank-tier" style="border-left: 3px solid #059669;">
                <div style="display: flex; align-items: center; justify-content: space-between;">
                  <span style="font-size: 20px;">📜</span>
                  <span class="badge" style="font-size: 10px;">150 XP</span>
                </div>
                <div style="font-weight: 700; font-size: var(--font-size-xs); color: var(--color-text); margin-top: 4px;">Junior Clerk</div>
                <div style="font-size: 11px; color: var(--color-text-secondary);">જુનિયર ક્લાર્ક</div>
              </div>

              <div class="guide-rank-tier" style="border-left: 3px solid #0284c7;">
                <div style="display: flex; align-items: center; justify-content: space-between;">
                  <span style="font-size: 20px;">📁</span>
                  <span class="badge" style="font-size: 10px;">350 XP</span>
                </div>
                <div style="font-weight: 700; font-size: var(--font-size-xs); color: var(--color-text); margin-top: 4px;">Senior Clerk</div>
                <div style="font-size: 11px; color: var(--color-text-secondary);">સિનીયર ક્લાર્ક</div>
              </div>

              <div class="guide-rank-tier" style="border-left: 3px solid #2563eb;">
                <div style="display: flex; align-items: center; justify-content: space-between;">
                  <span style="font-size: 20px;">⚖️</span>
                  <span class="badge" style="font-size: 10px;">600 XP</span>
                </div>
                <div style="font-weight: 700; font-size: var(--font-size-xs); color: var(--color-text); margin-top: 4px;">Nayab Mamlatdar</div>
                <div style="font-size: 11px; color: var(--color-text-secondary);">નાયબ મામલતદાર</div>
              </div>

              <div class="guide-rank-tier" style="border-left: 3px solid #4f46e5;">
                <div style="display: flex; align-items: center; justify-content: space-between;">
                  <span style="font-size: 20px;">🏛️</span>
                  <span class="badge" style="font-size: 10px;">900 XP</span>
                </div>
                <div style="font-weight: 700; font-size: var(--font-size-xs); color: var(--color-text); margin-top: 4px;">Mamlatdar</div>
                <div style="font-size: 11px; color: var(--color-text-secondary);">મામલતદાર (Class-2)</div>
              </div>

              <div class="guide-rank-tier" style="border-left: 3px solid #7c3aed;">
                <div style="display: flex; align-items: center; justify-content: space-between;">
                  <span style="font-size: 20px;">🏢</span>
                  <span class="badge" style="font-size: 10px;">1,300 XP</span>
                </div>
                <div style="font-weight: 700; font-size: var(--font-size-xs); color: var(--color-text); margin-top: 4px;">Section Officer</div>
                <div style="font-size: 11px; color: var(--color-text-secondary);">સેક્શન ઓફિસર (Secretariat)</div>
              </div>

              <div class="guide-rank-tier" style="border-left: 3px solid #ea580c;">
                <div style="display: flex; align-items: center; justify-content: space-between;">
                  <span style="font-size: 20px;">⭐</span>
                  <span class="badge" style="font-size: 10px;">1,800 XP</span>
                </div>
                <div style="font-weight: 700; font-size: var(--font-size-xs); color: var(--color-text); margin-top: 4px;">Deputy Collector</div>
                <div style="font-size: 11px; color: var(--color-text-secondary);">નાયબ કલેક્ટર (GAS Class-1)</div>
              </div>

              <div class="guide-rank-tier" style="border-left: 3px solid #d97706; background: rgba(231, 166, 60, 0.1);">
                <div style="display: flex; align-items: center; justify-content: space-between;">
                  <span style="font-size: 20px;">👑</span>
                  <span class="badge badge-accent" style="font-size: 10px;">2,500 XP</span>
                </div>
                <div style="font-weight: 800; font-size: var(--font-size-xs); color: #d97706; margin-top: 4px;">District Collector</div>
                <div style="font-size: 11px; color: var(--color-text-secondary);">જિલ્લા કલેક્ટર (Apex IAS Cadre)</div>
              </div>

            </div>
          </div>

          <div style="text-align: center;">
            <button class="btn btn-sm" onclick="Router.navigate('/rank-climb')" style="background: linear-gradient(135deg, #e7a63c, #d97706); border-color: #e7a63c; color: #172341; font-weight: 800;">
              🏆 Play Sarkari Safar Speed Round
            </button>
          </div>
        </section>

        <!-- ── SECTION 7: CANDIDATE DASHBOARD, HISTORY & REVIEW ── -->
        <section id="guide-dashboard-analytics" class="card guide-section-card" style="margin-bottom: var(--space-8); padding: var(--space-8); box-shadow: var(--shadow-md);">
          <div class="guide-section-header">
            <div class="guide-section-icon" style="background: rgba(37, 99, 235, 0.1); color: #2563eb;">7</div>
            <div>
              <h2 class="guide-section-title">Candidate Analytics, Test Archive & Paper Review</h2>
              <p class="text-secondary" style="font-size: var(--font-size-sm); margin: 0;">Monitor your mastery growth, inspect historical tests, and study solutions.</p>
            </div>
          </div>

          <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: var(--space-4); margin: var(--space-6) 0;">
            
            <div style="border: 1px solid var(--color-border); border-radius: var(--radius-md); padding: var(--space-4); background: var(--color-surface);">
              <div style="display: flex; align-items: center; gap: var(--space-2); margin-bottom: var(--space-2);">
                <span style="font-size: 22px;">📊</span>
                <h4 style="margin: 0; font-size: var(--font-size-sm); font-weight: 700; color: var(--color-text);">
                  Candidate Dashboard (<code>#/dashboard</code>)
                </h4>
              </div>
              <ul style="padding-left: 1.25rem; font-size: var(--font-size-xs); line-height: 1.7; color: var(--color-text-secondary); margin: 0;">
                <li><strong>4 Core KPIs:</strong> Tests taken, questions answered, overall accuracy %, and current streak.</li>
                <li><strong>Subject Mastery Bars:</strong> Real-time accuracy breakdown per subject (e.g. Pharmacology, Medical-Surgical).</li>
                <li><strong>AI Study Recommendations:</strong> Dynamically highlights subjects needing urgent focus.</li>
              </ul>
            </div>

            <div style="border: 1px solid var(--color-border); border-radius: var(--radius-md); padding: var(--space-4); background: var(--color-surface);">
              <div style="display: flex; align-items: center; gap: var(--space-2); margin-bottom: var(--space-2);">
                <span style="font-size: 22px;">📋</span>
                <h4 style="margin: 0; font-size: var(--font-size-sm); font-weight: 700; color: var(--color-text);">
                  Test History Archive (<code>#/history</code>)
                </h4>
              </div>
              <ul style="padding-left: 1.25rem; font-size: var(--font-size-xs); line-height: 1.7; color: var(--color-text-secondary); margin: 0;">
                <li><strong>Complete History:</strong> Chronological record of all past simulation and practice tests.</li>
                <li><strong>Filter by Mode:</strong> View simulations, practice drills, or all sessions.</li>
                <li><strong>1-Click Review:</strong> Open any past test to study answers and solutions.</li>
              </ul>
            </div>

            <div style="border: 1px solid var(--color-border); border-radius: var(--radius-md); padding: var(--space-4); background: var(--color-surface);">
              <div style="display: flex; align-items: center; gap: var(--space-2); margin-bottom: var(--space-2);">
                <span style="font-size: 22px;">📖</span>
                <h4 style="margin: 0; font-size: var(--font-size-sm); font-weight: 700; color: var(--color-text);">
                  Session Review (<code>#/review/:id</code>)
                </h4>
              </div>
              <ul style="padding-left: 1.25rem; font-size: var(--font-size-xs); line-height: 1.7; color: var(--color-text-secondary); margin: 0;">
                <li><strong>Color-Coded Feedback:</strong> Green for correct, Red for wrong, Grey for unattempted.</li>
                <li><strong>Side-by-Side Comparison:</strong> Your selected option vs the official correct answer.</li>
                <li><strong>Deep AI Rationale:</strong> Detailed reasoning explaining why the option is right.</li>
              </ul>
            </div>

          </div>
        </section>

        <!-- ── SECTION 8: FREQUENTLY ASKED QUESTIONS (FAQ ACCORDION) ── -->
        <section id="guide-faq" class="card guide-section-card" style="margin-bottom: var(--space-8); padding: var(--space-8); box-shadow: var(--shadow-md);">
          <div class="guide-section-header">
            <div class="guide-section-icon" style="background: rgba(234, 88, 12, 0.1); color: var(--color-accent);">8</div>
            <div>
              <h2 class="guide-section-title">Frequently Asked Questions (FAQ)</h2>
              <p class="text-secondary" style="font-size: var(--font-size-sm); margin: 0;">Answers to common candidate questions about SarkariAI.</p>
            </div>
          </div>

          <div class="guide-faq-accordion" style="margin-top: var(--space-6); display: flex; flex-direction: column; gap: var(--space-3);">
            
            <div class="guide-faq-item">
              <button class="guide-faq-question" type="button">
                <span>Is SarkariAI completely free to use?</span>
                <span class="guide-faq-arrow">▼</span>
              </button>
              <div class="guide-faq-answer">
                <p>
                  Yes! All 18+ exam blueprints, custom exam builder, timed simulations, instant practice drills, and the Sarkari Safar Rank Climb gamification engine are 100% free for all candidates.
                </p>
              </div>
            </div>

            <div class="guide-faq-item">
              <button class="guide-faq-question" type="button">
                <span>How long does it take for AI to generate a question paper?</span>
                <span class="guide-faq-arrow">▼</span>
              </button>
              <div class="guide-faq-answer">
                <p>
                  Thanks to our parallel Map-Reduce LangGraph architecture, AI generates 20 to 200 high-quality, verified questions in just 15 to 45 seconds. You will see an animated loading status while the topic workers build your paper.
                </p>
              </div>
            </div>

            <div class="guide-faq-item">
              <button class="guide-faq-question" type="button">
                <span>Can I switch between Gujarati and English?</span>
                <span class="guide-faq-arrow">▼</span>
              </button>
              <div class="guide-faq-answer">
                <p>
                  Yes. When starting any test setup (or in the Custom Builder), you can choose your preferred language: Gujarati (ગુજરાતી), English, or Bilingual (for exams that support both).
                </p>
              </div>
            </div>

            <div class="guide-faq-item">
              <button class="guide-faq-question" type="button">
                <span>What happens if my internet disconnects or browser closes during an exam?</span>
                <span class="guide-faq-arrow">▼</span>
              </button>
              <div class="guide-faq-answer">
                <p>
                  Your answers are automatically saved to our server every time you select an option. If your tab closes or internet drops, simply re-open SarkariAI, navigate to your test, and your answers will be restored.
                </p>
              </div>
            </div>

            <div class="guide-faq-item">
              <button class="guide-faq-question" type="button">
                <span>How does negative marking work in final score calculation?</span>
                <span class="guide-faq-arrow">▼</span>
              </button>
              <div class="guide-faq-answer">
                <p>
                  We apply the exact official formula: <code>Net Score = (Correct × Marks) - (Wrong × Negative Rate)</code>. Unattempted questions do not incur any deduction.
                </p>
              </div>
            </div>

            <div class="guide-faq-item">
              <button class="guide-faq-question" type="button">
                <span>What is the difference between "Mark for Review" and answering?</span>
                <span class="guide-faq-arrow">▼</span>
              </button>
              <div class="guide-faq-answer">
                <p>
                  "Mark for Review" flags a question in orange on your question palette so you remember to double-check it before final submission. If you choose an option and also mark it for review, it will still count as an answered question upon submission.
                </p>
              </div>
            </div>

            <div class="guide-faq-item">
              <button class="guide-faq-question" type="button">
                <span>How do I change my target examination?</span>
                <span class="guide-faq-arrow">▼</span>
              </button>
              <div class="guide-faq-answer">
                <p>
                  Go to <strong>Profile</strong> (👤 icon in header) → select your new target exam under "Target Examination" → click "Update Target Exam". Your Dashboard will immediately update with analytics specific to your new goal.
                </p>
              </div>
            </div>

            <div class="guide-faq-item">
              <button class="guide-faq-question" type="button">
                <span>How are questions verified for accuracy?</span>
                <span class="guide-faq-arrow">▼</span>
              </button>
              <div class="guide-faq-answer">
                <p>
                  Every generated question passes through a dedicated AI <strong>Quality Verifier node</strong> that checks clinical validity, Bloom's Taxonomy cognitive alignment, option exclusivity, and formatting standards before reaching your screen.
                </p>
              </div>
            </div>

          </div>
        </section>

        <!-- ── FOOTER CALLOUT / READY TO START ── -->
        <section class="card" style="text-align: center; padding: var(--space-8); background: linear-gradient(135deg, var(--color-surface) 0%, var(--color-bg-alt) 100%); border: 1px solid var(--color-border); border-radius: var(--radius-lg); margin-bottom: var(--space-8);">
          <div style="font-size: 36px; margin-bottom: var(--space-2);">🎯</div>
          <h2 style="font-size: var(--font-size-xl); font-weight: 800; color: var(--color-text); margin-bottom: var(--space-2);">
            Ready to Begin Your Sarkari Journey?
          </h2>
          <p class="text-secondary" style="font-size: var(--font-size-sm); max-width: 540px; margin: 0 auto var(--space-6);">
            Choose your target exam, practice topic drills, take timed mock tests, and master the syllabus with AI assistance.
          </p>
          <div style="display: flex; gap: var(--space-3); justify-content: center; flex-wrap: wrap;">
            <button class="btn btn-primary btn-lg" onclick="Router.navigate('/')" style="font-weight: 700;">
              🚀 Browse All Exams
            </button>
            <button class="btn btn-accent btn-lg" onclick="Router.navigate('/rank-climb')" style="font-weight: 700;">
              🏆 Play Rank Climb
            </button>
          </div>
        </section>

      </div>
    `;

    // Bind Accordion Interactivity
    outlet.querySelectorAll('.guide-faq-question').forEach(btn => {
      btn.addEventListener('click', () => {
        const item = btn.closest('.guide-faq-item');
        const isActive = item.classList.contains('active');
        
        // Close other items
        outlet.querySelectorAll('.guide-faq-item').forEach(el => el.classList.remove('active'));
        
        if (!isActive) {
          item.classList.add('active');
        }
      });
    });

    // Smooth Scroll for Quick Jump Chips
    outlet.querySelectorAll('.guide-jump-chip').forEach(chip => {
      chip.addEventListener('click', (e) => {
        e.preventDefault();
        const targetId = chip.getAttribute('href').replace('#', '');
        const targetEl = document.getElementById(targetId);
        if (targetEl) {
          targetEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      });
    });
  },
};
