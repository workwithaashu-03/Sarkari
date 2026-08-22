# config/database.py
# Universal Async Database Manager: Dual support for Cloud PostgreSQL (Neon/Supabase) and Local SQLite.

from __future__ import annotations

import os
import re
import json
from typing import Any, AsyncGenerator, Dict, List, Optional, Union
from datetime import datetime, timezone, timedelta
from contextlib import asynccontextmanager

from constants import DB_PATH, DATABASE_URL
from config.logger import logger

IST = timezone(timedelta(hours=5, minutes=30))

# Global connection pool for PostgreSQL
_pg_pool = None


def _is_postgres() -> bool:
    """Returns True if DATABASE_URL is configured for PostgreSQL."""
    return bool(DATABASE_URL and (DATABASE_URL.startswith("postgres://") or DATABASE_URL.startswith("postgresql://")))


def _convert_sqlite_placeholders_to_pg(query: str) -> str:
    """Converts SQLite '?' parameter placeholders to PostgreSQL '$1', '$2', ..."""
    count = 0

    def _replace(match):
        nonlocal count
        count += 1
        return f"${count}"

    # Replace '?' with numbered placeholders
    return re.sub(r'\?', _replace, query)


class PostgresCursorWrapper:
    """Wraps asyncpg query results to mimic sqlite cursor (fetchone, fetchall, rowcount)."""

    def __init__(self, rows: List[Any], rowcount: int = 0):
        self._rows = rows or []
        self._idx = 0
        self.rowcount = rowcount

    async def fetchone(self) -> Optional[Any]:
        if self._rows and self._idx < len(self._rows):
            row = self._rows[self._idx]
            self._idx += 1
            return row
        return None

    async def fetchall(self) -> List[Any]:
        return self._rows


class PostgresConnectionWrapper:
    """Provides a unified async interface over an asyncpg.Connection."""

    def __init__(self, conn: Any):
        self._conn = conn

    async def execute(self, query: str, params: Optional[Union[tuple, list]] = None) -> PostgresCursorWrapper:
        # Strip trailing semicolons from individual statements if present
        cleaned_query = query.strip()
        pg_query = _convert_sqlite_placeholders_to_pg(cleaned_query)
        params_list = list(params) if params is not None else []

        # Determine if query is a SELECT / RETURNING query
        upper_q = pg_query.strip().upper()
        if upper_q.startswith("SELECT") or upper_q.startswith("WITH") or "RETURNING" in upper_q:
            rows = await self._conn.fetch(pg_query, *params_list)
            return PostgresCursorWrapper(rows=rows, rowcount=len(rows))
        else:
            status = await self._conn.execute(pg_query, *params_list)
            # Parse rowcount if available from status (e.g. "UPDATE 2")
            rowcount = 0
            if status:
                parts = status.split()
                if parts and parts[-1].isdigit():
                    rowcount = int(parts[-1])
            return PostgresCursorWrapper(rows=[], rowcount=rowcount)

    async def commit(self) -> None:
        """Asyncpg executes in auto-commit mode outside explicit transactions."""
        pass


@asynccontextmanager
async def get_db_connection() -> AsyncGenerator[Any, None]:
    """
    Unified async context manager:
    - If DATABASE_URL is set (Neon/Supabase/Render Postgres), uses asyncpg pool.
    - If DATABASE_URL is not set, uses local aiosqlite connection.
    """
    if _is_postgres():
        global _pg_pool
        if _pg_pool is None:
            await _init_postgres_pool()

        async with _pg_pool.acquire() as conn:
            yield PostgresConnectionWrapper(conn)
    else:
        import aiosqlite
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            yield db


async def _init_postgres_pool() -> None:
    """Initializes the asyncpg connection pool with cloud SSL support."""
    global _pg_pool
    import asyncpg

    # Clean URL for asyncpg
    dsn = DATABASE_URL
    # Ensure postgresql:// prefix
    if dsn.startswith("postgres://"):
        dsn = dsn.replace("postgres://", "postgresql://", 1)

    logger.info(f"Connecting to Cloud PostgreSQL database...")
    try:
        # Create pool with SSL enabled for Neon / Supabase
        _pg_pool = await asyncpg.create_pool(
            dsn=dsn,
            min_size=1,
            max_size=10,
            command_timeout=60,
            ssl="require" if "neon.tech" in dsn or "supabase" in dsn or "sslmode=require" in dsn else None
        )
        logger.info("✅ Cloud PostgreSQL connection pool successfully initialized.")
    except Exception as e:
        logger.error(f"❌ Failed to connect to PostgreSQL: {e}")
        raise e


