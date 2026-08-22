/**
 * Utility helpers
 */
const Utils = {
  escapeHtml(str) {
    if (str == null) return '';
    const div = document.createElement('div');
    div.textContent = String(str);
    return div.innerHTML;
  },

  formatTime(seconds) {
    const s = Math.max(0, Math.floor(seconds));
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    const sec = s % 60;
    if (h > 0) {
      return `${h}:${String(m).padStart(2, '0')}:${String(sec).padStart(2, '0')}`;
    }
    return `${String(m).padStart(2, '0')}:${String(sec).padStart(2, '0')}`;
  },

  formatPercent(value) {
    return `${Number(value || 0).toFixed(1)}%`;
  },

  formatMarks(value) {
    return Number(value || 0).toFixed(2);
  },

  debounce(fn, delay) {
    let timer;
    return (...args) => {
      clearTimeout(timer);
      timer = setTimeout(() => fn(...args), delay);
    };
  },

  getLanguageLabel(code) {
    const lang = CONFIG.LANGUAGES.find(l => l.value === code);
    return lang ? lang.label : code;
  },

  getDifficultyLabel(code) {
    const diff = CONFIG.DIFFICULTIES.find(d => d.value === code);
    return diff ? diff.label : code;
  },

  getExamTitle(exam, lang = 'en') {
    if (lang === 'gu' && exam.title_gu) return exam.title_gu;
    return exam.title || exam.exam_id;
  },

  showLoading(title = 'Loading...', message = 'Please wait') {
    let overlay = document.getElementById('loading-overlay');
    if (!overlay) {
      overlay = document.createElement('div');
      overlay.id = 'loading-overlay';
      overlay.className = 'loading-overlay';
      overlay.innerHTML = `
        <div class="loading-card">
          <div class="spinner"></div>
          <div class="loading-title" id="loading-title"></div>
          <div class="loading-message" id="loading-message"></div>
          <div class="progress-bar mt-4 hidden" id="loading-progress-bar">
            <div class="progress-fill" id="loading-progress-fill" style="width: 0%"></div>
          </div>
          <p class="text-muted mt-4" style="font-size: var(--font-size-xs)" id="loading-hint">
            AI is generating exam questions. This may take 30–90 seconds.
          </p>
        </div>`;
      document.body.appendChild(overlay);
    }
    document.getElementById('loading-title').textContent = title;
    document.getElementById('loading-message').textContent = message;
    overlay.classList.remove('hidden');
    return overlay;
  },

  hideLoading() {
    const overlay = document.getElementById('loading-overlay');
    if (overlay) overlay.classList.add('hidden');
  },

  updateLoadingProgress(percent, message) {
    const bar = document.getElementById('loading-progress-bar');
    const fill = document.getElementById('loading-progress-fill');
    const msg = document.getElementById('loading-message');
    if (bar) bar.classList.remove('hidden');
    if (fill) fill.style.width = `${Math.min(100, percent)}%`;
    if (msg && message) msg.textContent = message;
  },

  toast(message, type = 'info') {
    let container = document.getElementById('toast-container');
    if (!container) {
      container = document.createElement('div');
      container.id = 'toast-container';
      container.className = 'toast-container';
      container.setAttribute('role', 'alert');
      container.setAttribute('aria-live', 'polite');
      document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `
      <span class="toast-message">${Utils.escapeHtml(message)}</span>
      <button class="toast-close" aria-label="Dismiss">&times;</button>`;

    toast.querySelector('.toast-close').addEventListener('click', () => toast.remove());
    container.appendChild(toast);

    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transition = 'opacity 0.3s';
      setTimeout(() => toast.remove(), 300);
    }, CONFIG.TOAST_DURATION_MS);
  },

  confirm(title, message) {
    return new Promise(resolve => {
      const backdrop = document.createElement('div');
      backdrop.className = 'modal-backdrop';
      backdrop.innerHTML = `
        <div class="modal" role="dialog" aria-modal="true">
          <div class="modal-header">${Utils.escapeHtml(title)}</div>
          <div class="modal-body">${Utils.escapeHtml(message)}</div>
          <div class="modal-footer">
            <button class="btn btn-secondary" data-action="cancel">Cancel</button>
            <button class="btn btn-primary" data-action="confirm">Confirm</button>
          </div>
        </div>`;

      backdrop.querySelector('[data-action="cancel"]').addEventListener('click', () => {
        backdrop.remove();
        resolve(false);
      });
      backdrop.querySelector('[data-action="confirm"]').addEventListener('click', () => {
        backdrop.remove();
        resolve(true);
      });
      backdrop.addEventListener('click', e => {
        if (e.target === backdrop) {
          backdrop.remove();
          resolve(false);
        }
      });
      document.body.appendChild(backdrop);
    });
  },

  renderBreadcrumb(items) {
    return `<nav class="breadcrumb" aria-label="Breadcrumb">
      ${items.map((item, i) => {
        const sep = i > 0 ? '<span class="breadcrumb-sep">/</span>' : '';
        if (item.href) {
          return `${sep}<a href="${item.href}">${Utils.escapeHtml(item.label)}</a>`;
        }
        return `${sep}<span aria-current="page">${Utils.escapeHtml(item.label)}</span>`;
      }).join('')}
    </nav>`;
  },
};
