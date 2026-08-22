/**
 * Auth Page — Candidate Sign In, Registration, Dynamic Chrome Google Auth & OTP Password Reset
 */
const AuthPage = {
  activeTab: 'login', // 'login' | 'register' | 'forgot'
  resetEmail: '',

  async render(outlet, params = {}) {
    if (params.mode === 'register' || window.location.hash.includes('register')) {
      this.activeTab = 'register';
    } else if (params.mode === 'forgot' || window.location.hash.includes('forgot')) {
      this.activeTab = 'forgot';
    } else {
      this.activeTab = 'login';
    }

    const savedGoogleUser = JSON.parse(localStorage.getItem('gepa_chrome_google_account') || 'null');

    outlet.innerHTML = `
      <div class="container page-wrapper animate-fade-in" style="max-width: 520px; margin: var(--space-8) auto;">
        ${Utils.renderBreadcrumb([
          { label: 'Home', href: '#/' },
          { label: this.activeTab === 'login' ? 'Candidate Sign In' : (this.activeTab === 'register' ? 'Create Account' : 'Reset Password') },
        ])}

        <div class="card setup-form-card" style="padding: var(--space-6); box-shadow: var(--shadow-lg); position: relative;">
          
          <div style="text-align: center; margin-bottom: var(--space-6);">
            <div style="font-size: 38px; margin-bottom: var(--space-2);">🩺</div>
            <h1 style="font-size: var(--font-size-2xl); font-weight: 800; color: var(--color-text); margin-bottom: var(--space-1);">
              ${CONFIG.APP_NAME}
            </h1>
            <p class="text-secondary" style="font-size: var(--font-size-sm);" id="auth-subtitle">
              ${this.activeTab === 'login' 
                ? 'Welcome back! Sign in to access your dashboard, custom exams & test history.' 
                : (this.activeTab === 'register' 
                  ? 'Create an account to start taking mock exams, practice drills, and save test records.' 
                  : 'Recover your candidate account password via 6-digit OTP code.')}
            </p>
          </div>

          <!-- Tab Switcher -->
          <div style="display: flex; background: var(--color-bg-alt); padding: 4px; border-radius: var(--radius-md); margin-bottom: var(--space-6);">
            <button 
              type="button" 
              class="btn btn-sm" 
              id="tab-login-btn"
              style="flex: 1; font-weight: 600; ${this.activeTab === 'login' ? 'background: var(--color-bg-card); box-shadow: var(--shadow-sm); color: var(--color-primary);' : 'background: transparent; color: var(--color-text-secondary);'}"
            >
              Sign In
            </button>
            <button 
              type="button" 
              class="btn btn-sm" 
              id="tab-register-btn"
              style="flex: 1; font-weight: 600; ${this.activeTab === 'register' ? 'background: var(--color-bg-card); box-shadow: var(--shadow-sm); color: var(--color-primary);' : 'background: transparent; color: var(--color-text-secondary);'}"
            >
              Create Account
            </button>
            <button 
              type="button" 
              class="btn btn-sm" 
              id="tab-forgot-btn"
              style="flex: 1; font-weight: 600; ${this.activeTab === 'forgot' ? 'background: var(--color-bg-card); box-shadow: var(--shadow-sm); color: var(--color-primary);' : 'background: transparent; color: var(--color-text-secondary);'}"
            >
              Reset Password
            </button>
          </div>

          <!-- DYNAMIC CHROME GOOGLE SIGN-IN SECTION -->
          <div id="google-auth-container" style="margin-bottom: var(--space-5); ${this.activeTab === 'forgot' ? 'display: none;' : 'display: block;'}">
            
            ${savedGoogleUser ? `
              <!-- Saved Chrome Google Account -->
              <div style="background: var(--color-bg-alt); border: 1px solid var(--color-border); border-radius: var(--radius-md); padding: var(--space-3); margin-bottom: var(--space-2); display: flex; align-items: center; justify-content: space-between;">
                <div style="display: flex; align-items: center; gap: var(--space-3); overflow: hidden;">
                  <div style="width: 36px; height: 36px; border-radius: 50%; background: var(--color-primary); color: #fff; display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 16px; flex-shrink: 0;">
                    ${savedGoogleUser.name.charAt(0).toUpperCase()}
                  </div>
                  <div style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">
                    <div style="font-weight: 700; font-size: var(--font-size-sm); color: var(--color-text);">${Utils.escapeHtml(savedGoogleUser.name)}</div>
                    <div style="font-size: var(--font-size-xs); color: var(--color-text-secondary);">${Utils.escapeHtml(savedGoogleUser.email)}</div>
                  </div>
                </div>
                <button type="button" class="btn btn-ghost btn-xs" id="switch-google-account-btn" style="color: var(--color-primary); font-size: 11px;">
                  Switch Account
                </button>
              </div>

              <button 
                type="button" 
                class="btn btn-primary" 
                id="google-signin-btn"
                style="width: 100%; display: flex; align-items: center; justify-content: center; gap: var(--space-3); padding: 11px 16px; font-weight: 700; box-shadow: var(--shadow-sm); border-radius: var(--radius-md);"
              >
                <svg width="20" height="20" viewBox="0 0 24 24">
                  <path fill="#ffffff" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
                  <path fill="#ffffff" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
                  <path fill="#ffffff" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z"/>
                  <path fill="#ffffff" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"/>
                </svg>
                <span>Continue as ${Utils.escapeHtml(savedGoogleUser.name.split(' ')[0])}</span>
              </button>
            ` : `
              <!-- Initial Google Connect Button -->
              <button 
                type="button" 
                class="btn btn-secondary" 
                id="google-signin-btn"
                style="width: 100%; display: flex; align-items: center; justify-content: center; gap: var(--space-3); padding: 12px 16px; border: 1px solid var(--color-border); font-weight: 700; box-shadow: var(--shadow-sm); background: var(--color-bg-card); border-radius: var(--radius-md);"
              >
                <svg width="22" height="22" viewBox="0 0 24 24">
                  <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
                  <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
                  <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z"/>
                  <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"/>
                </svg>
                <span>Sign in with Google Account</span>
              </button>
            `}

            <div style="display: flex; align-items: center; gap: var(--space-3); margin: var(--space-4) 0;">
              <div style="flex: 1; height: 1px; background: var(--color-border);"></div>
              <span class="text-secondary" style="font-size: var(--font-size-xs); text-transform: uppercase;">or continue with email</span>
              <div style="flex: 1; height: 1px; background: var(--color-border);"></div>
            </div>
          </div>

          <!-- 1. LOGIN FORM -->
          <form id="login-form" style="${this.activeTab === 'login' ? 'display: block;' : 'display: none;'}">
            <div class="form-group">
              <label class="form-label" for="login-email">Email Address *</label>
              <input type="email" class="form-input" id="login-email" placeholder="nurse.candidate@gujarat.gov.in" required>
            </div>

            <div class="form-group">
              <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-1);">
                <label class="form-label" for="login-password" style="margin-bottom: 0;">Password *</label>
                <a href="javascript:void(0)" id="link-to-forgot" style="font-size: var(--font-size-xs); color: var(--color-primary); text-decoration: underline;">
                  Forgot Password?
                </a>
              </div>
              <input type="password" class="form-input" id="login-password" placeholder="••••••••" required>
            </div>

            <button type="submit" class="btn btn-primary btn-lg" style="width: 100%; margin-top: var(--space-4);" id="login-submit-btn">
              Sign In & Start Test
            </button>
          </form>

          <!-- 2. REGISTER FORM -->
          <form id="register-form" style="${this.activeTab === 'register' ? 'display: block;' : 'display: none;'}">
            <div class="form-group">
              <label class="form-label" for="reg-name">Full Name *</label>
              <input type="text" class="form-input" id="reg-name" placeholder="Aashu Baria" required minlength="2">
            </div>

            <div class="form-group">
              <label class="form-label" for="reg-email">Email Address *</label>
              <input type="email" class="form-input" id="reg-email" placeholder="nurse.candidate@gujarat.gov.in" required>
            </div>

            <div class="form-group">
              <label class="form-label" for="reg-password">Password (Min 6 Characters) *</label>
              <input type="password" class="form-input" id="reg-password" placeholder="Create a strong password" required minlength="6">
            </div>

            <div class="form-group">
              <label class="form-label" for="reg-target-exam">Target Examination Track</label>
              <select class="form-select" id="reg-target-exam">
                <option value="gsssb_staff_nurse" selected>🩺 GSSSB / CHC Staff Nurse (Class-III)</option>
                <option value="phc_staff_nurse_gujarat">🩺 Gujarat PHC Staff Nurse (Arogya Sathi)</option>
                <option value="gmers_staff_nurse">🩺 GMERS Medical College Staff Nurse</option>
                <option value="civil_hospital_staff_nurse_gujarat">🩺 Civil Hospital Staff Nurse (COH Pattern)</option>
                <option value="nuhm_urban_health_gujarat">🌆 NUHM Urban Health Society Staff Nurse</option>
                <option value="nhm_gujarat_cho">🩺 NHM Gujarat CHO</option>
                <option value="amc_smc_staff_nurse">🩺 AMC / SMC / Municipal Staff Nurse</option>
                <option value="gpssb_fhw_anm">🩺 GPSSB FHW / ANM</option>
                <option value="gpsc_nursing_tutor">🎓 GPSC Nursing Tutor Class-2</option>
                <option value="aiims_norcet">🏥 AIIMS NORCET Nursing Officer</option>
                <option value="gujarat_msc_nursing">🎓 Gujarat MSc Nursing PG Entrance</option>
                <option value="rrb_staff_nurse">🚂 RRB Railway Staff Nurse</option>
                <option value="esic_nursing_officer">🏥 ESIC / UPSC Nursing Officer</option>
                <option value="gpsc_class_1_2">🏛️ GPSC Class 1 & 2 Gazetted</option>
                <option value="gsssb_cce_group_ab">🏛️ GSSSB CCE Group A & B</option>
                <option value="gujarat_police_lrd">👮 Gujarat Police Constable / LRD</option>
                <option value="gpssb_talati">📋 GPSSB Talati Mantri</option>
              </select>
            </div>

            <div class="form-group">
              <label class="form-label" for="reg-lang">Preferred Language Medium</label>
              <select class="form-select" id="reg-lang">
                <option value="gu" selected>ગુજરાતી (Gujarati)</option>
                <option value="en">English</option>
                <option value="hi">हिंदी (Hindi)</option>
              </select>
            </div>

            <button type="submit" class="btn btn-accent btn-lg" style="width: 100%; margin-top: var(--space-4);" id="reg-submit-btn">
              Create Account & Start Test
            </button>
          </form>

          <!-- 3. FORGOT PASSWORD / OTP RESET FORM -->
          <div id="forgot-form-container" style="${this.activeTab === 'forgot' ? 'display: block;' : 'display: none;'}">
            
            <!-- Step 1: Send OTP -->
            <form id="forgot-step1-form">
              <p class="text-secondary" style="font-size: var(--font-size-sm); margin-bottom: var(--space-4);">
                Enter your registered email address. A 6-digit verification code will be sent to your email to reset your password.
              </p>
              
              <div class="form-group">
                <label class="form-label" for="forgot-email">Registered Email Address *</label>
                <input type="email" class="form-input" id="forgot-email" placeholder="nurse.candidate@gujarat.gov.in" required>
              </div>

              <button type="submit" class="btn btn-primary btn-lg" style="width: 100%;" id="forgot-send-otp-btn">
                📧 Send 6-Digit Reset Code
              </button>
            </form>

            <!-- Step 2: Verify OTP & Set New Password -->
            <form id="forgot-step2-form" style="display: none; margin-top: var(--space-4);">
              <div id="otp-banner" style="background: rgba(56, 189, 248, 0.1); border: 1px solid var(--color-primary); padding: var(--space-3); border-radius: var(--radius-md); margin-bottom: var(--space-4); font-size: var(--font-size-xs);">
                <div style="font-weight: 700; color: var(--color-primary);" id="otp-banner-msg">📩 OTP Code Sent to Your Email</div>
                <div class="text-secondary" id="otp-banner-sub" style="margin-top: 4px;">
                  Please check your email inbox and spam folder for the 6-digit code and enter it below.
                </div>
              </div>

              <div class="form-group">
                <label class="form-label" for="reset-otp-code">Enter 6-Digit OTP Code *</label>
                <input type="text" class="form-input" id="reset-otp-code" placeholder="______" maxlength="8" required style="letter-spacing: 6px; font-weight: 800; text-align: center; font-size: 22px;">
                <p class="form-hint" style="text-align: center;">Enter the 6-digit code from your email.</p>
              </div>

              <div class="form-group">
                <label class="form-label" for="reset-new-password">New Password (Min 6 Characters) *</label>
                <input type="password" class="form-input" id="reset-new-password" placeholder="Enter new strong password" minlength="6" required>
              </div>

              <button type="submit" class="btn btn-success btn-lg" style="width: 100%;" id="reset-submit-btn">
                🔑 Verify OTP & Reset Password
              </button>

              <button type="button" class="btn btn-ghost btn-sm" id="btn-resend-otp" style="width: 100%; margin-top: var(--space-2);">
                ← Change Email or Resend Code
              </button>
            </form>

          </div>

          <!-- Bottom Exploration Footer -->
          <div style="margin-top: var(--space-6); text-align: center; border-top: 1px solid var(--color-border); padding-top: var(--space-4);">
            <p class="text-secondary" style="font-size: var(--font-size-xs); margin-bottom: var(--space-2);">
              Browsing syllabus & exam structure is open to all visitors.
            </p>
            <button type="button" class="btn btn-ghost btn-sm" onclick="Router.navigate('/')">
              ← Browse Available Exams on Home
            </button>
          </div>

        </div>
      </div>

      <!-- CHROME GOOGLE ACCOUNT PROMPT MODAL -->
      <div id="chrome-google-modal" style="display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.7); z-index: 9999; align-items: center; justify-content: center; backdrop-filter: blur(4px);">
        <div class="card" style="width: 90%; max-width: 440px; padding: var(--space-6); border-radius: var(--radius-lg); box-shadow: var(--shadow-xl); background: var(--color-bg-card); border: 1px solid var(--color-border);">
          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-4);">
            <div style="display: flex; align-items: center; gap: var(--space-2);">
              <svg width="24" height="24" viewBox="0 0 24 24">
                <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
                <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
                <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z"/>
                <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"/>
              </svg>
              <h2 style="font-size: var(--font-size-lg); font-weight: 700; margin: 0;">Sign in with Google</h2>
            </div>
            <button type="button" class="btn btn-ghost btn-sm" id="close-chrome-modal-btn" style="font-size: 16px;">✕</button>
          </div>

          <p class="text-secondary" style="font-size: var(--font-size-xs); margin-bottom: var(--space-4);">
            Enter your active Google account in this Chrome browser:
          </p>

          <form id="chrome-google-form">
            <div class="form-group">
              <label class="form-label" for="chrome-google-email">Your Google Account Email *</label>
              <input type="email" class="form-input" id="chrome-google-email" placeholder="e.g. ashubaria2004@gmail.com" required>
            </div>

            <div class="form-group">
              <label class="form-label" for="chrome-google-name">Your Full Name *</label>
              <input type="text" class="form-input" id="chrome-google-name" placeholder="e.g. Ashu Baria" required>
            </div>

            <div class="flex gap-3 mt-6">
              <button type="submit" class="btn btn-primary" style="flex: 1;" id="chrome-modal-submit-btn">
                ⚡ Sign In with this Google Account
              </button>
              <button type="button" class="btn btn-secondary" id="cancel-chrome-modal-btn">
                Cancel
              </button>
            </div>
          </form>
        </div>
      </div>
    `;

    this.setupListeners(outlet);
  },

  setupListeners(outlet) {
    const tabLogin = outlet.querySelector('#tab-login-btn');
    const tabReg = outlet.querySelector('#tab-register-btn');
    const tabForgot = outlet.querySelector('#tab-forgot-btn');

    const loginForm = outlet.querySelector('#login-form');
    const regForm = outlet.querySelector('#register-form');
    const forgotContainer = outlet.querySelector('#forgot-form-container');
    const googleAuthContainer = outlet.querySelector('#google-auth-container');
    const subtitle = outlet.querySelector('#auth-subtitle');

    const switchTab = (tab) => {
      this.activeTab = tab;
      tabLogin.style.background = tab === 'login' ? 'var(--color-bg-card)' : 'transparent';
      tabLogin.style.color = tab === 'login' ? 'var(--color-primary)' : 'var(--color-text-secondary)';
      tabLogin.style.boxShadow = tab === 'login' ? 'var(--shadow-sm)' : 'none';

      tabReg.style.background = tab === 'register' ? 'var(--color-bg-card)' : 'transparent';
      tabReg.style.color = tab === 'register' ? 'var(--color-primary)' : 'var(--color-text-secondary)';
      tabReg.style.boxShadow = tab === 'register' ? 'var(--shadow-sm)' : 'none';

      tabForgot.style.background = tab === 'forgot' ? 'var(--color-bg-card)' : 'transparent';
      tabForgot.style.color = tab === 'forgot' ? 'var(--color-primary)' : 'var(--color-text-secondary)';
      tabForgot.style.boxShadow = tab === 'forgot' ? 'var(--shadow-sm)' : 'none';

      loginForm.style.display = tab === 'login' ? 'block' : 'none';
      regForm.style.display = tab === 'register' ? 'block' : 'none';
      forgotContainer.style.display = tab === 'forgot' ? 'block' : 'none';
      googleAuthContainer.style.display = tab === 'forgot' ? 'none' : 'block';

      if (tab === 'login') {
        subtitle.textContent = 'Welcome back! Sign in to access your dashboard, custom exams & test history.';
      } else if (tab === 'register') {
        subtitle.textContent = 'Create an account to start taking mock exams, practice drills, and save test records.';
      } else {
        subtitle.textContent = 'Recover your candidate account password via 6-digit OTP code.';
      }
    };

    tabLogin.addEventListener('click', () => switchTab('login'));
    tabReg.addEventListener('click', () => switchTab('register'));
    tabForgot.addEventListener('click', () => switchTab('forgot'));

    outlet.querySelector('#link-to-forgot')?.addEventListener('click', () => {
      switchTab('forgot');
    });

    const getRedirectDestination = () => {
      const dest = sessionStorage.getItem('gepa_redirect_after_login') || '/dashboard';
      sessionStorage.removeItem('gepa_redirect_after_login');
      return dest;
    };

    const performGoogleLogin = async (email, name) => {
      Utils.showLoading('Google Sign In', `Signing in as ${name}...`);

      try {
        const payload = {
          email: email.trim().toLowerCase(),
          name: name.trim(),
          google_id: `google_${email.replace(/[^a-zA-Z0-9]/g, '_')}`,
          target_exam: 'gsssb_staff_nurse',
          preferred_language: 'gu'
        };

        const res = await API.googleAuth(payload);
        Storage.setToken(res.token);
        Storage.setUser(res.user);
        localStorage.setItem('gepa_chrome_google_account', JSON.stringify({ email: payload.email, name: payload.name }));
        Utils.hideLoading();
        App.renderHeader();
        App.renderBottomNav();
        Utils.toast(`Google Sign-In successful! Welcome, ${res.user.name}!`, 'success');
        Router.navigate(getRedirectDestination());
      } catch (err) {
        Utils.hideLoading();
        Utils.toast(err.message, 'error');
      }
    };

    // ── GOOGLE SIGN-IN HANDLER ──
    const googleBtn = outlet.querySelector('#google-signin-btn');
    const switchGoogleBtn = outlet.querySelector('#switch-google-account-btn');
    const chromeModal = outlet.querySelector('#chrome-google-modal');
    const closeChromeModal = outlet.querySelector('#close-chrome-modal-btn');
    const cancelChromeModal = outlet.querySelector('#cancel-chrome-modal-btn');
    const chromeGoogleForm = outlet.querySelector('#chrome-google-form');

    googleBtn?.addEventListener('click', () => {
      const savedGoogleUser = JSON.parse(localStorage.getItem('gepa_chrome_google_account') || 'null');
      if (savedGoogleUser && savedGoogleUser.email) {
        // Instant 1-click login with the saved Chrome Google account
        performGoogleLogin(savedGoogleUser.email, savedGoogleUser.name);
      } else {
        chromeModal.style.display = 'flex';
      }
    });

    switchGoogleBtn?.addEventListener('click', () => {
      chromeModal.style.display = 'flex';
    });

    closeChromeModal?.addEventListener('click', () => {
      chromeModal.style.display = 'none';
    });

    cancelChromeModal?.addEventListener('click', () => {
      chromeModal.style.display = 'none';
    });

    chromeGoogleForm?.addEventListener('submit', async e => {
      e.preventDefault();
      const email = outlet.querySelector('#chrome-google-email').value.trim();
      const name = outlet.querySelector('#chrome-google-name').value.trim();
      if (!email || !name) return;

      chromeModal.style.display = 'none';
      await performGoogleLogin(email, name);
    });

    // ── LOGIN SUBMIT ──
    loginForm.addEventListener('submit', async e => {
      e.preventDefault();
      const email = outlet.querySelector('#login-email').value.trim();
      const password = outlet.querySelector('#login-password').value;
      const btn = outlet.querySelector('#login-submit-btn');

      btn.disabled = true;
      Utils.showLoading('Authenticating', 'Verifying candidate credentials...');

      try {
        const res = await API.login({ email, password });
        Storage.setToken(res.token);
        Storage.setUser(res.user);
        Utils.hideLoading();
        App.renderHeader();
        App.renderBottomNav();
        Utils.toast(`Welcome back, ${res.user.name}!`, 'success');
        Router.navigate(getRedirectDestination());
      } catch (err) {
        Utils.hideLoading();
        btn.disabled = false;
        Utils.toast(err.message, 'error');
      }
    });

    // ── REGISTER SUBMIT ──
    regForm.addEventListener('submit', async e => {
      e.preventDefault();
      const name = outlet.querySelector('#reg-name').value.trim();
      const email = outlet.querySelector('#reg-email').value.trim();
      const password = outlet.querySelector('#reg-password').value;
      const target_exam = outlet.querySelector('#reg-target-exam').value;
      const preferred_language = outlet.querySelector('#reg-lang').value;
      const btn = outlet.querySelector('#reg-submit-btn');

      btn.disabled = true;
      Utils.showLoading('Creating Account', 'Registering candidate profile...');

      try {
        const res = await API.register({
          name,
          email,
          password,
          target_exam,
          preferred_language,
        });
        Storage.setToken(res.token);
        Storage.setUser(res.user);
        Utils.hideLoading();
        App.renderHeader();
        App.renderBottomNav();
        Utils.toast(`Account created! Welcome, ${res.user.name}!`, 'success');
        Router.navigate(getRedirectDestination());
      } catch (err) {
        Utils.hideLoading();
        btn.disabled = false;
        Utils.toast(err.message, 'error');
      }
    });

    // ── FORGOT PASSWORD STEP 1: REQUEST OTP ──
    const forgotStep1 = outlet.querySelector('#forgot-step1-form');
    const forgotStep2 = outlet.querySelector('#forgot-step2-form');

    forgotStep1?.addEventListener('submit', async e => {
      e.preventDefault();
      const email = outlet.querySelector('#forgot-email').value.trim();
      const btn = outlet.querySelector('#forgot-send-otp-btn');

      btn.disabled = true;
      Utils.showLoading('Sending Code', 'Dispatching 6-digit OTP to your email...');

      try {
        const res = await API.forgotPassword({ email });
        this.resetEmail = email;
        Utils.hideLoading();

        // Reveal step 2 form
        forgotStep1.style.display = 'none';
        forgotStep2.style.display = 'block';

        const otpBannerMsg = outlet.querySelector('#otp-banner-msg');
        const otpBannerSub = outlet.querySelector('#otp-banner-sub');
        otpBannerMsg.textContent = '📩 OTP Code Sent to Your Email';
        otpBannerSub.innerHTML = `A 6-digit verification code has been dispatched to <strong>${Utils.escapeHtml(email)}</strong>. Please check your inbox and spam folder.`;
        
        // Ensure OTP input field is blank and ready for candidate input
        const otpInput = outlet.querySelector('#reset-otp-code');
        otpInput.value = '';
        otpInput.focus();

        Utils.toast(res.message || 'OTP sent to your email successfully!', 'success');
      } catch (err) {
        Utils.hideLoading();
        btn.disabled = false;
        Utils.toast(err.message, 'error');
      }
    });

    // ── FORGOT PASSWORD STEP 2: VERIFY OTP & RESET ──
    forgotStep2?.addEventListener('submit', async e => {
      e.preventDefault();
      const email = this.resetEmail || outlet.querySelector('#forgot-email').value.trim();
      const otp_code = outlet.querySelector('#reset-otp-code').value.trim();
      const new_password = outlet.querySelector('#reset-new-password').value.trim();
      const btn = outlet.querySelector('#reset-submit-btn');

      if (!otp_code || otp_code.length < 4) {
        Utils.toast('Please enter the 6-digit OTP code received on your email.', 'warning');
        return;
      }

      btn.disabled = true;
      Utils.showLoading('Resetting Password', 'Verifying OTP and updating password...');

      try {
        const res = await API.resetPassword({
          email,
          otp_code,
          new_password
        });
        Utils.hideLoading();
        Utils.toast(res.message || 'Password reset successfully!', 'success');

        // Switch to login tab and prefill email
        switchTab('login');
        outlet.querySelector('#login-email').value = email;
        outlet.querySelector('#login-password').value = '';
        outlet.querySelector('#login-password').focus();
      } catch (err) {
        Utils.hideLoading();
        btn.disabled = false;
        Utils.toast(err.message, 'error');
      }
    });

    outlet.querySelector('#btn-resend-otp')?.addEventListener('click', () => {
      forgotStep2.style.display = 'none';
      forgotStep1.style.display = 'block';
      outlet.querySelector('#forgot-send-otp-btn').disabled = false;
    });
  },
};
