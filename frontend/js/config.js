/**
 * Application configuration
 */
const CONFIG = {
  API_BASE_URL: localStorage.getItem('gepa_api_url') || (window.location.port === '3000' ? 'http://localhost:8888' : window.location.origin),
  GOOGLE_CLIENT_ID: localStorage.getItem('gepa_google_client_id') || '326873898554-bor6qutmc9pnvtf1onctprjmmub749v3.apps.googleusercontent.com',
  APP_NAME: 'SarkariAI',
  APP_VERSION: '1.0.0',
  DEFAULT_LANGUAGE: 'gu',
  DEFAULT_DIFFICULTY: 'medium',
  AUTO_SAVE_DELAY_MS: 500,
  TOAST_DURATION_MS: 4000,
  LANGUAGES: [
    { value: 'gu', label: 'ગુજરાતી (Gujarati)' },
    { value: 'en', label: 'English' },
    { value: 'hi', label: 'हिंदी (Hindi)' },
  ],
  DIFFICULTIES: [
    { value: 'easy', label: 'Easy' },
    { value: 'medium', label: 'Medium' },
    { value: 'hard', label: 'Hard' },
  ],
  QUESTION_COUNTS: [
    { value: 5, label: '5 Questions (Quick Test)' },
    { value: 10, label: '10 Questions' },
    { value: 20, label: '20 Questions' },
    { value: 50, label: '50 Questions' },
    { value: null, label: 'Full Paper (Official)' },
  ],
  PRACTICE_COUNTS: [
    { value: 5, label: '5 Questions' },
    { value: 10, label: '10 Questions' },
    { value: 20, label: '20 Questions' },
    { value: 50, label: '50 Questions (Deep Drill)' },
  ],
};

function setApiBaseUrl(url) {
  CONFIG.API_BASE_URL = url.replace(/\/$/, '');
  localStorage.setItem('gepa_api_url', CONFIG.API_BASE_URL);
}
