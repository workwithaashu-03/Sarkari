# config/logger.py
# Comprehensive structured and console logging module for Gujarat Exam Practice Agent.

from __future__ import annotations

import os
import sys
import json
import logging
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, Optional, List

from constants import (
    DEBUG_MODE,
    ENABLE_CONSOLE_LOGS,
    ENABLE_API_REQUEST_LOGS,
    ENABLE_LLM_DETAILED_LOGS,
)

IST = timezone(timedelta(hours=5, minutes=30))

class JSONFormatter(logging.Formatter):
    """Formats log records as structured JSON."""
    def format(self, record: logging.LogRecord) -> str:
        log_entry: Dict[str, Any] = {
            "timestamp": datetime.now(IST).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if hasattr(record, "request_id"):
            log_entry["request_id"] = record.request_id
        if hasattr(record, "extra_data") and record.extra_data:
            log_entry["extra"] = record.extra_data
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_entry, ensure_ascii=False)

def setup_logger(name: str = "exam_agent") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JSONFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.DEBUG if DEBUG_MODE else logging.INFO)
    return logger

logger = setup_logger("exam_agent")

def log_event(
    level: str,
    message: str,
    request_id: Optional[str] = None,
    extra: Optional[Dict[str, Any]] = None
) -> None:
    """Helper to log structured events."""
    extra_dict = {"request_id": request_id, "extra_data": extra or {}}
    lvl = getattr(logging, level.upper(), logging.INFO)
    logger.log(lvl, message, extra=extra_dict)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  DETAILED CONSOLE LOGGERS (Triggered when DEBUG_MODE is ON)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def log_api_call(
    method: str,
    path: str,
    status_code: int,
    duration_ms: float,
    client_ip: str = "127.0.0.1",
    payload_summary: Optional[str] = None
) -> None:
    """Logs incoming/outgoing HTTP API requests in formatted console style."""
    if not (DEBUG_MODE and ENABLE_API_REQUEST_LOGS):
        return

    status_icon = "🟢" if status_code < 400 else "🔴"
    timestamp = datetime.now(IST).strftime("%H:%M:%S.%f")[:-3]
    
    print("\n" + "─" * 70)
    print(f"📡 [{timestamp}] API {status_icon} {method} {path} -> {status_code} ({duration_ms:.1f}ms) | IP: {client_ip}")
    if payload_summary:
        print(f"   Payload: {payload_summary}")
    print("─" * 70)

def log_llm_call_start(
    node_name: str,
    model_name: str,
    task_desc: str,
    temperature: float = 0.35
) -> None:
    """Logs start of an LLM generation call."""
    if not (DEBUG_MODE and ENABLE_LLM_DETAILED_LOGS):
        return

    timestamp = datetime.now(IST).strftime("%H:%M:%S.%f")[:-3]
    print(f"\n🤖 [{timestamp}] ── LLM CALL START: [{node_name}] ────────────────────────")
    print(f"   Model: {model_name} | Temp: {temperature}")
    print(f"   Task:  {task_desc}")

def log_llm_call_end(
    node_name: str,
    model_name: str,
    prompt_tokens: int,
    completion_tokens: int,
    duration_sec: float,
    status: str = "SUCCESS",
    error_msg: Optional[str] = None
) -> None:
    """Logs completion and token counts of an LLM generation call."""
    if not (DEBUG_MODE and ENABLE_LLM_DETAILED_LOGS):
        return

    total_tokens = prompt_tokens + completion_tokens
    timestamp = datetime.now(IST).strftime("%H:%M:%S.%f")[:-3]

    print(f"🎯 [{timestamp}] ── LLM CALL RESULT: [{node_name}] ───────────────────────")
    print(f"   Status: {status} | Duration: {duration_sec:.2f}s | Model: {model_name}")
    print(f"   📊 Token Counts: Prompt={prompt_tokens:,} | Completion={completion_tokens:,} | TOTAL={total_tokens:,}")
    if error_msg:
        print(f"   ⚠️ Warning/Error: {error_msg}")
    print("─" * 60)

def log_session_token_summary(
    session_id: str,
    session_type: str,
    model_name: str,
    grand_total_tokens: int,
    prompt_tokens: int,
    completion_tokens: int,
    call_count: int = 1
) -> None:
    """Prints grand summary box after session submission or conclusion."""
    if not (DEBUG_MODE and ENABLE_CONSOLE_LOGS):
        return

    timestamp = datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")
    box_width = 68

    print("\n" + "╔" + "═" * box_width + "╗")
    title = f" 📊 {session_type.upper()} SESSION SUMMARY: {session_id} "
    print(f"║{title.center(box_width)}║")
    print("╠" + "═" * box_width + "╣")
    print(f"║  📅 Timestamp:         {timestamp:<44}║")
    print(f"║  🤖 Model(s) Used:     {model_name:<44}║")
    print(f"║  🔢 Total LLM Calls:   {call_count:<44}║")
    print("╟" + "─" * box_width + "╢")
    print(f"║  📥 Prompt Tokens:     {prompt_tokens:<44,}║")
    print(f"║  📤 Completion Tokens: {completion_tokens:<44,}║")
    print(f"║  🎯 GRAND TOTAL TOKENS:{grand_total_tokens:<44,}║")
    print("╚" + "═" * box_width + "╝\n")
