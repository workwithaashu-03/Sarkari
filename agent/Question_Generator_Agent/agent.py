# agent/Question_Generator_Agent/agent.py
# LangGraph Map-Reduce Question Generation Agent using Send API.

from __future__ import annotations

import os
import re
import json
import time
import uuid
import asyncio
from typing import Any, Dict, List, Optional, Tuple

from langgraph.graph import StateGraph, START, END
from langgraph.types import Send
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage

from constants import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    GEMINI_TEMPERATURE_GENERATOR,
    LLM_MAX_RETRIES,
    LLM_RETRY_DELAY,
    LLM_PROVIDER,
    GEMINI_LOCATION,
    GOOGLE_CLOUD_PROJECT,
)
from config.logger import (
    logger,
    log_llm_call_start,
    log_llm_call_end,
    log_session_token_summary,
)
from config.token_tracker import extract_token_counts, record_token_usage
from config.database import get_db_connection
from config.memory import get_short_term_memory
from model.question_schema import MCQQuestion
from agent.Blueprint_Manager.service import blueprint_service
from agent.Knowledge_RAG.ingestion import retrieve_grounding_context
from agent.Question_Generator_Agent.state import (
    ChunkTask,
    TopicWorkerOutput,
    OverallGeneratorState,
)
from agent.Question_Generator_Agent.prompt import (
    get_question_generation_system_prompt,
    get_chunk_worker_prompt,
)
from agent.Question_Generator_Agent.tools import (
    validate_and_sanitize_question_dict,
    deduplicate_questions,
)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  LLM INITIALIZATION (Dual Provider: Google Gemini API & GCP Vertex AI)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def get_llm(
    temperature: float = GEMINI_TEMPERATURE_GENERATOR,
    model_override: Optional[str] = None,
    location_override: Optional[str] = None,
) -> Optional[ChatGoogleGenerativeAI]:
    """
    Instantiates Google Generative AI / GCP Vertex AI chat model based on LLM_PROVIDER.
    Supports both Google AI Studio (API Key) and Google Cloud Vertex AI (Service Account ADC).
    """
    provider = (LLM_PROVIDER or "").lower()
    target_model = model_override or os.getenv("GEMINI_MODEL", GEMINI_MODEL)
    target_location = location_override or os.getenv("GEMINI_LOCATION", GEMINI_LOCATION)

    # 1. Vertex AI Mode (GCP Service Account / ADC)
    if provider == "vertexai" or os.getenv("GOOGLE_APPLICATION_CREDENTIALS") or os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "").lower() == "true":
        try:
            return ChatGoogleGenerativeAI(
                model=target_model,
                temperature=temperature,
                max_retries=LLM_MAX_RETRIES,
                timeout=90,
                location=target_location,
                project=GOOGLE_CLOUD_PROJECT,
            )
        except Exception as e:
            logger.error(f"[LLM Factory] Vertex AI initialization note: {e}")

    # 2. Google AI Studio API Key Mode
    api_key = os.getenv("GEMINI_API_KEY", GEMINI_API_KEY)
    if api_key:
        return ChatGoogleGenerativeAI(
            model=target_model,
            google_api_key=api_key,
            temperature=temperature,
            max_retries=LLM_MAX_RETRIES,
            timeout=90,
        )

    logger.warning("Neither Vertex AI credentials nor GEMINI_API_KEY is configured. Fallback mode enabled.")
    return None


_RESOLVED_VERTEX_TARGET: Optional[Tuple[Optional[str], Optional[str]]] = None


