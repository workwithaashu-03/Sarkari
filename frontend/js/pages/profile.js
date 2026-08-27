/**
 * Candidate Profile & Settings Management Page
 */
const ProfilePage = {
  async render(outlet) {
    const user = Storage.getUser();
    if (!Storage.isLoggedIn()) {
      outlet.innerHTML = `
        <div class="container page-wrapper text-center animate-fade-in" style="max-width: 500px; margin: var(--space-12) auto;">
          <div style="font-size: 48px; margin-bottom: var(--space-3);">👤</div>
          <h2 style="margin-bottom: var(--space-2);">Sign In to Access Your Profile</h2>
          <p class="text-secondary" style="margin-bottom: var(--space-6);">
            Please sign in to view your candidate profile, update personal details, and manage your account.
          </p>
          <div style="display: flex; gap: var(--space-3); justify-content: center;">
            <button class="btn btn-primary btn-lg" onclick="Router.navigate('/login')">Sign In</button>
            <button class="btn btn-secondary btn-lg" onclick="Router.navigate('/register')">Create Account</button>
          </div>
        </div>`;
      return;
    }

    Utils.showLoading('Loading Profile', 'Fetching candidate details...');

    let profile = user;
    try {
      const liveProfile = await API.getMe();
      if (liveProfile) {
        profile = liveProfile;
        Storage.setUser(liveProfile);
      }
    } catch {
      // Use cached user profile
    }
    Utils.hideLoading();

    const targetExam = profile.target_exam || 'gsssb_staff_nurse';
    const targetTitle = targetExam.replace(/_/g, ' ').toUpperCase();
    const joinDate = profile.created_at ? new Date(profile.created_at).toLocaleDateString() : 'Active Candidate';

    outlet.innerHTML = `
      <div class="container page-wrapper animate-fade-in" style="max-width: 780px; margin: var(--space-6) auto;">
        ${Utils.renderBreadcrumb([
          { label: 'Home', href: '#/' },
          { label: 'Dashboard', href: '#/dashboard' },
          { label: 'Candidate Profile & Settings' },
        ])}

        <!-- Profile Header Card -->
        <div class="card" style="background: linear-gradient(135deg, var(--color-primary-dark) 0%, var(--color-primary) 100%); color: #ffffff; padding: var(--space-6); border-radius: var(--radius-lg); margin-bottom: var(--space-6); box-shadow: var(--shadow-md);">
          <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: var(--space-4);">
            <div style="display: flex; align-items: center; gap: var(--space-4);">
              <div style="width: 64px; height: 64px; border-radius: 50%; background: rgba(255,255,255,0.2); display: flex; align-items: center; justify-content: center; font-size: 28px; font-weight: 800; border: 2px solid rgba(255,255,255,0.4);">
                ${profile.name.charAt(0).toUpperCase()}
              </div>
              <div>
                <h1 style="font-size: var(--font-size-2xl); font-weight: 800; color: #ffffff; margin-bottom: 2px;">
                  ${profile.name}
                </h1>
                <div style="font-size: var(--font-size-sm); opacity: 0.9; margin-bottom: var(--space-2);">
                  📧 ${profile.email}
                </div>
                <div style="display: flex; gap: var(--space-2); flex-wrap: wrap;">
                  <span class="badge" style="background: rgba(255,255,255,0.25); color: #ffffff; font-size: 11px;">
                    🎯 Target: ${targetTitle}
                  </span>
                  <span class="badge" style="background: rgba(255,255,255,0.15); color: #ffffff; font-size: 11px;">
                    📅 Member Since: ${joinDate}
                  </span>
                </div>
              </div>
            </div>

            <div>
              <button class="btn btn-sm" id="profile-signout-btn" style="background: rgba(239, 68, 68, 0.2); color: #ffffff; border: 1px solid rgba(239, 68, 68, 0.4);">
                🚪 Sign Out
              </button>
            </div>
          </div>
        </div>

        <!-- Edit Details Card -->
        <div class="card setup-form-card" style="padding: var(--space-6); box-shadow: var(--shadow-md); margin-bottom: var(--space-6);">
          <h2 style="font-size: var(--font-size-lg); font-weight: 700; margin-bottom: var(--space-4); display: flex; align-items: center; gap: var(--space-2);">
            <span>✏️ Edit Personal Details & Preferences</span>
          </h2>

          <form id="profile-update-form">
            <div class="form-group">
              <label class="form-label" for="prof-name">Full Name *</label>
              <input type="text" class="form-input" id="prof-name" value="${Utils.escapeHtml(profile.name)}" required minlength="2">
            </div>

            <div class="form-group">
              <label class="form-label" for="prof-email">Email Address (Registered)</label>
              <input type="email" class="form-input" id="prof-email" value="${Utils.escapeHtml(profile.email)}" disabled style="opacity: 0.7; cursor: not-allowed;">
              <p class="form-hint">Email address is linked to your candidate ID and cannot be changed.</p>
            </div>

            <div class="form-row">
              <div class="form-group">
                <label class="form-label" for="prof-target-exam">Target Examination Track</label>
                <select class="form-select" id="prof-target-exam">
                  <option value="gsssb_staff_nurse" ${targetExam === 'gsssb_staff_nurse' ? 'selected' : ''}>🩺 GSSSB / CHC Staff Nurse (Class-III)</option>
                  <option value="phc_staff_nurse_gujarat" ${targetExam === 'phc_staff_nurse_gujarat' ? 'selected' : ''}>🩺 Gujarat PHC Staff Nurse (Arogya Sathi)</option>
                  <option value="gmers_staff_nurse" ${targetExam === 'gmers_staff_nurse' ? 'selected' : ''}>🩺 GMERS Medical College Staff Nurse</option>
                  <option value="civil_hospital_staff_nurse_gujarat" ${targetExam === 'civil_hospital_staff_nurse_gujarat' ? 'selected' : ''}>🩺 Civil Hospital Staff Nurse (COH Pattern)</option>
                  <option value="nuhm_urban_health_gujarat" ${targetExam === 'nuhm_urban_health_gujarat' ? 'selected' : ''}>🌆 NUHM Urban Health Society Staff Nurse</option>
                  <option value="nhm_gujarat_cho" ${targetExam === 'nhm_gujarat_cho' ? 'selected' : ''}>🩺 NHM Gujarat CHO</option>
                  <option value="amc_smc_staff_nurse" ${targetExam === 'amc_smc_staff_nurse' ? 'selected' : ''}>🩺 AMC / SMC / Municipal Staff Nurse</option>
                  <option value="gpssb_fhw_anm" ${targetExam === 'gpssb_fhw_anm' ? 'selected' : ''}>🩺 GPSSB FHW / ANM</option>
                  <option value="gpsc_nursing_tutor" ${targetExam === 'gpsc_nursing_tutor' ? 'selected' : ''}>🎓 GPSC Nursing Tutor Class-2</option>
                  <option value="aiims_norcet" ${targetExam === 'aiims_norcet' ? 'selected' : ''}>🏥 AIIMS NORCET Nursing Officer</option>
                  <option value="gujarat_msc_nursing" ${targetExam === 'gujarat_msc_nursing' ? 'selected' : ''}>🎓 Gujarat MSc Nursing PG Entrance</option>
                  <option value="rrb_staff_nurse" ${targetExam === 'rrb_staff_nurse' ? 'selected' : ''}>🚂 RRB Railway Staff Nurse</option>
                  <option value="esic_nursing_officer" ${targetExam === 'esic_nursing_officer' ? 'selected' : ''}>🏥 ESIC / UPSC Nursing Officer</option>
                  <option value="gpsc_class_1_2" ${targetExam === 'gpsc_class_1_2' ? 'selected' : ''}>🏛️ GPSC Class 1 & 2 Gazetted</option>
                  <option value="gsssb_cce_group_ab" ${targetExam === 'gsssb_cce_group_ab' ? 'selected' : ''}>🏛️ GSSSB CCE Group A & B</option>
                  <option value="gujarat_police_lrd" ${targetExam === 'gujarat_police_lrd' ? 'selected' : ''}>👮 Gujarat Police Constable / LRD</option>
                  <option value="gpssb_talati" ${targetExam === 'gpssb_talati' ? 'selected' : ''}>📋 GPSSB Talati Mantri</option>
                </select>
              </div>

              <div class="form-group">
                <label class="form-label" for="prof-lang">Preferred Language Medium</label>
                <select class="form-select" id="prof-lang">
                  <option value="gu" ${profile.preferred_language === 'gu' ? 'selected' : ''}>ગુજરાતી (Gujarati)</option>
                  <option value="en" ${profile.preferred_language === 'en' ? 'selected' : ''}>English</option>
                  <option value="hi" ${profile.preferred_language === 'hi' ? 'selected' : ''}>हिंदी (Hindi)</option>
                </select>
              </div>
            </div>

            <!-- Password Change Accordion -->
            <div style="background: var(--color-bg-alt); padding: var(--space-4); border-radius: var(--radius-md); margin-top: var(--space-4); border: 1px solid var(--color-border);">
              <h3 style="font-size: var(--font-size-sm); font-weight: 700; margin-bottom: var(--space-3); color: var(--color-text);">
                🔒 Change Password (Optional)
              </h3>
              
              <div class="form-group">
                <label class="form-label" for="prof-current-pwd" style="font-size: var(--font-size-xs);">Current Password</label>
                <input type="password" class="form-input" id="prof-current-pwd" placeholder="Enter current password to verify">
              </div>

              <div class="form-group" style="margin-bottom: 0;">
                <label class="form-label" for="prof-new-pwd" style="font-size: var(--font-size-xs);">New Password (Min 6 Characters)</label>
                <input type="password" class="form-input" id="prof-new-pwd" placeholder="Enter new strong password" minlength="6">
              </div>
            </div>

            <div class="flex gap-4 mt-6">
              <button type="submit" class="btn btn-primary btn-lg" id="save-profile-btn" style="flex: 1;">
                💾 Save Profile Changes
              </button>
              <button type="button" class="btn btn-secondary btn-lg" onclick="Router.navigate('/dashboard')">
                Cancel
              </button>
            </div>
          </form>
        </div>

        <!-- Quick Links Card -->
        <div class="card" style="padding: var(--space-4); display: flex; justify-content: space-around; flex-wrap: wrap; gap: var(--space-3); text-align: center;">
          <button class="btn btn-ghost" onclick="Router.navigate('/dashboard')">
            📊 View Performance Dashboard
          </button>
          <button class="btn btn-ghost" onclick="Router.navigate('/history')">
            📋 View Test Archive
          </button>
          <button class="btn btn-ghost" onclick="Router.navigate('/custom-builder')">
            ✨ Build Custom Test
          </button>
        </div>

      </div>`;

    this.setupListeners(outlet);
  },

  setupListeners(outlet) {
    const form = outlet.querySelector('#profile-update-form');
    const signoutBtn = outlet.querySelector('#profile-signout-btn');

    signoutBtn?.addEventListener('click', async () => {
      const confirmed = await Utils.confirm('Sign Out', 'Are you sure you want to sign out of your SarkariAI candidate account?');
      if (!confirmed) return;

      Storage.logout();
      App.renderHeader();
      App.renderBottomNav();
      Utils.toast('You have been signed out successfully.', 'info');
      Router.navigate('/');
    });

    form?.addEventListener('submit', async e => {
      e.preventDefault();
      const btn = outlet.querySelector('#save-profile-btn');
      btn.disabled = true;

      const name = outlet.querySelector('#prof-name').value.trim();
      const target_exam = outlet.querySelector('#prof-target-exam').value;
      const preferred_language = outlet.querySelector('#prof-lang').value;
      const current_password = outlet.querySelector('#prof-current-pwd').value.trim() || null;
      const new_password = outlet.querySelector('#prof-new-pwd').value.trim() || null;

      if (new_password && !current_password) {
        Utils.toast('Please enter your current password to set a new password.', 'warning');
        btn.disabled = false;
        return;
      }

      Utils.showLoading('Saving Changes', 'Updating your candidate profile...');

      try {
        const payload = {
          name,
          target_exam,
          preferred_language,
          current_password,
          new_password,
        };

        const updatedProfile = await API.updateProfile(payload);
        Storage.setUser(updatedProfile);
        Utils.hideLoading();
        App.renderHeader();
        Utils.toast('Profile updated successfully!', 'success');
        this.render(outlet);
      } catch (err) {
        Utils.hideLoading();
        btn.disabled = false;
        Utils.toast(err.message, 'error');
      }
    });
  },
};
