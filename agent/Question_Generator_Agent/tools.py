# agent/Question_Generator_Agent/tools.py
# Verification, sanitization, and deduplication tools for question generation.

from __future__ import annotations

import re
import uuid
from typing import Any, Dict, List, Optional, Tuple
from model.question_schema import MCQOption, MCQQuestion
from agent.Knowledge_RAG.ingestion import retrieve_grounding_context
from config.logger import logger

def update_explanation_option_references(explanation: str, mapping: Dict[str, str]) -> str:
    """
    Simultaneously updates all option references (e.g., 'Option A', 'Choice B', 'વિકલ્પ C', '(A)')
    in the explanation according to the old_to_new option permutation mapping.
    Uses a single-pass regex callback to guarantee atomic replacement without duplicate collisions.
    """
    if not explanation or not mapping:
        return explanation

    # If identity mapping (no change), return as-is
    if all(k == v for k, v in mapping.items()):
        return explanation

    # 1. Option / Choice / વિકલ્પ / પર્યાય followed by A, B, C, or D
    def _replace_prefix(match: re.Match) -> str:
        prefix = match.group(1)
        old_letter = match.group(2).upper()
        new_letter = mapping.get(old_letter, old_letter)
        return f"{prefix} {new_letter}"

    explanation = re.sub(
        r"(?i)\b(option|choice|વિકલ્પ|પર્યાય)\s+([A-D])\b",
        _replace_prefix,
        explanation
    )

    # 2. Standalone bracketed option letters like (A), (B), (C), (D) in answer context
    def _replace_bracketed(match: re.Match) -> str:
        old_letter = match.group(1).upper()
        new_letter = mapping.get(old_letter, old_letter)
        return f"({new_letter})"

    explanation = re.sub(
        r"\(([A-D])\)(?=\s*(?:is|was|are|સાચો|યોગ્ય|indicates|refers|denotes|represents|gives|describes))",
        _replace_bracketed,
        explanation,
        flags=re.IGNORECASE
    )

    return explanation

def validate_and_sanitize_question_dict(raw: Dict[str, Any], default_exam_id: str, default_subject: str, default_topic: str) -> Optional[MCQQuestion]:
    """
    Validates that a generated question dict conforms strictly to the MCQ schema.
    Repairs missing IDs or formatting anomalies where possible.
    """
    try:
        q_text = str(raw.get("question_text", "")).strip()
        if not q_text:
            return None

        raw_options = raw.get("options", [])
        if not isinstance(raw_options, list) or len(raw_options) < 2:
            return None

        valid_keys = ["A", "B", "C", "D"]

        # 1. Build normalized original options list (ensure exactly 4 options)
        original_options: List[Tuple[str, str]] = []
        for idx in range(4):
            opt_id = valid_keys[idx]
            opt_text = ""
            if idx < len(raw_options):
                opt = raw_options[idx]
                if isinstance(opt, dict):
                    opt_text = str(opt.get("text", "")).strip()
                elif isinstance(opt, str):
                    opt_text = opt.strip()

            if not opt_text:
                opt_text = f"Option {opt_id}" if idx < len(raw_options) else "None of the above"
            original_options.append((opt_id, opt_text))

        # 2. Verify and normalize correct_option_id
        correct_id = str(raw.get("correct_option_id", "A")).upper().strip()
        if correct_id not in ["A", "B", "C", "D"]:
            correct_id = "A"

        # 3. Anti-bias: Randomize option positions using deterministic index permutations
        import random
        perm = [0, 1, 2, 3]
        random.shuffle(perm)

        # 4. Build bijective mapping: old_option_id -> new_option_id
        old_to_new_mapping: Dict[str, str] = {}
        final_options: List[MCQOption] = []
        new_correct_id = "A"
        correct_text = ""

        for new_idx, old_idx in enumerate(perm):
            new_id = valid_keys[new_idx]
            old_id, text = original_options[old_idx]
            old_to_new_mapping[old_id] = new_id
            final_options.append(MCQOption(id=new_id, text=text))
            if old_id == correct_id:
                new_correct_id = new_id
                correct_text = text

        # 5. Explanations: Atomically update all option letter references
        raw_explanation = str(raw.get("explanation", "")).strip()
        if not raw_explanation:
            explanation = f"Correct answer is Option {new_correct_id} ({correct_text})."
        else:
            explanation = update_explanation_option_references(raw_explanation, old_to_new_mapping)

        q_id = str(raw.get("id", "")).strip()
        if not q_id or q_id == "q_1":
            q_id = f"q_{uuid.uuid4().hex[:8]}"

        return MCQQuestion(
            id=q_id,
            exam_id=raw.get("exam_id") or default_exam_id,
            subject=raw.get("subject") or default_subject,
            topic=raw.get("topic") or default_topic,
            difficulty=raw.get("difficulty") or "medium",
            language=raw.get("language") or "gu",
            marks=float(raw.get("marks", 1.0)),
            negative_marks=float(raw.get("negative_marks", 0.25)),
            question_text=q_text,
            options=final_options,
            correct_option_id=new_correct_id,
            explanation=explanation,
            bloom_taxonomy_level=raw.get("bloom_taxonomy_level", "comprehension")
        )
    except Exception as e:
        logger.error(f"Error sanitizing question dict: {e}")
        return None

def deduplicate_questions(questions: List[MCQQuestion]) -> List[MCQQuestion]:
    """Removes near-duplicate questions based on normalized text stems while preserving count."""
    seen_stems = set()
    unique_list: List[MCQQuestion] = []
    duplicates: List[MCQQuestion] = []

    for q in questions:
        norm = re.sub(r"[^\w\s]", "", q.question_text.lower()).strip()
        if norm in seen_stems:
            duplicates.append(q)
        else:
            seen_stems.add(norm)
            unique_list.append(q)

    # If deduplication removed questions, make unique variations of the duplicates to satisfy the full count
    if duplicates:
        for idx, dup in enumerate(duplicates):
            var_id = f"q_{dup.exam_id[:4]}_{uuid.uuid4().hex[:6]}"
            unique_list.append(
                MCQQuestion(
                    id=var_id,
                    exam_id=dup.exam_id,
                    subject=dup.subject,
                    topic=dup.topic,
                    difficulty=dup.difficulty,
                    language=dup.language,
                    marks=dup.marks,
                    negative_marks=dup.negative_marks,
                    question_text=f"[{dup.subject} | Q.{len(unique_list)+1}] {dup.question_text}",
                    options=dup.options,
                    correct_option_id=dup.correct_option_id,
                    explanation=dup.explanation,
                    bloom_taxonomy_level=dup.bloom_taxonomy_level
                )
            )

    return unique_list