async def init_database() -> None:
    """Initializes all database tables (PostgreSQL or SQLite)."""
    if _is_postgres():
        logger.info("Initializing Cloud PostgreSQL tables (Neon / Supabase)...")
        await _init_postgres_schema()
    else:
        logger.info(f"Initializing Local SQLite database at: {DB_PATH}...")
        await _init_sqlite_schema()


async def _init_postgres_schema() -> None:
    """Creates PostgreSQL schema for Neon / Supabase / Cloud Postgres."""
    async with get_db_connection() as db:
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
            )
        """)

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
            )
        """)
        await db.execute("CREATE INDEX IF NOT EXISTS idx_qb_exam ON question_bank(exam_id, subject, topic)")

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
            )
        """)
        await db.execute("CREATE INDEX IF NOT EXISTS idx_exam_user ON exam_sessions(user_id, status)")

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
            )
        """)
        await db.execute("CREATE INDEX IF NOT EXISTS idx_practice_user ON practice_sessions(user_id, status)")

        await db.execute("""
            CREATE TABLE IF NOT EXISTS token_logs (
                id SERIAL PRIMARY KEY,
                session_id TEXT,
                request_id TEXT,
                node_name TEXT NOT NULL,
                model_name TEXT NOT NULL,
                prompt_tokens INTEGER NOT NULL,
                completion_tokens INTEGER NOT NULL,
                total_tokens INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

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
            )
        """)
        await db.execute("CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)")

        await db.execute("""
            CREATE TABLE IF NOT EXISTS password_resets (
                id SERIAL PRIMARY KEY,
                email TEXT NOT NULL,
                otp_code TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                used INTEGER NOT NULL DEFAULT 0,
                failed_attempts INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)
        await db.execute("CREATE INDEX IF NOT EXISTS idx_pwd_resets ON password_resets(email, otp_code)")

        await db.execute("""
            CREATE TABLE IF NOT EXISTS user_xp (
                user_id TEXT PRIMARY KEY,
                total_xp INTEGER NOT NULL DEFAULT 0,
                rank_index INTEGER NOT NULL DEFAULT 0,
                all_time_best_streak INTEGER NOT NULL DEFAULT 0,
                total_rank_climb_sessions INTEGER NOT NULL DEFAULT 0,
                last_session_date TEXT,
                updated_at TEXT NOT NULL
            )
        """)
        await db.execute("CREATE INDEX IF NOT EXISTS idx_user_xp_rank ON user_xp(total_xp DESC)")

        await db.execute("""
            CREATE TABLE IF NOT EXISTS rank_climb_sessions (
                session_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                exam_id TEXT NOT NULL,
                language TEXT DEFAULT 'gu',
                status TEXT NOT NULL,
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
            )
        """)
        await db.execute("CREATE INDEX IF NOT EXISTS idx_rc_user ON rank_climb_sessions(user_id, status)")
        logger.info("✅ Cloud PostgreSQL database schema verified and ready.")


async def _init_sqlite_schema() -> None:
    """Creates SQLite schema for local offline development."""
    import aiosqlite
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA journal_mode=WAL;")
        await db.execute("PRAGMA synchronous=NORMAL;")
        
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

        try:
            await db.execute("ALTER TABLE users ADD COLUMN auth_provider TEXT DEFAULT 'local';")
        except Exception:
            pass
        try:
            await db.execute("ALTER TABLE users ADD COLUMN google_id TEXT;")
        except Exception:
            pass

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

        await db.execute("""
            CREATE TABLE IF NOT EXISTS rank_climb_sessions (
                session_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                exam_id TEXT NOT NULL,
                language TEXT DEFAULT 'gu',
                status TEXT NOT NULL,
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
        logger.info("✅ SQLite database schema verified and ready.")
