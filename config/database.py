# config/database.py
# Async SQLite Database initialization and connection manager for the Exam Practice Agent.

from __future__ import annotations

import os
import json
import aiosqlite
from typing import Any, AsyncGenerator, Dict, List, Optional
from datetime import datetime, timezone, timedelta
from contextlib import asynccontextmanager

from constants import DB_PATH
from config.logger import logger

IST = timezone(timedelta(hours=5, minutes=30))

@asynccontextmanager
async def get_db_connection() -> AsyncGenerator[aiosqlite.Connection, None]:
    """Async context manager returning an active SQLite connection with row factory enabled."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        yield db

async def init_database() -> None:
    """Initializes SQLite tables if they do not exist."""
    async with get_db_connection() as db:
        await db.execute("PRAGMA journal_mode=WAL;")
        await db.execute("PRAGMA synchronous=NORMAL;")
        
        # 1. Exam Blueprints Table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS exam_blueprints (
                exam_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                conducting_body TEXT NOT NULL,
                version TEXT NOT NULL,
                total_questions INTEGER NOT NULL,
                total_marks REAL NOT NULL,
                duration_minutes INTEGER NOT NULL,
                negative_marking REAL NOT NULL,
                supported_languages TEXT NOT NULL,
                blueprint_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
        """)

        # 2. Question Bank Table (Persisted generated questions)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS question_bank (
                id TEXT PRIMARY KEY,
                exam_id TEXT NOT NULL,
                subject TEXT NOT NULL,
                topic TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                language TEXT NOT NULL,
                marks REAL NOT NULL,
                negative_marks REAL NOT NULL,
                question_text TEXT NOT NULL,
                options_json TEXT NOT NULL,
                correct_option_id TEXT NOT NULL,
                explanation TEXT NOT NULL,
                bloom_taxonomy_level TEXT,
                created_at TEXT NOT NULL
            );
        """)
        await db.execute("CREATE INDEX IF NOT EXISTS idx_qb_exam ON question_bank(exam_id, subject, topic);")

        # 3. Exam Simulation Sessions Table (Batch Mode)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS exam_sessions (
                session_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                exam_id TEXT NOT NULL,
                mode TEXT NOT NULL,
                language TEXT NOT NULL,
                status TEXT NOT NULL,
                total_questions INTEGER NOT NULL,
                total_marks REAL NOT NULL,
                time_limit_seconds INTEGER NOT NULL,
                started_at TEXT NOT NULL,
                submitted_at TEXT,
                duration_seconds INTEGER,
                questions_json TEXT NOT NULL,
                answers_json TEXT NOT NULL,
                score_summary_json TEXT
            );
        """)
        await db.execute("CREATE INDEX IF NOT EXISTS idx_exam_user ON exam_sessions(user_id, status);")

        # 4. Practice Drill Sessions Table (Immediate Mode)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS practice_sessions (
                session_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                exam_id TEXT NOT NULL,
                subject TEXT NOT NULL,
                topic TEXT,
                difficulty TEXT NOT NULL,
                language TEXT NOT NULL,
                status TEXT NOT NULL,
                current_index INTEGER NOT NULL DEFAULT 0,
                total_questions INTEGER NOT NULL,
                correct_count INTEGER NOT NULL DEFAULT 0,
                wrong_count INTEGER NOT NULL DEFAULT 0,
                unattempted_count INTEGER NOT NULL DEFAULT 0,
                current_score REAL NOT NULL DEFAULT 0.0,
                streak INTEGER NOT NULL DEFAULT 0,
                max_streak INTEGER NOT NULL DEFAULT 0,
                questions_json TEXT NOT NULL,
                answers_history_json TEXT NOT NULL,
                started_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
        """)
        await db.execute("CREATE INDEX IF NOT EXISTS idx_practice_user ON practice_sessions(user_id, status);")

        # 5. Token Consumption Logs
        await db.execute("""
            CREATE TABLE IF NOT EXISTS token_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                request_id TEXT,
                node_name TEXT NOT NULL,
                model_name TEXT NOT NULL,
                prompt_tokens INTEGER NOT NULL,
                completion_tokens INTEGER NOT NULL,
                total_tokens INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );
        """)

        # 6. Registered Candidates / Users Table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                target_exam TEXT,
                preferred_language TEXT DEFAULT 'gu',
                auth_provider TEXT DEFAULT 'local',
                google_id TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
        """)
        await db.execute("CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);")

        # Safely ensure auth_provider and google_id columns exist if table was already created
        try:
            await db.execute("ALTER TABLE users ADD COLUMN auth_provider TEXT DEFAULT 'local';")
        except Exception:
            pass
        try:
            await db.execute("ALTER TABLE users ADD COLUMN google_id TEXT;")
        except Exception:
            pass

        # 7. Password Reset & OTPs Table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS password_resets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL,
                otp_code TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                used INTEGER NOT NULL DEFAULT 0,
                failed_attempts INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );
        """)
        await db.execute("CREATE INDEX IF NOT EXISTS idx_pwd_resets ON password_resets(email, otp_code);")
        
        try:
            await db.execute("ALTER TABLE password_resets ADD COLUMN failed_attempts INTEGER DEFAULT 0;")
        except Exception:
            pass

        # 8. User XP & Gamification Rank Ladder Table (Feature: Sarkari Safar Rank Climb)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS user_xp (
                user_id TEXT PRIMARY KEY,
                total_xp INTEGER NOT NULL DEFAULT 0,
                rank_index INTEGER NOT NULL DEFAULT 0,
                all_time_best_streak INTEGER NOT NULL DEFAULT 0,
                total_rank_climb_sessions INTEGER NOT NULL DEFAULT 0,
                last_session_date TEXT,
                updated_at TEXT NOT NULL
            );
        """)
        await db.execute("CREATE INDEX IF NOT EXISTS idx_user_xp_rank ON user_xp(total_xp DESC);")

        # 9. Rank Climb Game Sessions Table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS rank_climb_sessions (
                session_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                exam_id TEXT NOT NULL,
                language TEXT DEFAULT 'gu',
                status TEXT NOT NULL,                  -- 'in_progress', 'completed'
                current_index INTEGER NOT NULL DEFAULT 0,
                total_questions INTEGER NOT NULL DEFAULT 10,
                questions_json TEXT NOT NULL,
                answers_history_json TEXT NOT NULL DEFAULT '[]',
                xp_gained INTEGER NOT NULL DEFAULT 0,
                xp_penalty INTEGER NOT NULL DEFAULT 0,
                correct_count INTEGER NOT NULL DEFAULT 0,
                wrong_count INTEGER NOT NULL DEFAULT 0,
                streak INTEGER NOT NULL DEFAULT 0,
                max_streak INTEGER NOT NULL DEFAULT 0,
                started_at TEXT NOT NULL,
                completed_at TEXT
            );
        """)
        await db.execute("CREATE INDEX IF NOT EXISTS idx_rc_user ON rank_climb_sessions(user_id, status);")

        await db.commit()
        logger.info("Database schema initialized and verified successfully.")