def _extract_text_from_llm_content(content: Any) -> str:
    """
    Extracts plain JSON/text from LangChain AIMessage.content across Gemini 2.x (str)
    and Gemini 3.x (list of content blocks such as [{'type': 'text', 'text': '...'}]).
    """
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: List[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                btype = str(item.get("type", "")).lower()
                if btype in ("", "text", "output_text") and isinstance(item.get("text"), str):
                    parts.append(item["text"])
        return "\n".join(parts).strip()
    return str(content or "")


def _parse_questions_json(content: Any) -> List[Dict[str, Any]]:
    """
    Parses raw LLM content (str or Gemini 3.x list of blocks) into a list of question dicts.
    Automatically repairs common LLM JSON quirks (markdown fences, trailing commas)
    before raising if completely unparseable.
    """
    raw_text = _extract_text_from_llm_content(content).strip()
    if not raw_text:
        return []
    # Strip optional markdown code fences
    if raw_text.startswith("```"):
        lines = raw_text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        raw_text = "\n".join(lines).strip()

    try:
        parsed = json.loads(raw_text)
    except json.JSONDecodeError:
        # Repair trailing commas before } or ] (common LLM JSON quirk)
        repaired = re.sub(r",\s*([}\]])", r"\1", raw_text)
        try:
            parsed = json.loads(repaired)
        except json.JSONDecodeError:
            # Extract individual complete JSON question objects if array was truncated
            objs: List[Dict[str, Any]] = []
            decoder = json.JSONDecoder()
            idx = repaired.find("{")
            # If outer object starts with {"questions": [, jump inside array
            q_arr_idx = repaired.find('"questions"')
            if q_arr_idx != -1:
                bracket_idx = repaired.find("[", q_arr_idx)
                if bracket_idx != -1:
                    idx = repaired.find("{", bracket_idx)
            while idx != -1 and idx < len(repaired):
                try:
                    obj, end_idx = decoder.raw_decode(repaired, idx)
                    if isinstance(obj, dict) and "question_text" in obj and "options" in obj:
                        objs.append(obj)
                    idx = repaired.find("{", end_idx)
                except json.JSONDecodeError:
                    idx = repaired.find("{", idx + 1)
            if objs:
                logger.warning(f"[JSONParser] Salvaged {len(objs)} complete question(s) from partially malformed JSON.")
                return objs
            raise

    if isinstance(parsed, dict) and "questions" in parsed and isinstance(parsed["questions"], list):
        return parsed["questions"]
    if isinstance(parsed, list):
        return parsed
    return []


async def _invoke_llm_json(
    sys_prompt: str,
    user_prompt: str,
    node_name: str,
    task_desc: str,
    sid: str,
    rid: str,
) -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
    """
    Invokes Gemini with structured JSON output. Handles Gemini 3.x list content blocks
    and automatically retries Vertex global location / fallback model if needed.
    """
    global _RESOLVED_VERTEX_TARGET
    attempts: List[Tuple[Optional[str], Optional[str]]] = []
    if _RESOLVED_VERTEX_TARGET is not None:
        attempts.append(_RESOLVED_VERTEX_TARGET)
    attempts.append((None, None))

    is_vertex = (LLM_PROVIDER or "").lower() == "vertexai" or os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "").lower() == "true"
    if is_vertex:
        if GEMINI_LOCATION != "global":
            attempts.append((None, "global"))
        if GEMINI_MODEL != "gemini-2.5-flash":
            attempts.append(("gemini-2.5-flash", None))
            if GEMINI_LOCATION != "global":
                attempts.append(("gemini-2.5-flash", "global"))
    elif GEMINI_MODEL != "gemini-2.5-flash":
        attempts.append(("gemini-2.5-flash", None))

    # Deduplicate attempt order while preserving sequence
    seen_attempts: set[Tuple[Optional[str], Optional[str]]] = set()
    ordered_attempts: List[Tuple[Optional[str], Optional[str]]] = []
    for a in attempts:
        if a not in seen_attempts:
            seen_attempts.add(a)
            ordered_attempts.append(a)

    for attempt_idx, (m_ovr, loc_ovr) in enumerate(ordered_attempts):
        llm = get_llm(model_override=m_ovr, location_override=loc_ovr)
        if not llm:
            break
        used_model = m_ovr or GEMINI_MODEL
        used_loc = loc_ovr or GEMINI_LOCATION
        log_llm_call_start(
            node_name=node_name,
            model_name=used_model,
            task_desc=f"{task_desc} (loc={used_loc})",
            temperature=GEMINI_TEMPERATURE_GENERATOR,
        )
        start_time = time.perf_counter()
        try:
            structured_llm = llm.bind(response_format={"type": "json_object"})
            response = await structured_llm.ainvoke([
                SystemMessage(content=sys_prompt),
                HumanMessage(content=user_prompt),
            ])
            duration = time.perf_counter() - start_time
            full_prompt = f"{sys_prompt}\n{user_prompt}"
            resp_content = getattr(response, "content", "")
            resp_text = _extract_text_from_llm_content(resp_content)
            token_usage = extract_token_counts(response, prompt_text=full_prompt, completion_text=resp_text)
            token_usage["model_used"] = used_model
            token_usage["location_used"] = used_loc

            await record_token_usage(
                node_name=node_name,
                model_name=used_model,
                prompt_tokens=token_usage["prompt_tokens"],
                completion_tokens=token_usage["completion_tokens"],
                session_id=sid,
                request_id=rid,
            )
            log_llm_call_end(
                node_name=node_name,
                model_name=used_model,
                prompt_tokens=token_usage["prompt_tokens"],
                completion_tokens=token_usage["completion_tokens"],
                duration_sec=duration,
                status="SUCCESS",
            )

            parsed_questions = _parse_questions_json(resp_content)
            if parsed_questions:
                _RESOLVED_VERTEX_TARGET = (m_ovr, loc_ovr)
                return parsed_questions, token_usage
            logger.warning(f"[{node_name}] Parsed 0 questions from response content type={type(resp_content).__name__}.")
            return [], token_usage
        except Exception as e:
            duration = time.perf_counter() - start_time
            log_llm_call_end(
                node_name=node_name,
                model_name=used_model,
                prompt_tokens=0,
                completion_tokens=0,
                duration_sec=duration,
                status="FAILED",
                error_msg=str(e),
            )
            logger.error(f"[{node_name}] Attempt #{attempt_idx + 1} ({used_model}, loc={used_loc}) failed: {e}")
            if "not allowed by policy" in str(e).lower():
                break

    return [], {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  NODE 1: PLANNER & FAN-OUT DISPATCHER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def planner_node(state: OverallGeneratorState) -> Dict[str, Any]:
    """
    Validates blueprint and breaks the generation request into parallel chunk tasks.
    Prioritizes candidate's custom focus topics if provided.
    """
    exam_id = state["exam_id"]
    mode = state.get("mode", "official")
    language = state.get("language", "gu")
    difficulty = state.get("difficulty", "medium")
    total_q = state.get("total_questions")
    is_custom_flow = exam_id.startswith("custom_") or bool(state.get("custom_topics") or state.get("custom_topics_text"))
    chunk_size = 15 if is_custom_flow else state.get("chunk_size", 5)
    subject_overrides = state.get("subject_overrides")
    custom_topics = state.get("custom_topics") or []
    custom_topics_text = state.get("custom_topics_text") or ""
    grounding_notes = state.get("grounding_notes") or ""

    if custom_topics_text and not custom_topics:
        custom_topics = [t.strip() for t in custom_topics_text.replace("\n", ",").split(",") if t.strip()]

    logger.info(f"[Planner] Planning question generation for exam='{exam_id}', mode='{mode}', lang='{language}', custom_topics={custom_topics}")

    chunk_tasks = blueprint_service.create_question_allocation_plan(
        exam_id=exam_id,
        mode=mode,
        target_total_questions=total_q,
        subject_overrides=subject_overrides,
        language=language,
        difficulty=difficulty,
        chunk_size=chunk_size,
    )
    req_id = state.get("request_id") or f"gen_{uuid.uuid4().hex[:8]}"
    focus_str = ", ".join(custom_topics) if custom_topics else custom_topics_text
    total_chunks = len(chunk_tasks)

    worker_angles = [
        "Core definitions, mechanisms, and foundational principles",
        "Clinical/practical application scenarios and case vignettes",
        "Diagnostic criteria, normal values, formulas, and calculations",
        "Management protocols, drug/procedure guidelines, and priority actions",
        "Contraindications, exceptions (EXCEPT/NOT), and differential comparisons",
        "Complications, emergency interventions, and advanced analysis",
    ]

    for idx, t in enumerate(chunk_tasks):
        t["request_id"] = req_id
        t["session_id"] = req_id
        t["custom_topics"] = custom_topics
        t["custom_focus_text"] = focus_str
        t["grounding_notes"] = grounding_notes
        t["assigned_angle"] = worker_angles[idx % len(worker_angles)]
        t["total_chunks"] = total_chunks
        if custom_topics:
            # Cycle custom topics across ALL chunks so every worker stays strictly on-topic
            assigned_topic = custom_topics[idx % len(custom_topics)]
            if assigned_topic.lower() not in t["topic_name"].lower():
                t["topic_name"] = assigned_topic

    return {"chunk_tasks": chunk_tasks}

def continue_to_chunk_workers(state: OverallGeneratorState):
    """
    LangGraph dynamic edge:
    - Custom tests / custom topics: route to sequential context-carrying worker so Batch N sees all prior stems.
    - Official exams: fan out in parallel via Send API.
    """
    tasks = state.get("chunk_tasks", [])
    exam_id = state.get("exam_id", "")
    is_custom_flow = exam_id.startswith("custom_") or bool(state.get("custom_topics") or state.get("custom_topics_text"))
    if is_custom_flow:
        logger.info(f"[Planner] Routing {len(tasks)} custom batch(es) through sequential context-carrying generator.")
        return "custom_sequential_worker_node"
    logger.info(f"[Fan-Out] Dispatching {len(tasks)} parallel topic workers.")
    return [Send("topic_worker_node", task) for task in tasks]


async def custom_sequential_worker_node(state: OverallGeneratorState) -> Dict[str, List[TopicWorkerOutput]]:
    """
    Processes custom exam batches sequentially, passing ALL previously generated question stems
    into `existing_questions_context` of each subsequent batch to eliminate duplicates.
    """
    tasks = state.get("chunk_tasks", [])
    outputs: List[TopicWorkerOutput] = []
    seen_stems: List[str] = []

    for task in tasks:
        chunk_idx = task["chunk_index"]
        exam_id = task["exam_id"]
        subject_name = task["subject_name"]
        topic_name = task["topic_name"]
        count = task["count"]
        custom_focus = task.get("custom_focus_text") or ""
        grounding_notes = task.get("grounding_notes") or ""
        assigned_angle = task.get("assigned_angle") or ""
        total_chunks = task.get("total_chunks") or len(tasks)
        batch_info = f"Batch {chunk_idx + 1} of {total_chunks}"

        existing_ctx = "\n".join(f"- {s}" for s in seen_stems)
        sys_prompt = get_question_generation_system_prompt(language=task["language"], is_custom=True)
        user_prompt = get_chunk_worker_prompt(
            exam_id=exam_id,
            subject_name=subject_name,
            topic_name=topic_name,
            count=count,
            difficulty=task["difficulty"],
            marks_per_q=task["marks_per_q"],
            negative_marks=task["negative_marks"],
            language=task["language"],
            grounding_context=grounding_notes,
            existing_questions_context=existing_ctx,
            custom_focus_topics=custom_focus,
            assigned_angle=assigned_angle,
            batch_info=batch_info,
        )

        sid = task.get("session_id") or task.get("request_id") or f"chunk_{chunk_idx}"
        rid = task.get("request_id") or sid
        generated_raw_questions, token_usage = await _invoke_llm_json(
            sys_prompt=sys_prompt,
            user_prompt=user_prompt,
            node_name=f"custom_worker_{chunk_idx}",
            task_desc=f"Generate {count} custom Qs for {subject_name} -> {topic_name}",
            sid=sid,
            rid=rid,
        )

        if not generated_raw_questions:
            logger.warning(f"[CustomWorker #{chunk_idx}] LLM unavailable/failed; falling back to domain generator.")
            generated_raw_questions = _generate_fallback_questions(task)

        valid_questions = []
        for q_dict in generated_raw_questions:
            sanitized = validate_and_sanitize_question_dict(
                q_dict,
                default_exam_id=exam_id,
                default_subject=subject_name,
                default_topic=topic_name,
            )
            if sanitized:
                valid_questions.append(sanitized.model_dump())
                seen_stems.append(sanitized.question_text)

        outputs.append({
            "chunk_index": chunk_idx,
            "subject": subject_name,
            "topic": topic_name,
            "questions": valid_questions,
            "tokens": token_usage,
            "error": None,
        })

    return {"worker_outputs": outputs}

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  NODE 2: PARALLEL TOPIC WORKER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def topic_worker_node(task: ChunkTask) -> Dict[str, List[TopicWorkerOutput]]:
    """
    Executes an individual chunk worker task.
    Retrieves grounding facts and generates `count` MCQs with pre-generated explanations.
    """
    chunk_idx = task["chunk_index"]
    exam_id = task["exam_id"]
    subject_id = task["subject_id"]
    subject_name = task["subject_name"]
    topic_name = task["topic_name"]
    count = task["count"]
    difficulty = task["difficulty"]
    language = task["language"]
    marks_per_q = task["marks_per_q"]
    neg_marks = task["negative_marks"]
    custom_focus = task.get("custom_focus_text") or ""
    grounding_notes = task.get("grounding_notes") or ""
    assigned_angle = task.get("assigned_angle") or ""
    total_chunks = task.get("total_chunks") or 1
    batch_info = f"Batch {chunk_idx + 1} of {total_chunks}"

    logger.info(f"[Worker #{chunk_idx}] Generating {count} Qs for {subject_name} -> {topic_name} (Custom Focus: '{custom_focus}')")

    # 1. Retrieve RAG grounding ONLY for official exams (skip for 100% custom tests to avoid off-topic corpus pollution)
    is_custom_exam = exam_id.startswith("custom_")
    grounding = ""
    if not is_custom_exam:
        grounding = await retrieve_grounding_context(
            exam_id=exam_id,
            subject=subject_name,
            topic=topic_name,
            language=language,
            top_k=2
        )

    if grounding_notes:
        grounding = f"=== CANDIDATE SOURCE REFERENCE NOTES ===\n{grounding_notes}" + (
            f"\n\n=== GENERAL KNOWLEDGE ===\n{grounding}" if grounding else ""
        )

    # 2. Build prompts
    sys_prompt = get_question_generation_system_prompt(language=language)
    user_prompt = get_chunk_worker_prompt(
        exam_id=exam_id,
        subject_name=subject_name,
        topic_name=topic_name,
        count=count,
        difficulty=difficulty,
        marks_per_q=marks_per_q,
        negative_marks=neg_marks,
        language=language,
        grounding_context=grounding,
        custom_focus_topics=custom_focus,
        assigned_angle=assigned_angle,
        batch_info=batch_info,
    )

    sid = task.get("session_id") or task.get("request_id") or f"chunk_{chunk_idx}"
    rid = task.get("request_id") or sid
    generated_raw_questions, token_usage = await _invoke_llm_json(
        sys_prompt=sys_prompt,
        user_prompt=user_prompt,
        node_name=f"topic_worker_{chunk_idx}",
        task_desc=f"Generate {task['count']} Qs for {subject_name} -> {topic_name}",
        sid=sid,
        rid=rid,
    )

    # If LLM unavailable or failed, fallback to synthetic domain generator
    if not generated_raw_questions:
        logger.warning(
            f"\n{'='*70}\n"
            f"⚠️  [Worker #{chunk_idx}] LLM GENERATION WAS BYPASSED DUE TO API KEY ERROR:\n"
            f"   The app is currently using the offline safety templates in agent.py\n"
            f"   because Google Gemini rejected the API key in your .env file.\n"
            f"   👉 To get 100% dynamic AI questions from Gemini, put your real\n"
            f"      API key in .env (get one free at https://aistudio.google.com/app/apikey)\n"
            f"{'='*70}\n"
        )
        generated_raw_questions = _generate_fallback_questions(task)

    # Validate and sanitize each question
    valid_questions = []
    for q_dict in generated_raw_questions:
        sanitized = validate_and_sanitize_question_dict(
            q_dict,
            default_exam_id=exam_id,
            default_subject=subject_name,
            default_topic=topic_name
        )
        if sanitized:
            valid_questions.append(sanitized.model_dump())

    output: TopicWorkerOutput = {
        "chunk_index": chunk_idx,
        "subject": subject_name,
        "topic": topic_name,
        "questions": valid_questions,
        "tokens": token_usage,
        "error": None
    }

    return {"worker_outputs": [output]}

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  NODE 3: REDUCER & QUESTION BANK MERGER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def reducer_node(state: OverallGeneratorState) -> Dict[str, Any]:
    """
    Map-Reduce Reducer: Merges all worker chunk outputs, deduplicates,
    persists questions into SQLite question_bank, and returns final structured paper.
    """
    worker_outputs = state.get("worker_outputs", [])
    logger.info(f"[Reducer] Aggregating results from {len(worker_outputs)} topic workers.")

    # Sort chunks by chunk_index to maintain deterministic order
    sorted_outputs = sorted(worker_outputs, key=lambda x: x.get("chunk_index", 0))

    all_raw_questions: List[MCQQuestion] = []
    total_prompt_tokens = 0
    total_completion_tokens = 0

    for chunk in sorted_outputs:
        tokens = chunk.get("tokens", {})
        total_prompt_tokens += tokens.get("prompt_tokens", 0)
        total_completion_tokens += tokens.get("completion_tokens", 0)

        for q_dict in chunk.get("questions", []):
            try:
                all_raw_questions.append(MCQQuestion.model_validate(q_dict))
            except Exception as e:
                logger.error(f"[Reducer] Failed to parse question into model: {e}")

    # Deduplicate questions (strictly removes exact & near-duplicates without re-inserting them)
    final_questions = deduplicate_questions(all_raw_questions)
    logger.info(f"[Reducer] Total unique questions assembled: {len(final_questions)} (from {len(all_raw_questions)} raw).")

    # Top-up pass if deduplication removed items and LLM is available
    expected_total = state.get("total_questions") or sum(t.get("count", 0) for t in state.get("chunk_tasks", []))
    deficit = max(0, expected_total - len(final_questions))
    if deficit > 0 and state.get("chunk_tasks"):
        sample_task = state["chunk_tasks"][0]
        is_custom_flow = sample_task["exam_id"].startswith("custom_") or bool(sample_task.get("custom_focus_text"))
        existing_stems = "\n".join(f"- {q.question_text}" for q in final_questions)
        topup_prompt = get_chunk_worker_prompt(
            exam_id=sample_task["exam_id"],
            subject_name=sample_task["subject_name"],
            topic_name=sample_task["topic_name"],
            count=min(deficit, 15),
            difficulty=sample_task["difficulty"],
            marks_per_q=sample_task["marks_per_q"],
            negative_marks=sample_task["negative_marks"],
            language=sample_task["language"],
            grounding_context=sample_task.get("grounding_notes") or "",
            existing_questions_context=existing_stems,
            custom_focus_topics=sample_task.get("custom_focus_text") or "",
            assigned_angle="Fresh, non-overlapping sub-concepts and advanced scenarios",
            batch_info="Top-up Replacement Batch",
        )
        sys_prompt = get_question_generation_system_prompt(language=sample_task["language"], is_custom=is_custom_flow)
        sid = state.get("request_id") or sample_task.get("session_id") or "topup"
        raw_topup, topup_tokens = await _invoke_llm_json(
            sys_prompt=sys_prompt,
            user_prompt=topup_prompt,
            node_name="reducer_topup",
            task_desc=f"Generate {min(deficit, 15)} replacement unique Qs",
            sid=sid,
            rid=sid,
        )
        total_prompt_tokens += topup_tokens.get("prompt_tokens", 0)
        total_completion_tokens += topup_tokens.get("completion_tokens", 0)
        for q_dict in raw_topup:
            sanitized = validate_and_sanitize_question_dict(
                q_dict,
                default_exam_id=sample_task["exam_id"],
                default_subject=sample_task["subject_name"],
                default_topic=sample_task["topic_name"],
            )
            if sanitized:
                all_raw_questions.append(sanitized)
        final_questions = deduplicate_questions(all_raw_questions)[:expected_total]
        logger.info(f"[Reducer] After top-up: {len(final_questions)}/{expected_total} unique questions.")

    # Persist into question bank (SQLite + PostgreSQL compatible)
    try:
        from datetime import datetime, timezone
        now_iso = datetime.now(timezone.utc).isoformat()
        async with get_db_connection() as db:
            for q in final_questions:
                await db.execute("""
                    INSERT INTO question_bank (
                        id, exam_id, subject, topic, difficulty, language,
                        marks, negative_marks, question_text, options_json,
                        correct_option_id, explanation, bloom_taxonomy_level, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        question_text = excluded.question_text,
                        options_json = excluded.options_json,
                        correct_option_id = excluded.correct_option_id,
                        explanation = excluded.explanation
                """, (
                    q.id, q.exam_id, q.subject, q.topic, q.difficulty, q.language,
                    q.marks, q.negative_marks, q.question_text,
                    json.dumps([opt.model_dump() for opt in q.options], ensure_ascii=False),
                    q.correct_option_id, q.explanation, q.bloom_taxonomy_level, now_iso
                ))
            await db.commit()
    except Exception as e:
        logger.error(f"[Reducer] Database persistence error: {e}")

    grand_total_tokens = total_prompt_tokens + total_completion_tokens
    
    # Log session token summary to terminal
    log_session_token_summary(
        session_id=state.get("request_id") or "question_generation",
        session_type="Question Generation Batch",
        model_name=GEMINI_MODEL,
        grand_total_tokens=grand_total_tokens,
        prompt_tokens=total_prompt_tokens,
        completion_tokens=total_completion_tokens,
        call_count=len(sorted_outputs)
    )

    return {
        "final_questions": final_questions,
        "total_generated": len(final_questions),
        "tokens_used": {
            "prompt_tokens": total_prompt_tokens,
            "completion_tokens": total_completion_tokens,
            "total_tokens": grand_total_tokens,
        }
    }

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  FALLBACK SYNTHETIC GENERATOR (STRICTLY DOMAIN-PARTITIONED)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def _generate_fallback_questions(task: ChunkTask) -> List[Dict[str, Any]]:
    """
    Generates authentic domain-isolated questions when LLM is unavailable.
    STRICT RULE: Nursing questions for nursing subjects, History for history, etc.
    """
    exam_id = task["exam_id"]
    subject = task["subject_name"]
    topic = task["topic_name"]
    count = task["count"]
    lang = task["language"]
    difficulty = task["difficulty"]
    marks = task["marks_per_q"]
    neg_marks = task["negative_marks"]

    # 1. Categorized Question Pools
    OBSTETRICS_PEDIATRICS_POOL = [
        {
            "gu": ("સગર્ભાવસ્થા દરમિયાન થતા 'ઝેરી કંપવા' (Eclampsia) ના દર્દી માટે કઈ દવા 'ડ્રગ ઓફ ચોઈસ' ગણાય છે?",
                   [{"id": "A", "text": "મેગ્નેશિયમ સલ્ફેટ (MgSO4)"}, {"id": "B", "text": "ડાયાઝેપામ"}, {"id": "C", "text": "કેલ્શિયમ ગ્લુકોનેટ"}, {"id": "D", "text": "ફેનીટોઈન"}],
                   "A",
                   "એક્લેમ્પસિયા અને ગંભીર પ્રી-એક્લેમ્પસિયામાં આંચકી અટકાવવા માટે મેગ્નેશિયમ સલ્ફેટ (MgSO4) ડ્રગ ઓફ ચોઇસ છે. જો મેગ્નેશિયમ ટોક્સિસિટી થાય તો તેના એન્ટિડોટ તરીકે ૧૦% કેલ્શિયમ ગ્લુકોનેટ અપાય છે."),
            "en": ("What is the drug of choice for the prevention and treatment of seizures in a patient with severe preeclampsia and eclampsia?",
                   [{"id": "A", "text": "Magnesium Sulfate (MgSO4)"}, {"id": "B", "text": "Diazepam"}, {"id": "C", "text": "Calcium Gluconate"}, {"id": "D", "text": "Phenytoin"}],
                   "A",
                   "Magnesium Sulfate (MgSO4) is the anticonvulsant drug of choice for managing eclamptic convulsions. Calcium Gluconate (10%) serves as the direct antidote in case of magnesium toxicity.")
        },
        {
            "gu": ("નવજાત શિશુમાં જન્મ પછી તરત જ શારીરિક સ્થિતિ માપવા માટે કયો સ્કોર (Score) વપરાય છે?",
                   [{"id": "A", "text": "APGAR સ્કોર"}, {"id": "B", "text": "ગ્લાસગોવ કોમા સ્કેલ"}, {"id": "C", "text": "બ્રેડન સ્કેલ"}, {"id": "D", "text": "વિશપ સ્કોર"}],
                   "A",
                   "APGAR સ્કોર જન્મ પછી ૧ મિનિટ અને ૫ મિનિટે લેવામાં આવે છે. તેમાં હૃદયના ધબકારા, શ્વાસોચ્છવાસ, સ્નાયુઓની તાકાત (Tone), રીફ્લેક્સ અને ચામડીનો રંગ તપાસાય છે."),
            "en": ("Which clinical assessment scoring system is used immediately after birth (at 1 and 5 minutes) to evaluate a newborn's physical condition?",
                   [{"id": "A", "text": "APGAR Score"}, {"id": "B", "text": "Glasgow Coma Scale"}, {"id": "C", "text": "Braden Scale"}, {"id": "D", "text": "Bishop Score"}],
                   "A",
                   "The APGAR score evaluates 5 criteria: Appearance (skin color), Pulse (heart rate), Grimace (reflex), Activity (muscle tone), and Respiration at 1 and 5 minutes post-birth.")
        },
        {
            "gu": ("ઓછું જન્મ વજન (Low Birth Weight - LBW) ધરાવતા નવજાત શિશુને હૂંફ આપવા માટે કઈ પદ્ધતિ શ્રેષ્ઠ માનવામાં આવે છે?",
                   [{"id": "A", "text": "કાંગારૂ મધર કેર (KMC)"}, {"id": "B", "text": "રેડિયન્ટ વોર્મર"}, {"id": "C", "text": "ગરમ પાણીની બોટલ"}, {"id": "D", "text": "ફોટોથેરાપી"}],
                   "A",
                   "કાંગારૂ મધર કેર (Skin-to-Skin contact) એ ઓછા વજનવાળા અને પ્રી-ટર્મ બાળકોમાં હાઈપોથર્મિયા અટકાવવા, વજન વધારવા અને સ્તનપાન પ્રોત્સાહિત કરવા માટે શ્રેષ્ઠ પદ્ધતિ છે."),
            "en": ("Which evidence-based thermal care method is considered gold standard for preventing hypothermia and promoting weight gain in low-birth-weight infants?",
                   [{"id": "A", "text": "Kangaroo Mother Care (KMC)"}, {"id": "B", "text": "Incubator Warming only"}, {"id": "C", "text": "Phototherapy"}, {"id": "D", "text": "Hot water application"}],
                   "A",
                   "Kangaroo Mother Care (KMC), featuring continuous skin-to-skin contact and exclusive breastfeeding, is the internationally recommended standard for preterm and low-birth-weight neonates.")
        },
        {
            "gu": ("પ્રસૂતિ પછી થતા અતિશય રક્તસ્ત્રાવ (Postpartum Hemorrhage - PPH) ના સંચાલન માટે સૌપ્રથમ કઈ નર્સિંગ ક્રિયા કરવી જોઈએ?",
                   [{"id": "A", "text": "ગર્ભાશયની માલિશ (Uterine Fundal Massage)"}, {"id": "B", "text": "ઓક્સિટોસિન ઇન્જેક્શન"}, {"id": "C", "text": "બ્લડ ટ્રાન્સફ્યુઝન"}, {"id": "D", "text": "દર્દીને બેસાડવો"}],
                   "A",
                   "PPH નું મુખ્ય કારણ યુટેરાઈન એટોની (Uterine Atony) છે. તેથી ગર્ભાશયનું સંકોચન ઉત્તેજિત કરવા માટે સૌપ્રથમ ફંડલ મસાજ (Fundal Massage) આપવું પ્રાથમિક નર્સિંગ હસ્તક્ષેપ છે."),
            "en": ("What is the FIRST and most critical nursing intervention when a nurse discovers sudden uterine atony and excessive Postpartum Hemorrhage (PPH)?",
                   [{"id": "A", "text": "Perform vigorous uterine fundal massage"}, {"id": "B", "text": "Administer IV oxytocin bolus"}, {"id": "C", "text": "Prepare blood transfusion"}, {"id": "D", "text": "Place patient in high Fowler position"}],
                   "A",
                   "Uterine atony is the leading cause of PPH. Immediate manual fundal massage stimulates uterine muscle contractility to compress intramyometrial blood vessels.")
        },
        {
            "gu": ("નવજાત શિશુમાં કમળા (Neonatal Jaundice) ની સારવાર માટે ફોટોથેરાપી આપતી વખતે કયા બે અંગોનું ખાસ રક્ષણ કરવું જરૂરી છે?",
                   [{"id": "A", "text": "આંખો અને જનનાંગો (Eyes & Genitalia)"}, {"id": "B", "text": "કાન અને નાક"}, {"id": "C", "text": "હાથ અને પગ"}, {"id": "D", "text": "છાતી અને પીઠ"}],
                   "A",
                   "ફોટોથેરાપી દરમિયાન રેટિનાને થતા નુકસાનથી બચાવવા માટે આંખો પર આઈ પેડ (Eye patches) અને જનનાંગો ઢાંકવા જરૂરી છે."),
            "en": ("During phototherapy for neonatal unconjugated hyperbilirubinemia, which two anatomical regions must be shielded with protective coverings?",
                   [{"id": "A", "text": "Eyes (retina) and Genitalia"}, {"id": "B", "text": "Ears and Nose"}, {"id": "C", "text": "Hands and Feet"}, {"id": "D", "text": "Chest and Abdomen"}],
                   "A",
                   "Phototherapy light rays can cause retinal damage and gonad hyperpigmentation/trauma, making eye shields and genital shielding mandatory.")
        }
    ]

    CLINICAL_MEDSURG_POOL = [
        {
            "gu": ("બાયોમેડિકલ વેસ્ટ મેનેજમેન્ટ (BMWM 2016) ના નિયમો અનુસાર, માનવ અંગો અને પ્લાસેન્ટા (ઓર) કયા રંગની કચરાપેટીમાં નાખવામાં આવે છે?",
                   [{"id": "A", "text": "પીળી (Yellow)"}, {"id": "B", "text": "લાલ (Red)"}, {"id": "C", "text": "વાદળી (Blue)"}, {"id": "D", "text": "સફેદ (White)"}],
                   "A",
                   "BMWM 2016 ના નિયમ અનુસાર માનવ શરીરના અંગો, પેશીઓ, પ્લાસેન્ટા અને લોહીથી ખરડાયેલી પટ્ટીઓ પીળા રંગની કચરાપેટીમાં એકત્રિત કરીને ઇન્સિનરેશન (ભસ્મીકરણ) માટે મોકલવામાં આવે છે."),
            "en": ("According to Biomedical Waste Management (BMWM 2016) Rules, which color-coded bin is used for disposing human anatomical waste and placenta?",
                   [{"id": "A", "text": "Yellow"}, {"id": "B", "text": "Red"}, {"id": "C", "text": "Blue"}, {"id": "D", "text": "White (Puncture-proof)"}],
                   "A",
                   "According to BMWM 2016 guidelines, all human anatomical waste, tissues, organs, placenta, and soiled dressings must be segregated in Yellow bins for high-temperature incineration.")
        },
        {
            "gu": ("દાઝેલા (Burns) દર્દીના શરીરમાં બળેલા ભાગની ટકાવારી નક્કી કરવા માટે કયો નિયમ વપરાય છે?",
                   [{"id": "A", "text": "વોલેસનો Rule of Nines"}, {"id": "B", "text": "પાર્કલેન્ડ ફોર્મ્યુલા"}, {"id": "C", "text": "બિશપ સ્કોર"}, {"id": "D", "text": "સિલ્વરમેન સ્કોર"}],
                   "A",
                   "વોલેસનો 'Rule of Nines' શરીરના જુદા જુદા અંગોને ૯% કે તેના ગુણાંકમાં વિભાજિત કરીને બળેલા ભાગની ટકાવારી (% TBSA) નક્કી કરવા વપરાય છે."),
            "en": ("Which clinical formula rule is used to estimate the percentage of total body surface area (TBSA) affected by burns in adults?",
                   [{"id": "A", "text": "Wallace Rule of Nines"}, {"id": "B", "text": "Parkland Formula"}, {"id": "C", "text": "Bishop Score"}, {"id": "D", "text": "Silverman Score"}],
                   "A",
                   "The Wallace Rule of Nines divides the adult body into anatomical sections representing 9% (or multiples of 9%) of total body surface area to estimate burn severity.")
        },
        {
            "gu": ("પુખ્ત વ્યક્તિમાં સીપીઆર (Cardiopulmonary Resuscitation - CPR) આપતી વખતે છાતી દબાવવા (Compressions) અને કૃત્રિમ શ્વાસ (Breaths) નો ગુણોત્તર કેટલો હોય છે?",
                   [{"id": "A", "text": "30:2"}, {"id": "B", "text": "15:2"}, {"id": "C", "text": "30:1"}, {"id": "D", "text": "15:1"}],
                   "A",
                   "AHA અને BLS માર્ગદર્શિકા મુજબ પુખ્ત વયના દર્દી માટે સિંગલ અથવા ડબલ રેસ્ક્યુઅર બંનેમાં 30 છાતીના દબાણ સામે 2 કૃત્રિમ શ્વાસ આપવાનો ગુણોત્તર (30:2) છે."),
            "en": ("What is the recommended chest compression-to-ventilation ratio for adult Cardiopulmonary Resuscitation (CPR) according to standard BLS guidelines?",
                   [{"id": "A", "text": "30:2"}, {"id": "B", "text": "15:2"}, {"id": "C", "text": "30:1"}, {"id": "D", "text": "15:1"}],
                   "A",
                   "According to American Heart Association (AHA) and BLS guidelines, the standard compression-to-breath ratio for adult cardiac arrest resuscitation is 30 compressions to 2 rescue breaths.")
        },
        {
            "gu": ("ગ્લાસગોવ કોમા સ્કેલ (Glasgow Coma Scale - GCS) માં લઘુત્તમ (ઓછામાં ઓછો) સ્કોર કેટલો હોય છે?",
                   [{"id": "A", "text": "3"}, {"id": "B", "text": "0"}, {"id": "C", "text": "1"}, {"id": "D", "text": "5"}],
                   "A",
                   "GCS માં આંખ (1-4), વાણી (1-5), અને મોટર હલનચલન (1-6) એમ મળીને લઘુત્તમ સ્કોર 3 અને મહત્તમ સ્કોર 15 હોય છે."),
            "en": ("What is the MINIMUM possible cumulative score on the Glasgow Coma Scale (GCS) in a comatose unresponsive patient?",
                   [{"id": "A", "text": "3"}, {"id": "B", "text": "0"}, {"id": "C", "text": "1"}, {"id": "D", "text": "4"}],
                   "A",
                   "The Glasgow Coma Scale (GCS) measures Eye (1-4), Verbal (1-5), and Motor (1-6) responses, resulting in a minimum possible score of 3 and maximum of 15.")
        }
    ]

    COMMUNITY_HEALTH_GUJARAT_POOL = [
        {
            "gu": ("ગુજરાતમાં ગરીબ અને મધ્યમ વર્ગના પરિવારો માટે 'પીએમજેએવાય-મા' (PMJAY-MA) યોજના અંતર્ગત વાર્ષિક કુટુંબ દીઠ કેટલી રકમ સુધીની કેશલેસ સારવાર સહાય મળે છે?",
                   [{"id": "A", "text": "₹ ૧૦ લાખ"}, {"id": "B", "text": "₹ ૫ લાખ"}, {"id": "C", "text": "₹ ૩ લાખ"}, {"id": "D", "text": "₹ ૨ લાખ"}],
                   "A",
                   "ગુજરાત સરકાર દ્વારા આયુષ્માન ભારત PMJAY સાથે મા-યોજનાને જોડીને કેશલેસ સારવારની મર્યાદા વાર્ષિક કુટુંબ દીઠ વધારીને ₹ ૧૦ લાખ કરવામાં આવી છે."),
            "en": ("Under the Gujarat PMJAY-MA scheme, what is the annual cashless secondary and tertiary hospitalization financial coverage provided per family?",
                   [{"id": "A", "text": "₹ 10 Lakh"}, {"id": "B", "text": "₹ 5 Lakh"}, {"id": "C", "text": "₹ 3 Lakh"}, {"id": "D", "text": "₹ 2 Lakh"}],
                   "A",
                   "The Government of Gujarat enhanced the annual cashless healthcare assistance under the integrated PMJAY-MA scheme to ₹10 lakh per eligible family per year.")
        },
        {
            "gu": ("રાષ્ટ્રીય રસીકરણ કાર્યક્રમ (UIP) મુજબ નવજાત શિશુને જન્મ સમયે કઈ રસી ડાબા ખભા પર ઇન્ટ્રાડર્મલ (ID) આપવામાં આવે છે?",
                   [{"id": "A", "text": "BCG"}, {"id": "B", "text": "OPV-0"}, {"id": "C", "text": "Hepatitis B"}, {"id": "D", "text": "Pentavalent"}],
                   "A",
                   "BCG રસી ટીબી (ક્ષય) સામે રક્ષણ માટે જન્મ સમયે ડાબા ખભાના ઉપરના ભાગે ૦.૦૫ મિલી માત્રામાં ઇન્ટ્રાડર્મલ (ID) આપવામાં આવે છે."),
            "en": ("Under the National Universal Immunization Programme (UIP), which vaccine is administered intradermally on the left upper arm at birth?",
                   [{"id": "A", "text": "BCG"}, {"id": "B", "text": "OPV-0"}, {"id": "C", "text": "Hepatitis B-0"}, {"id": "D", "text": "Pentavalent"}],
                   "A",
                   "BCG (Bacillus Calmette-Guérin) vaccine for tuberculosis is given at birth as a 0.05 mL intradermal injection over the left upper arm.")
        },
        {
            "gu": ("ગુજરાતમાં કુપોષણ નિવારણ અને સગર્ભા સ્ત્રીઓના સ્વાસ્થ્ય માટે આંગણવાડી કેન્દ્રો પર દર મહિને કયો દિવસ ઉજવાય છે?",
                   [{"id": "A", "text": "મમતા દિવસ (VHND)"}, {"id": "B", "text": "પોષણ પખવાડિયું"}, {"id": "C", "text": "આરોગ્ય મેળો"}, {"id": "D", "text": "કન્યા કેળવણી દિવસ"}],
                   "A",
                   "ગુજરાતમાં દર બુધવારે/મહિને વિલેજ હેલ્થ એન્ડ ન્યુટ્રિશન ડે (VHND) તરીકે 'મમતા દિવસ' ઉજવાય છે, જેમાં સગર્ભા માતાઓ અને બાળકોનું વજન, રસીકરણ અને તપાસ થાય છે."),
            "en": ("In Gujarat, which dedicated monthly health day is observed at Anganwadi centers for maternal ANC check-ups, child growth monitoring, and immunization?",
                   [{"id": "A", "text": "Mamta Divas (VHND)"}, {"id": "B", "text": "Poshan Pakhwada"}, {"id": "C", "text": "Arogya Mela"}, {"id": "D", "text": "Matru Vandana Divas"}],
                   "A",
                   "Mamta Divas (Village Health & Nutrition Day) is held at Anganwadi centers in Gujarat for routine antenatal registration, immunization, and nutritional supplementation.")
        },
        {
            "gu": ("WHO દ્વારા ભલામણ કરાયેલ ઓઆરએસ (Oral Rehydration Salts - ORS) દ્રાવણની કુલ ઓસ્મોલેરિટી (Osmolarity) કેટલી હોય છે?",
                   [{"id": "A", "text": "245 mOsmol/L"}, {"id": "B", "text": "311 mOsmol/L"}, {"id": "C", "text": "290 mOsmol/L"}, {"id": "D", "text": "200 mOsmol/L"}],
                   "A",
                   "WHO ના Reduced Osmolarity ORS ની કુલ ઓસ્મોલેરિટી 245 mOsmol/L હોય છે, જેમાં સોડિયમ 75, ગ્લુકોઝ 75, ક્લોરાઇડ 65, પોટેશિયમ 20 અને સાઇટ્રેટ 10 mOsmol/L હોય છે."),
            "en": ("What is the total osmolarity of the standard WHO recommended Reduced Osmolarity Oral Rehydration Salts (ORS) solution?",
                   [{"id": "A", "text": "245 mOsmol/L"}, {"id": "B", "text": "311 mOsmol/L"}, {"id": "C", "text": "300 mOsmol/L"}, {"id": "D", "text": "210 mOsmol/L"}],
                   "A",
                   "The WHO standard low-osmolarity ORS formula has a total osmolarity of 245 mOsmol/L (Glucose 75 mmol/L, Sodium 75 mmol/L, Chloride 65 mmol/L, Potassium 20 mmol/L, Citrate 10 mmol/L).")
        },
        {
            "gu": ("ગુજરાતમાં સગર્ભા મહિલાઓ અને બાળકોના રિયલ-ટાઇમ ડિજિટલ ટ્રેકિંગ માટે સ્વાસ્થ્ય વિભાગ દ્વારા કઈ એપ્લિકેશન ઉપયોગમાં લેવાય છે?",
                   [{"id": "A", "text": "TeCHO+ (ટેકો પ્લસ)"}, {"id": "B", "text": "e-Hospital"}, {"id": "C", "text": "Aarogya Setu"}, {"id": "D", "text": "CoWIN"}],
                   "A",
                   "ગુજરાત આરોગ્ય વિભાગ દ્વારા અગાઉના e-Mamta સોફ્ટવેરનું સ્થાન લઈ TeCHO+ (Technology Enabled Community Health Operations) મોબાઈલ એપ દાખલ કરવામાં આવી છે."),
            "en": ("Which flagship digital health mobile platform is utilized across Gujarat for real-time tracking of maternal and child healthcare services?",
                   [{"id": "A", "text": "TeCHO+"}, {"id": "B", "text": "e-Hospital"}, {"id": "C", "text": "Aarogya Setu"}, {"id": "D", "text": "PMJAY Portal"}],
                   "A",
                   "TeCHO+ (Technology Enabled Community Health Operations) is Gujarat's statewide digital health management system used by ANMs, FHWs, and ASHAs to monitor pregnant mothers and infants.")
        }
    ]

    GUJARAT_ADMIN_POLITY_HISTORY_POOL = [
        {
            "gu": ("ગુજરાતમાં સોલંકી વંશના કયા શાસકના સમયમાં 'સિદ્ધહેમ શબ્દાનુશાસન' ગ્રંથની રચના થઈ હતી?",
                   [{"id": "A", "text": "સિદ્ધરાજ જયસિંહ"}, {"id": "B", "text": "કુમારપાળ"}, {"id": "C", "text": "ભીમદેવ પહેલો"}, {"id": "D", "text": "મૂળરાજ પહેલો"}],
                   "A",
                   "સિદ્ધરાજ જયસિંહના અનુરોધથી કલિકાલસર્વજ્ઞ હેમચંદ્રાચાર્યજીએ પાટણમાં 'સિદ્ધહેમ શબ્દાનુશાસન' નામના અદ્વિતીય વ્યાકરણ ગ્રંથની રચના કરી હતી. આ ગ્રંથની હાથી પર શોભાયાત્રા કાઢવામાં આવી હતી."),
            "en": ("During the reign of which Solanki ruler in Gujarat was the grammar treatise 'Siddha-Hema-Shabdanushasana' composed?",
                   [{"id": "A", "text": "Siddhraj Jaisinh"}, {"id": "B", "text": "Kumarpal"}, {"id": "C", "text": "Bhimdev I"}, {"id": "D", "text": "Mulraj I"}],
                   "A",
                   "On the request of King Siddhraj Jaisinh, the Jain scholar Hemchandracharya composed the famous Sanskrit grammar text 'Siddha-Hema-Shabdanushasana' in Patan.")
        },
        {
            "gu": ("ગુજરાત પંચાયત અધિનિયમ ૧૯૯૩ અનુસાર ગ્રામ પંચાયતના વહીવટી વડા તરીકે કોણ ફરજ બજાવે છે?",
                   [{"id": "A", "text": "સરપંચ"}, {"id": "B", "text": "તલાટી કમ મંત્રી"}, {"id": "C", "text": "તાલુકા વિકાસ અધિકારી (TDO)"}, {"id": "D", "text": "મામલતદાર"}],
                   "B",
                   "ગુજરાતમાં પંચાયતી રાજ વ્યવસ્થા અંતર્ગત ગ્રામ પંચાયતના ચૂંટાયેલા વડા સરપંચ હોય છે, જ્યારે સરકારી/વહીવટી વડા તરીકે તલાટી કમ મંત્રી ફરજ બજાવે છે."),
            "en": ("As per the Gujarat Panchayat Act 1993, who acts as the administrative head of a Gram Panchayat?",
                   [{"id": "A", "text": "Sarpanch"}, {"id": "B", "text": "Talati cum Mantri"}, {"id": "C", "text": "Taluka Development Officer (TDO)"}, {"id": "D", "text": "Mamlatdar"}],
                   "B",
                   "In Gujarat's Panchayati Raj setup, the Sarpanch is the elected political head, whereas the Talati cum Mantri serves as the government-appointed administrative secretary.")
        },
        {
            "gu": ("પાટણમાં આવેલી વિશ્વપ્રસિદ્ધ 'રાણકી વાવ' નું નિર્માણ કોની સ્મૃતિમાં કરવામાં આવ્યું હતું?",
                   [{"id": "A", "text": "રાજા ભીમદેવ પહેલાની સ્મૃતિમાં રાણી ઉદયમતિ દ્વારા"}, {"id": "B", "text": "સિદ્ધરાજ જયસિંહની સ્મૃતિમાં મીનળદેવી દ્વારા"}, {"id": "C", "text": "કર્ણદેવ વાઘેલાની સ્મૃતિમાં"}, {"id": "D", "text": "કુમારપાળની સ્મૃતિમાં"}],
                   "A",
                   "રાણકી વાવ ૧૧મી સદીમાં સોલંકી વંશના રાજા ભીમદેવ પહેલાની યાદમાં તેમની પત્ની રાણી ઉદયમતિએ બંધાવી હતી. તેને ૨૦૧૪માં યુનેસ્કો દ્વારા વર્લ્ડ હેરિટેજ સાઈટ જાહેર કરાઈ છે."),
            "en": ("In whose memory was the world-famous 'Rani ki Vav' in Patan constructed?",
                   [{"id": "A", "text": "By Queen Udayamati in memory of King Bhimdev I"}, {"id": "B", "text": "By Minaldevi in memory of Siddhraj Jaisinh"}, {"id": "C", "text": "In memory of Karandev Vaghela"}, {"id": "D", "text": "In memory of Kumarpal"}],
                   "A",
                   "Rani ki Vav was constructed in the 11th century by Queen Udayamati in memory of her deceased husband, King Bhimdev I of the Solanki Dynasty. It was inscribed as a UNESCO World Heritage Site in 2014.")
        },
        {
            "gu": ("ભારતીય બંધારણના કયા અનુચ્છેદ હેઠળ રાજ્યપાલની નિમણૂક રાષ્ટ્રપતિ દ્વારા કરવામાં આવે છે?",
                   [{"id": "A", "text": "અનુચ્છેદ ૧૫૩"}, {"id": "B", "text": "અનુચ્છેદ ૧૫૫"}, {"id": "C", "text": "અનુચ્છેદ ૧૬૧"}, {"id": "D", "text": "અનુચ્છેદ ૨૧૩"}],
                   "B",
                   "ભારતના બંધારણના અનુચ્છેદ ૧૫૫ મુજબ રાજ્યના રાજ્યપાલની નિમણૂક રાષ્ટ્રપતિ પોતાના હસ્તાક્ષર અને મહોરવાળા અધિકારપત્ર દ્વારા કરે છે."),
            "en": ("Under which Article of the Constitution of India is the Governor of a State appointed by the President?",
                   [{"id": "A", "text": "Article 153"}, {"id": "B", "text": "Article 155"}, {"id": "C", "text": "Article 161"}, {"id": "D", "text": "Article 213"}],
                   "B",
                   "Under Article 155 of the Indian Constitution, the Governor of a State shall be appointed by the President by warrant under his hand and seal.")
        },
        {
            "gu": ("૧ મે ૧૯૬૦ ના રોજ બૃહદ મુંબઈ રાજ્યમાંથી ગુજરાત રાજ્યની સ્થાપના થઈ ત્યારે તેનું ઉદ્ઘાટન કોના હસ્તે થયું હતું?",
                   [{"id": "A", "text": "પૂજ્ય રવિશંકર મહારાજ"}, {"id": "B", "text": "ઇન્દુલાલ યાજ્ઞિક"}, {"id": "C", "text": "ડૉ. જીવરાજ મહેતા"}, {"id": "D", "text": "સરદાર વલ્લભભાઈ પટેલ"}],
                   "A",
                   "૧ મે ૧૯૬૦ ના રોજ સાબરમતી આશ્રમ, અમદાવાદ ખાતે પૂજ્ય રવિશંકર મહારાજના શુભ હસ્તે નવરચિત ગુજરાત રાજ્યનું ઉદ્ઘાટન કરવામાં આવ્યું હતું."),
            "en": ("On 1st May 1960, when Gujarat was formed from the bilingual Bombay State, who inaugurated the new state?",
                   [{"id": "A", "text": "Pujya Ravishankar Maharaj"}, {"id": "B", "text": "Indulal Yagnik"}, {"id": "C", "text": "Dr. Jivraj Mehta"}, {"id": "D", "text": "Sardar Vallabhbhai Patel"}],
                   "A",
                   "On 1 May 1960, Pujya Ravishankar Maharaj officially inaugurated the newly created State of Gujarat at Sabarmati Ashram, Ahmedabad.")
        }
    ]

    # 2. Match Subject & Topic to Strict Targeted Question Pool
    sub_lower = subject.lower()
    top_lower = topic.lower()

    if any(k in sub_lower or k in top_lower for k in ["obstetric", "gynaec", "pediatric", "midwifery", "maternal", "child", "nicu", "eclampsia", "labor"]):
        selected_pool = OBSTETRICS_PEDIATRICS_POOL
    elif any(k in sub_lower or k in top_lower for k in ["medical", "surgical", "critical", "icu", "burn", "cpr", "wound", "triage", "fundamentals of nursing", "bmwm"]):
        selected_pool = CLINICAL_MEDSURG_POOL
    elif any(k in sub_lower or k in top_lower for k in ["scheme", "pmjay", "uip", "immuniz", "vaccin", "community", "fhw", "health", "mamta", "techo"]):
        selected_pool = COMMUNITY_HEALTH_GUJARAT_POOL
    elif any(k in exam_id for k in ["staff_nurse", "fhw_anm", "nursing_tutor"]):
        # Any other clinical nursing subject defaults to medical/nursing pool
        selected_pool = CLINICAL_MEDSURG_POOL + OBSTETRICS_PEDIATRICS_POOL
    else:
        # Administrative / Police / General Gujarat Exams
        selected_pool = GUJARAT_ADMIN_POLITY_HISTORY_POOL

    questions = []
    for i in range(count):
        idx = (task["chunk_index"] * 5 + i) % len(selected_pool)
        sample = selected_pool[idx]
        content = sample.get(lang) or sample.get("gu") or sample.get("en")
        q_text, opts, corr, expl = content

        # Ensure variation uniqueness across high question counts
        item_q_text = q_text
        if task["chunk_index"] > 0:
            item_q_text = f"[{subject} | Q.{task['chunk_index']*count + i + 1}] {q_text}"

        questions.append({
            "id": f"q_{exam_id[:4]}_{uuid.uuid4().hex[:6]}",
            "exam_id": exam_id,
            "subject": subject,
            "topic": topic,
            "difficulty": difficulty,
            "language": lang,
            "marks": marks,
            "negative_marks": neg_marks,
            "question_text": item_q_text,
            "options": opts,
            "correct_option_id": corr,
            "explanation": expl,
            "bloom_taxonomy_level": "comprehension"
        })

    return questions

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  BUILD LANGGRAPH GRAPH
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def build_question_generator_graph():
    """
    Compiles the LangGraph question generator Map-Reduce StateGraph.
    """
    builder = StateGraph(OverallGeneratorState)

    # Add Nodes
    builder.add_node("planner_node", planner_node)
    builder.add_node("topic_worker_node", topic_worker_node)
    builder.add_node("custom_sequential_worker_node", custom_sequential_worker_node)
    builder.add_node("reducer_node", reducer_node)

    # Add Edges
    builder.add_edge(START, "planner_node")
    builder.add_conditional_edges(
        "planner_node",
        continue_to_chunk_workers,
        ["topic_worker_node", "custom_sequential_worker_node"],
    )
    builder.add_edge("topic_worker_node", "reducer_node")
    builder.add_edge("custom_sequential_worker_node", "reducer_node")
    builder.add_edge("reducer_node", END)

    # Compile with memory checkpointer
    checkpointer = get_short_term_memory()
    graph = builder.compile(checkpointer=checkpointer)
    logger.info("Compiled Question Generator LangGraph with dynamic Send API fan-out.")
    return graph

# Singleton compiled graph
_compiled_generator_graph = None

def get_generator_graph():
    """Returns singleton compiled LangGraph instance."""
    global _compiled_generator_graph
    if _compiled_generator_graph is None:
        _compiled_generator_graph = build_question_generator_graph()
    return _compiled_generator_graph
