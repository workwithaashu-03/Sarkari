/**
 * Auth Page — Candidate Sign In, Registration, Official Google Identity & OTP Password Reset
 */
const AuthPage = {
  activeTab: 'login', // 'login' | 'register' | 'forgot'
  resetEmail: '',
  gisInitialized: false,

  async render(outlet, params = {}) {
    if (params.mode === 'register' || window.location.hash.includes('register')) {
      this.activeTab = 'register';
    } else if (params.mode === 'forgot' || window.location.hash.includes('forgot')) {
      this.activeTab = 'forgot';
    } else {
      this.activeTab = 'login';
    }

    if (!CONFIG.GOOGLE_CLIENT_ID) {
      try {
        const authCfg = await API.getAuthConfig();
        if (authCfg && authCfg.google_client_id) {
          CONFIG.GOOGLE_CLIENT_ID = authCfg.google_client_id;
        }
      } catch {
        // Backend config not reachable
      }
    }

    outlet.innerHTML = `
      <div class="container page-wrapper animate-fade-in" style="max-width: 500px; margin: var(--space-6) auto;">
        ${Utils.renderBreadcrumb([
          { label: 'Home', href: '#/' },
          { label: this.activeTab === 'login' ? 'Candidate Sign In' : (this.activeTab === 'register' ? 'Create Account' : 'Reset Password') },
        ])}

        <div class="card auth-card" style="padding: var(--space-6); box-shadow: var(--shadow-lg); border-radius: var(--radius-lg); position: relative; border: 1px solid var(--color-border);">
          
          <div style="text-align: center; margin-bottom: var(--space-5);">
            <div style="width: 56px; height: 56px; margin: 0 auto var(--space-3); border-radius: var(--radius-md); background: linear-gradient(135deg, var(--color-primary), var(--color-accent)); display: flex; align-items: center; justify-content: center; color: white; font-size: 26px; box-shadow: var(--shadow-sm);">
              🩺
            </div>
            <h1 style="font-size: var(--font-size-2xl); font-weight: 800; color: var(--color-text); margin-bottom: var(--space-1); letter-spacing: -0.02em;">
              ${CONFIG.APP_NAME}
            </h1>
            <p class="text-secondary" style="font-size: var(--font-size-sm); line-height: 1.5;" id="auth-subtitle">
              ${this.activeTab === 'login' 
                ? 'Welcome back! Sign in to access your mock exams, ranking & test history.' 
                : (this.activeTab === 'register' 
                  ? 'Create an account to start full paper mocks, custom drills, and save progress.' 
                  : 'Recover your candidate account password via 6-digit OTP code.')}
            </p>
          </div>

          <!-- Tab Switcher -->
          <div class="auth-tab-bar" style="display: flex; background: var(--color-bg-alt); padding: 4px; border-radius: var(--radius-md); margin-bottom: var(--space-5); gap: 4px;">
            <button 
              type="button" 
              class="btn btn-sm auth-tab-btn" 
              id="tab-login-btn"
              style="flex: 1; font-weight: 600; font-size: var(--font-size-xs); ${this.activeTab === 'login' ? 'background: var(--color-bg-card); box-shadow: var(--shadow-sm); color: var(--color-primary);' : 'background: transparent; color: var(--color-text-secondary);'}"
            >
              Sign In
            </button>
            <button 
              type="button" 
              class="btn btn-sm auth-tab-btn" 
              id="tab-register-btn"
              style="flex: 1; font-weight: 600; font-size: var(--font-size-xs); ${this.activeTab === 'register' ? 'background: var(--color-bg-card); box-shadow: var(--shadow-sm); color: var(--color-primary);' : 'background: transparent; color: var(--color-text-secondary);'}"
            >
              Create Account
            </button>
            <button 
              type="button" 
              class="btn btn-sm auth-tab-btn" 
              id="tab-forgot-btn"
              style="flex: 1; font-weight: 600; font-size: var(--font-size-xs); ${this.activeTab === 'forgot' ? 'background: var(--color-bg-card); box-shadow: var(--shadow-sm); color: var(--color-primary);' : 'background: transparent; color: var(--color-text-secondary);'}"
            >
              Reset Password
            </button>
          </div>

          <!-- GOOGLE ONE-TAP & OAUTH SECTION -->
          <div id="google-auth-container" style="margin-bottom: var(--space-5); ${this.activeTab === 'forgot' ? 'display: none;' : 'display: block;'}">
            
            <!-- Official GIS Container -->
            <div id="gis-button-wrapper" style="width: 100%; display: flex; justify-content: center; margin-bottom: var(--space-2); min-height: 44px;">
              <button 
                type="button" 
                class="btn btn-secondary google-btn" 
                id="google-signin-btn"
                style="width: 100%; display: flex; align-items: center; justify-content: center; gap: var(--space-3); padding: 11px 16px; border: 1px solid var(--color-border); font-weight: 700; background: var(--color-surface); border-radius: var(--radius-md); box-shadow: var(--shadow-sm); transition: all var(--transition-fast);"
              >
                <svg width="20" height="20" viewBox="0 0 24 24" style="flex-shrink: 0;">
                  <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
                  <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
                  <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z"/>
                  <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"/>
                </svg>
                <span>Continue with Google</span>
              </button>
            </div>

            <div style="display: flex; align-items: center; gap: var(--space-3); margin: var(--space-4) 0 var(--space-3);">
              <div style="flex: 1; height: 1px; background: var(--color-border);"></div>
              <span class="text-secondary" style="font-size: var(--font-size-xs); text-transform: uppercase; font-weight: 600; letter-spacing: 0.04em;">or continue with email</span>
              <div style="flex: 1; height: 1px; background: var(--color-border);"></div>
            </div>
          </div>

          <!-- 1. LOGIN FORM -->
          <form id="login-form" style="${this.activeTab === 'login' ? 'display: block;' : 'display: none;'}">
            <div class="form-group">
              <label class="form-label" for="login-email">Email Address *</label>
              <input type="email" class="form-input" id="login-email" placeholder="candidate@example.com" required autocomplete="email">
            </div>

            <div class="form-group">
              <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-1);">
                <label class="form-label" for="login-password" style="margin-bottom: 0;">Password *</label>
                <a href="javascript:void(0)" id="link-to-forgot" style="font-size: var(--font-size-xs); color: var(--color-primary); font-weight: 600; text-decoration: none;">
                  Forgot Password?
                </a>
              </div>
              <div style="position: relative;">
                <input type="password" class="form-input" id="login-password" placeholder="••••••••" required autocomplete="current-password" style="padding-right: 42px;">
                <button type="button" class="pwd-toggle-btn" data-target="login-password" aria-label="Toggle password visibility" title="Show/Hide Password" style="position: absolute; right: 8px; top: 50%; transform: translateY(-50%); background: none; border: none; padding: 6px; cursor: pointer; color: var(--color-text-muted); font-size: 16px; display: flex; align-items: center; justify-content: center;">
                  👁️
                </button>
              </div>
            </div>

            <button type="submit" class="btn btn-primary btn-lg" style="width: 100%; margin-top: var(--space-3); font-weight: 700;" id="login-submit-btn">
              Sign In to SarkariAI
            </button>
          </form>

          <!-- 2. REGISTER FORM -->
          <form id="register-form" style="${this.activeTab === 'register' ? 'display: block;' : 'display: none;'}">
            <div class="form-group">
              <label class="form-label" for="reg-name">Full Name *</label>
              <input type="text" class="form-input" id="reg-name" placeholder="e.g. Ramesh Patel" required minlength="2" autocomplete="name">
            </div>

            <div class="form-group">
              <label class="form-label" for="reg-email">Email Address *</label>
              <input type="email" class="form-input" id="reg-email" placeholder="candidate@example.com" required autocomplete="email">
            </div>

            <div class="form-group">
              <label class="form-label" for="reg-password">Password (Min 6 Characters) *</label>
              <div style="position: relative;">
                <input type="password" class="form-input" id="reg-password" placeholder="Create a strong password" required minlength="6" autocomplete="new-password" style="padding-right: 42px;">
                <button type="button" class="pwd-toggle-btn" data-target="reg-password" aria-label="Toggle password visibility" title="Show/Hide Password" style="position: absolute; right: 8px; top: 50%; transform: translateY(-50%); background: none; border: none; padding: 6px; cursor: pointer; color: var(--color-text-muted); font-size: 16px; display: flex; align-items: center; justify-content: center;">
                  👁️
                </button>
              </div>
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

            <button type="submit" class="btn btn-accent btn-lg" style="width: 100%; margin-top: var(--space-3); font-weight: 700;" id="reg-submit-btn">
              Create Candidate Account
            </button>
          </form>

          <!-- 3. FORGOT PASSWORD / OTP RESET FORM -->
          <div id="forgot-form-container" style="${this.activeTab === 'forgot' ? 'display: block;' : 'display: none;'}">
            
            <!-- Step 1: Send OTP -->
            <form id="forgot-step1-form">
              <p class="text-secondary" style="font-size: var(--font-size-sm); margin-bottom: var(--space-4);">
                Enter your registered email address. A 6-digit verification code will be sent to your email to securely reset your password.
              </p>
              
              <div class="form-group">
                <label class="form-label" for="forgot-email">Registered Email Address *</label>
                <input type="email" class="form-input" id="forgot-email" placeholder="candidate@example.com" required autocomplete="email">
              </div>

              <button type="submit" class="btn btn-primary btn-lg" style="width: 100%; font-weight: 700;" id="forgot-send-otp-btn">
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
                <p class="form-hint" style="text-align: center;">Enter the 6-digit code sent to your email.</p>
              </div>

              <div class="form-group">
                <label class="form-label" for="reset-new-password">New Password (Min 6 Characters) *</label>
                <div style="position: relative;">
                  <input type="password" class="form-input" id="reset-new-password" placeholder="Enter new strong password" minlength="6" required autocomplete="new-password" style="padding-right: 42px;">
                  <button type="button" class="pwd-toggle-btn" data-target="reset-new-password" aria-label="Toggle password visibility" title="Show/Hide Password" style="position: absolute; right: 8px; top: 50%; transform: translateY(-50%); background: none; border: none; padding: 6px; cursor: pointer; color: var(--color-text-muted); font-size: 16px; display: flex; align-items: center; justify-content: center;">
                    👁️
                  </button>
                </div>
              </div>

              <button type="submit" class="btn btn-success btn-lg" style="width: 100%; font-weight: 700;" id="reset-submit-btn">
                🔑 Verify OTP & Reset Password
              </button>

              <button type="button" class="btn btn-ghost btn-sm" id="btn-resend-otp" style="width: 100%; margin-top: var(--space-2);">
                ← Change Email or Resend Code
              </button>
            </form>

          </div>

          <!-- Bottom Navigation Links -->
          <div style="margin-top: var(--space-5); text-align: center; border-top: 1px solid var(--color-border); padding-top: var(--space-4);">
            <button type="button" class="btn btn-ghost btn-sm" onclick="Router.navigate('/')" style="color: var(--color-text-secondary); font-size: var(--font-size-xs);">
              ← Return to Home & Browse Exam Tracks
            </button>
          </div>

        </div>
      </div>

      <!-- GOOGLE CONFIG / OAUTH CLIENT ID MODAL (For 1-click GIS setup) -->
      <div id="google-config-modal" class="modal-backdrop" style="display: none; z-index: var(--z-modal-backdrop);">
        <div class="modal" style="max-width: 460px; padding: var(--space-6);">
          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-3);">
            <div style="display: flex; align-items: center; gap: var(--space-2);">
              <svg width="22" height="22" viewBox="0 0 24 24">
                <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
                <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
                <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z"/>
                <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"/>
              </svg>
              <h3 style="font-size: var(--font-size-base); font-weight: 700; margin: 0;">Google Sign-In Connection</h3>
            </div>
            <button type="button" class="btn btn-ghost btn-sm" id="close-google-config-modal" style="font-size: 18px; line-height: 1;">✕</button>
          </div>

          <p class="text-secondary" style="font-size: var(--font-size-xs); line-height: 1.5; margin-bottom: var(--space-4);">
            To connect directly with official Google OAuth, you can provide your Google OAuth Client ID (from Google Cloud Console), or use standard Email & Password registration which is 100% active.
          </p>

          <form id="google-client-id-form">
            <div class="form-group">
              <label class="form-label" for="input-google-client-id" style="font-size: var(--font-size-xs);">Google OAuth Client ID</label>
              <input type="text" class="form-input" id="input-google-client-id" placeholder="e.g. 123456789-xyz.apps.googleusercontent.com" value="${Utils.escapeHtml(CONFIG.GOOGLE_CLIENT_ID || '')}">
              <p class="form-hint">Obtain from Google Cloud Console → APIs & Services → Credentials.</p>
            </div>

            <div style="display: flex; gap: var(--space-3); margin-top: var(--space-4);">
              <button type="submit" class="btn btn-primary" style="flex: 1; font-weight: 600;">
                💾 Save Client ID & Reload
              </button>
              <button type="button" class="btn btn-secondary" id="cancel-google-config-modal">
                Cancel
              </button>
            </div>
          </form>
        </div>
      </div>
    `;

    this.setupListeners(outlet);
    this.initGoogleIdentity(outlet);
  },

  initGoogleIdentity(outlet) {
    const googleClientId = CONFIG.GOOGLE_CLIENT_ID;
    if (!googleClientId) {
      return;
    }

    if (!window.google || !window.google.accounts || !window.google.accounts.id) {
      setTimeout(() => {
        if (window.google && window.google.accounts && window.google.accounts.id) {
          this.initGoogleIdentity(outlet);
        }
      }, 700);
      return;
    }

    try {
      window.google.accounts.id.initialize({
        client_id: googleClientId,
        callback: async (response) => {
          if (response && response.credential) {
            await this.handleGoogleCredentialResponse(response.credential);
          }
        },
        auto_select: false,
        cancel_on_tap_outside: true,
      });

      const wrapper = outlet.querySelector('#gis-button-wrapper');
      if (wrapper) {
        wrapper.innerHTML = '<div id="g_id_signin_rendered" style="display: flex; justify-content: center; width: 100%;"></div>';
        const renderTarget = outlet.querySelector('#g_id_signin_rendered');
        if (renderTarget) {
          window.google.accounts.id.renderButton(renderTarget, {
            theme: Storage.getTheme() === 'dark' ? 'filled_black' : 'outline',
            size: 'large',
            type: 'standard',
            shape: 'rectangular',
            text: 'continue_with',
            logo_alignment: 'left',
            width: Math.min(360, window.innerWidth - 64),
          });
        }
      }
      this.gisInitialized = true;
    } catch (e) {
      console.warn('Google Identity initialization notice:', e);
    }
  },

  async handleGoogleCredentialResponse(credentialJwt) {
    Utils.showLoading('Google Sign In', 'Verifying Google credentials...');

    try {
      const res = await API.googleAuth({
        token: credentialJwt,
        target_exam: 'gsssb_staff_nurse',
        preferred_language: 'gu'
      });

      Storage.setToken(res.token);
      Storage.setUser(res.user);
      Utils.hideLoading();
      App.renderHeader();
      App.renderBottomNav();
      Utils.toast(`Google Sign-In successful! Welcome, ${res.user.name}!`, 'success');
      
      const dest = sessionStorage.getItem('gepa_redirect_after_login') || '/dashboard';
      sessionStorage.removeItem('gepa_redirect_after_login');
      Router.navigate(dest);
    } catch (err) {
      Utils.hideLoading();
      Utils.toast(err.message || 'Google authentication failed. Please use email and password.', 'error');
    }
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
      
      [tabLogin, tabReg, tabForgot].forEach(btn => {
        btn.style.background = 'transparent';
        btn.style.color = 'var(--color-text-secondary)';
        btn.style.boxShadow = 'none';
      });

      if (tab === 'login') {
        tabLogin.style.background = 'var(--color-bg-card)';
        tabLogin.style.color = 'var(--color-primary)';
        tabLogin.style.boxShadow = 'var(--shadow-sm)';
        subtitle.textContent = 'Welcome back! Sign in to access your mock exams, ranking & test history.';
      } else if (tab === 'register') {
        tabReg.style.background = 'var(--color-bg-card)';
        tabReg.style.color = 'var(--color-primary)';
        tabReg.style.boxShadow = 'var(--shadow-sm)';
        subtitle.textContent = 'Create an account to start full paper mocks, custom drills, and save progress.';
      } else {
        tabForgot.style.background = 'var(--color-bg-card)';
        tabForgot.style.color = 'var(--color-primary)';
        tabForgot.style.boxShadow = 'var(--shadow-sm)';
        subtitle.textContent = 'Recover your candidate account password via 6-digit OTP code.';
      }

      loginForm.style.display = tab === 'login' ? 'block' : 'none';
      regForm.style.display = tab === 'register' ? 'block' : 'none';
      forgotContainer.style.display = tab === 'forgot' ? 'block' : 'none';
      googleAuthContainer.style.display = tab === 'forgot' ? 'none' : 'block';
    };

    tabLogin?.addEventListener('click', () => switchTab('login'));
    tabReg?.addEventListener('click', () => switchTab('register'));
    tabForgot?.addEventListener('click', () => switchTab('forgot'));

    outlet.querySelector('#link-to-forgot')?.addEventListener('click', () => {
      switchTab('forgot');
    });

    // Password visibility toggles
    outlet.querySelectorAll('.pwd-toggle-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        const targetId = btn.getAttribute('data-target');
        const input = outlet.querySelector(`#${targetId}`);
        if (!input) return;

        if (input.type === 'password') {
          input.type = 'text';
          btn.textContent = '🙈';
        } else {
          input.type = 'password';
          btn.textContent = '👁️';
        }
      });
    });

    const getRedirectDestination = () => {
      const dest = sessionStorage.getItem('gepa_redirect_after_login') || '/dashboard';
      sessionStorage.removeItem('gepa_redirect_after_login');
      return dest;
    };

    // ── GOOGLE SIGN-IN BUTTON CLICK (When GIS rendered button is not active) ──
    const googleBtn = outlet.querySelector('#google-signin-btn');
    const googleModal = outlet.querySelector('#google-config-modal');
    const closeGoogleModal = outlet.querySelector('#close-google-config-modal');
    const cancelGoogleModal = outlet.querySelector('#cancel-google-config-modal');
    const googleClientIdForm = outlet.querySelector('#google-client-id-form');

    googleBtn?.addEventListener('click', () => {
      if (CONFIG.GOOGLE_CLIENT_ID && window.google && window.google.accounts && window.google.accounts.id) {
        window.google.accounts.id.prompt();
      } else {
        if (googleModal) googleModal.style.display = 'flex';
      }
    });

    closeGoogleModal?.addEventListener('click', () => {
      if (googleModal) googleModal.style.display = 'none';
    });

    cancelGoogleModal?.addEventListener('click', () => {
      if (googleModal) googleModal.style.display = 'none';
    });

    googleClientIdForm?.addEventListener('submit', e => {
      e.preventDefault();
      const val = outlet.querySelector('#input-google-client-id').value.trim();
      if (val) {
        localStorage.setItem('gepa_google_client_id', val);
        CONFIG.GOOGLE_CLIENT_ID = val;
        Utils.toast('Google Client ID saved! Initializing Google Sign-In...', 'success');
        if (googleModal) googleModal.style.display = 'none';
        this.initGoogleIdentity(outlet);
      } else {
        localStorage.removeItem('gepa_google_client_id');
        CONFIG.GOOGLE_CLIENT_ID = '';
        if (googleModal) googleModal.style.display = 'none';
      }
    });

    // ── LOGIN SUBMIT ──
    loginForm?.addEventListener('submit', async e => {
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
        Utils.toast(err.message || 'Login failed. Please check your email and password.', 'error');
      }
    });

    // ── REGISTER SUBMIT ──
    regForm?.addEventListener('submit', async e => {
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
        Utils.toast(err.message || 'Registration failed.', 'error');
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
        
        const otpInput = outlet.querySelector('#reset-otp-code');
        otpInput.value = '';
        otpInput.focus();

        Utils.toast(res.message || 'OTP sent to your email successfully!', 'success');
      } catch (err) {
        Utils.hideLoading();
        btn.disabled = false;
        Utils.toast(err.message || 'Unable to send reset OTP.', 'error');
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
        Utils.toast(err.message || 'Password reset failed.', 'error');
      }
    });

    outlet.querySelector('#btn-resend-otp')?.addEventListener('click', () => {
      forgotStep2.style.display = 'none';
      forgotStep1.style.display = 'block';
      outlet.querySelector('#forgot-send-otp-btn').disabled = false;
    });
  },
};
