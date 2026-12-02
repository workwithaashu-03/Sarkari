# constants.py
# Central configuration and domain constants for the Gujarat Exam Practice Agent.
# All modules import constants from here — no hardcoded values elsewhere.

from __future__ import annotations

import os
from typing import List
from dotenv import load_dotenv

load_dotenv(override=True)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  SERVER & ENVIRONMENT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

PORT: int = int(os.getenv("PORT", 8888))
HOST: str = os.getenv("HOST", "0.0.0.0")

# Debugger Mode toggles (Controls whether verbose/detailed logs print to terminal)
DEBUG_MODE: bool = os.getenv("DEBUG_MODE", "true").lower() == "true"
ENABLE_CONSOLE_LOGS: bool = os.getenv("ENABLE_CONSOLE_LOGS", "true").lower() == "true"
ENABLE_API_REQUEST_LOGS: bool = os.getenv("ENABLE_API_REQUEST_LOGS", "true").lower() == "true"
ENABLE_LLM_DETAILED_LOGS: bool = os.getenv("ENABLE_LLM_DETAILED_LOGS", "true").lower() == "true"
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "DEBUG" if DEBUG_MODE else "INFO")

# Admin Dashboard API Security Key
ADMIN_API_KEY: str = os.getenv("ADMIN_API_KEY", "gujarat_exam_admin_secret_key_2026").strip()

# Google OAuth Client ID for Client-Side Sign-in
GOOGLE_CLIENT_ID: str = os.getenv("GOOGLE_CLIENT_ID", "").strip()

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  LLM CONFIGURATION (Dual Provider: Google Gemini API & GCP Vertex AI)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# Provider selection: 'vertexai' or 'gemini'
LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "").strip().lower()
if not LLM_PROVIDER:
    if os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "").lower() == "true" or os.getenv("GCP_SA_CLIENT_EMAIL"):
        LLM_PROVIDER = "vertexai"
    else:
        LLM_PROVIDER = "gemini"

GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
if GEMINI_API_KEY:
    os.environ["GOOGLE_API_KEY"] = GEMINI_API_KEY

# Models
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
GEMINI_MODEL_ROUTER: str = os.getenv("GEMINI_MODEL_ROUTER", "gemini-3.1-flash-lite")
GEMINI_MODEL_EMBEDDING: str = os.getenv("GEMINI_MODEL_EMBEDDING", "text-embedding-004")

# Temperatures
GEMINI_TEMPERATURE_ROUTER: float = 0.0     # Deterministic routing/planning
GEMINI_TEMPERATURE_GENERATOR: float = 0.35 # Balanced creativity & strict factual adherence
GEMINI_TEMPERATURE_VERIFIER: float = 0.1   # Highly critical verification

# Retry handling
LLM_MAX_RETRIES: int = 3
LLM_RETRY_DELAY: float = 2.0
LLM_RETRY_BACKOFF: float = 2.0

# ── Vertex AI Region Pool & Location ──────────────────────────────────────────
import random as _random
import json as _json
import tempfile as _tempfile

GEMINI_REGIONS: list[str] = [
    "asia-south1",        # Mumbai, India (Lowest latency for Gujarat/India)
    "asia-south2",        # Delhi, India
    "asia-southeast1",    # Singapore
    "asia-east1",         # Taiwan
    "asia-northeast1",    # Tokyo, Japan
    "us-central1",        # Iowa, USA (Highest capacity)
    "us-east4",           # Northern Virginia, USA
    "us-west1",           # Oregon, USA
    "europe-west1",       # Belgium
    "europe-west4",       # Netherlands
    "europe-west9",       # Paris, France
    "me-central1",        # Doha, Middle East
]

GEMINI_LOCATION: str = (
    os.getenv("GEMINI_LOCATION", "").strip()
    or os.getenv("GOOGLE_CLOUD_LOCATION", "").strip()
    or "asia-south1"
)

os.environ["GEMINI_LOCATION"] = GEMINI_LOCATION
os.environ["GOOGLE_CLOUD_LOCATION"] = GEMINI_LOCATION

GOOGLE_CLOUD_PROJECT: str = os.getenv("GOOGLE_CLOUD_PROJECT", os.getenv("GCP_SA_PROJECT_ID", "aiml-ugc"))
os.environ["GOOGLE_CLOUD_PROJECT"] = GOOGLE_CLOUD_PROJECT

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  GCP VERTEX AI — SERVICE ACCOUNT CREDENTIAL BOOTSTRAP
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
if not os.getenv("GOOGLE_APPLICATION_CREDENTIALS"):
    _gcp_private_key = os.getenv("GCP_SA_PRIVATE_KEY", "")
    if _gcp_private_key and "\\n" in _gcp_private_key:
        _gcp_private_key = _gcp_private_key.replace("\\n", "\n")

    _gcp_data = {
        "type":                        os.getenv("GCP_SA_TYPE",                  "service_account"),
        "project_id":                  os.getenv("GCP_SA_PROJECT_ID",            GOOGLE_CLOUD_PROJECT),
        "private_key_id":              os.getenv("GCP_SA_PRIVATE_KEY_ID",        ""),
        "private_key":                 _gcp_private_key,
        "client_email":                os.getenv("GCP_SA_CLIENT_EMAIL",          ""),
        "client_id":                   os.getenv("GCP_SA_CLIENT_ID",             ""),
        "auth_uri":                    os.getenv("GCP_SA_AUTH_URI",              "https://accounts.google.com/o/oauth2/auth"),
        "token_uri":                   os.getenv("GCP_SA_TOKEN_URI",             "https://oauth2.googleapis.com/token"),
        "auth_provider_x509_cert_url": os.getenv("GCP_SA_AUTH_PROVIDER_CERT_URL", "https://www.googleapis.com/oauth2/v1/certs"),
        "client_x509_cert_url":        os.getenv("GCP_SA_CLIENT_CERT_URL",       ""),
        "universe_domain":             os.getenv("GCP_SA_UNIVERSE_DOMAIN",       "googleapis.com"),
    }

    if _gcp_data["private_key"] and _gcp_data["client_email"]:
        try:
            _tmp = _tempfile.NamedTemporaryFile(
                mode="w", suffix=".json", delete=False, encoding="utf-8"
            )
            _json.dump(_gcp_data, _tmp)
            _tmp.close()
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = _tmp.name
            os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "true"
        except Exception as _e:
            print(f"[GCP] ❌ ERROR: Failed to write GCP credentials temp file: {_e}")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  DATABASE & STORAGE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DB_PATH: str = os.getenv("DB_PATH", "exam_agent.db")
