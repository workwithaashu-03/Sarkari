# config/token_tracker.py
# Token usage tracking and cost/diagnostics recording for LLM calls.

from __future__ import annotations

import json
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional
import aiosqlite

from config.logger import logger
from config.database import get_db_connection

IST = timezone(timedelta(hours=5, minutes=30))

def extract_token_counts(response: Any, prompt_text: str = "", completion_text: str = "") -> Dict[str, int]:
    """
    Safely and comprehensively extracts token usage from LangChain / Google GenAI / Vertex AI responses.
    Falls back to accurate character-based token estimation if the API metadata is unavailable.
    """
    token_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
    
    if not response:
        return token_usage

    usage = None
    # 1. Direct usage_metadata attribute on AIMessage
    if hasattr(response, "usage_metadata") and response.usage_metadata:
        usage = response.usage_metadata
    # 2. Response metadata dict (Google GenAI / Vertex AI standard)
    elif hasattr(response, "response_metadata") and isinstance(response.response_metadata, dict):
        usage = (
            response.response_metadata.get("usage_metadata")
            or response.response_metadata.get("token_usage")
            or response.response_metadata.get("usage")
        )
    # 3. Additional kwargs
    elif hasattr(response, "additional_kwargs") and isinstance(response.additional_kwargs, dict):
        usage = (
            response.additional_kwargs.get("usage_metadata")
            or response.additional_kwargs.get("usage")
            or response.additional_kwargs.get("token_usage")
        )

    # Extract from dict or object
    if isinstance(usage, dict):
        token_usage["prompt_tokens"] = (
            usage.get("prompt_tokens")
            or usage.get("prompt_token_count")
            or usage.get("input_tokens")
            or usage.get("input_token_count")
            or 0
        )
        token_usage["completion_tokens"] = (
            usage.get("completion_tokens")
            or usage.get("candidates_token_count")
            or usage.get("output_tokens")
            or usage.get("output_token_count")
            or 0
        )
        token_usage["total_tokens"] = (
            usage.get("total_tokens")
            or usage.get("total_token_count")
            or (token_usage["prompt_tokens"] + token_usage["completion_tokens"])
        )
    elif usage and hasattr(usage, "__dict__"):
        u_dict = getattr(usage, "__dict__", {})
        token_usage["prompt_tokens"] = getattr(usage, "input_tokens", 0) or getattr(usage, "prompt_token_count", 0) or u_dict.get("prompt_token_count", 0)
        token_usage["completion_tokens"] = getattr(usage, "output_tokens", 0) or getattr(usage, "candidates_token_count", 0) or u_dict.get("candidates_token_count", 0)
        token_usage["total_tokens"] = getattr(usage, "total_tokens", 0) or (token_usage["prompt_tokens"] + token_usage["completion_tokens"])

    # If API token counts are 0, estimate from prompt and completion text (~4 chars per token)
    if token_usage["total_tokens"] <= 0:
        if hasattr(response, "content") and response.content:
            completion_text = str(response.content)
        p_len = len(prompt_text) if prompt_text else 800
        c_len = len(completion_text) if completion_text else 600
        token_usage["prompt_tokens"] = max(1, p_len // 4)
        token_usage["completion_tokens"] = max(1, c_len // 4)
        token_usage["total_tokens"] = token_usage["prompt_tokens"] + token_usage["completion_tokens"]

    return token_usage

async def record_token_usage(
    node_name: str,
    model_name: str,
    prompt_tokens: int,
    completion_tokens: int,
    session_id: Optional[str] = None,
    request_id: Optional[str] = None
) -> None:
    """Persists token usage to SQLite token_logs."""
    total_tokens = prompt_tokens + completion_tokens
    if total_tokens <= 0:
        return

    # Normalize session_id & request_id so they can be queried by either
    effective_session_id = session_id or request_id
    effective_request_id = request_id or session_id

    now_iso = datetime.now(IST).isoformat()
    try:
        async with get_db_connection() as db:
            await db.execute("""
                INSERT INTO token_logs (session_id, request_id, node_name, model_name, prompt_tokens, completion_tokens, total_tokens, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (effective_session_id, effective_request_id, node_name, model_name, prompt_tokens, completion_tokens, total_tokens, now_iso))
            await db.commit()
    except Exception as e:
        logger.error(f"Failed to record token usage: {e}")

async def get_token_summary(session_id: Optional[str] = None) -> Dict[str, Any]:
    """Retrieves aggregated token metrics."""
    query = """
        SELECT 
            node_name,
            model_name,
            SUM(prompt_tokens) as total_prompt_tokens,
            SUM(completion_tokens) as total_completion_tokens,
            SUM(total_tokens) as total_tokens,
            COUNT(*) as call_count
        FROM token_logs
    """
    params = []
    if session_id:
        query += " WHERE session_id = ? OR request_id = ?"
        params.extend([session_id, session_id])
    query += " GROUP BY node_name, model_name"

    async with get_db_connection() as db:
        cursor = await db.execute(query, tuple(params))
        rows = await cursor.fetchall()
        
        breakdown = []
        grand_total = 0
        for r in rows:
            breakdown.append({
                "node_name": r["node_name"],
                "model_name": r["model_name"],
                "prompt_tokens": r["total_prompt_tokens"] or 0,
                "completion_tokens": r["total_completion_tokens"] or 0,
                "total_tokens": r["total_tokens"] or 0,
                "call_count": r["call_count"] or 0
            })
            grand_total += (r["total_tokens"] or 0)

        return {
            "session_id": session_id,
            "grand_total_tokens": grand_total,
            "breakdown": breakdown
        }