DATABASE_URL: str = os.getenv("DATABASE_URL", "").strip()

# Vector Store (Qdrant)
QDRANT_URL: str = os.getenv("QDRANT_URL", "")
QDRANT_API_KEY: str = os.getenv("QDRANT_API_KEY", "")
QDRANT_COLLECTION: str = os.getenv("QDRANT_COLLECTION", "gujarat_exams_pyq")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  EXAM IDS & BLUEPRINTS (General + Gujarat Nursing Tracks)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# General Administration & Police Exams
EXAM_GPSC_CLASS_1_2: str = "gpsc_class_1_2"
EXAM_GSSSB_CCE: str = "gsssb_cce_group_ab"
EXAM_GPSSB_TALATI: str = "gpssb_talati"
EXAM_POLICE_CONSTABLE: str = "gujarat_police_lrd"
EXAM_TET_TAT: str = "tat_tet"

# Specialized Gujarat State Nursing & Healthcare Recruitment Exams
EXAM_GSSSB_STAFF_NURSE: str = "gsssb_staff_nurse"
EXAM_PHC_STAFF_NURSE: str = "phc_staff_nurse_gujarat"
EXAM_GMERS_STAFF_NURSE: str = "gmers_staff_nurse"
EXAM_CIVIL_HOSPITAL_STAFF_NURSE: str = "civil_hospital_staff_nurse_gujarat"
EXAM_NUHM_URBAN_HEALTH: str = "nuhm_urban_health_gujarat"
EXAM_GPSSB_FHW: str = "gpssb_fhw_anm"
EXAM_MUNICIPAL_STAFF_NURSE: str = "amc_smc_staff_nurse"
EXAM_GPSC_NURSING_TUTOR: str = "gpsc_nursing_tutor"
EXAM_NHM_GUJARAT_CHO: str = "nhm_gujarat_cho"

# Gujarat Higher Education / PG Nursing Entrance Exams
EXAM_GUJARAT_MSC_NURSING: str = "gujarat_msc_nursing"

# Central / All-India Nursing Exams (Open to Gujarat Candidates)
EXAM_AIIMS_NORCET: str = "aiims_norcet"
EXAM_RRB_STAFF_NURSE: str = "rrb_staff_nurse"
EXAM_ESIC_NURSING_OFFICER: str = "esic_nursing_officer"

SUPPORTED_EXAMS: List[str] = [
    EXAM_GPSC_CLASS_1_2,
    EXAM_GSSSB_CCE,
    EXAM_GPSSB_TALATI,
    EXAM_POLICE_CONSTABLE,
    EXAM_TET_TAT,
    EXAM_GSSSB_STAFF_NURSE,
    EXAM_PHC_STAFF_NURSE,
    EXAM_GMERS_STAFF_NURSE,
    EXAM_CIVIL_HOSPITAL_STAFF_NURSE,
    EXAM_NUHM_URBAN_HEALTH,
    EXAM_GPSSB_FHW,
    EXAM_MUNICIPAL_STAFF_NURSE,
    EXAM_GPSC_NURSING_TUTOR,
    EXAM_NHM_GUJARAT_CHO,
    EXAM_GUJARAT_MSC_NURSING,
    EXAM_AIIMS_NORCET,
    EXAM_RRB_STAFF_NURSE,
    EXAM_ESIC_NURSING_OFFICER,
]

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  DELIVERY MODES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

MODE_SIMULATION: str = "simulation" # Full exam simulation: timer, batch submit, full report card
MODE_PRACTICE: str = "practice"     # Drill mode: instant per-question feedback with explanation

VALID_DELIVERY_MODES: List[str] = [
    MODE_SIMULATION,
    MODE_PRACTICE,
]

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  DIFFICULTY & LANGUAGES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DIFFICULTY_EASY: str = "easy"
DIFFICULTY_MEDIUM: str = "medium"
DIFFICULTY_HARD: str = "hard"

SUPPORTED_DIFFICULTIES: List[str] = [
    DIFFICULTY_EASY,
    DIFFICULTY_MEDIUM,
    DIFFICULTY_HARD,
]

LANG_GUJARATI: str = "gu"
LANG_HINDI: str = "hi"
LANG_ENGLISH: str = "en"

SUPPORTED_LANGUAGES: List[str] = [
    LANG_GUJARATI,
    LANG_HINDI,
    LANG_ENGLISH,
]

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  GENERATION CHUNKING CONFIGURATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DEFAULT_CHUNK_SIZE: int = 5      # 5 questions per chunk worker (optimal for fast streaming)
MAX_QUESTIONS_PER_CHUNK: int = 10
MAX_TOTAL_QUESTIONS: int = 300
DEFAULT_TIME_PER_QUESTION_SEC: int = 60 # Standard 1 min per question default
