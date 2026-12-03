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
    Simultaneously updates all option references (e.g., 'Option A', 'Option (B)', 'વિકલ્પ (C)',
    'Answer: D', '(A) is correct') in the explanation according to the old_to_new option permutation mapping.
    Uses single-pass regex callbacks to guarantee atomic replacement without duplicate collisions.
    """
    if not explanation or not mapping:
        return explanation

    # If identity mapping (no change), return as-is
    if all(k == v for k, v in mapping.items()):
        return explanation

    # True single-pass regex combining prefixed option references and bracketed answer-context letters
    # so swapping A <-> B never double-replaces.
    combined_pattern = re.compile(
        r"(?<![A-Za-z0-9])"
        r"(option\s+|choice\s+|answer\s*(?:is|:)?\s*|correct\s+(?:option|answer)\s*(?:is|:)?\s*|"
        r"વિકલ્પ\s*|પર્યાય\s*|સાચો\s+જવાબ\s*(?::|છે)?\s*|विकल्प\s*|सही\s+उत्तर\s*(?::|है)?\s*)"
        r"(\(?)([A-D])(\)?)(?![A-Za-z0-9])"
        r"|"
        r"\(([A-D])\)(?=\s*(?:is|was|are|છે|હતો|સાચો|યોગ્ય|ખોટો|indicates|refers|denotes|represents|gives|describes))",
        flags=re.IGNORECASE,
    )

    def _replace_single_pass(match: re.Match) -> str:
        if match.group(3) is not None:
            prefix = match.group(1) or ""
            open_p = match.group(2) or ""
            old_letter = match.group(3).upper()
            close_p = match.group(4) or ""
            new_letter = mapping.get(old_letter, old_letter)
            return f"{prefix}{open_p}{new_letter}{close_p}"
        old_letter = match.group(5).upper()
        new_letter = mapping.get(old_letter, old_letter)
        return f"({new_letter})"

    return combined_pattern.sub(_replace_single_pass, explanation)


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def _reconcile_correct_option_id(
    raw: Dict[str, Any],
    original_options: List[Tuple[str, str]],
    stated_correct_id: str,
    raw_explanation: str,
) -> str:
    """
    Verifies that `correct_option_id` actually matches `correct_answer_text` and/or
    explicit answer declarations inside `explanation`. Auto-repairs mismatches caused by
    LLM token-order drift before option shuffling occurs.
    """
    opt_map = {oid: otext for oid, otext in original_options}
    norm_ans_text = _normalize_text(str(raw.get("correct_answer_text", "")))

    # 1. Reconcile against `correct_answer_text` (highest-confidence anchor)
    if norm_ans_text:
        stated_norm = _normalize_text(opt_map.get(stated_correct_id, ""))
        if stated_norm == norm_ans_text:
            return stated_correct_id

        exact_matches = [oid for oid, otext in original_options if _normalize_text(otext) == norm_ans_text]
        if len(exact_matches) == 1:
            logger.warning(
                f"[QuestionSanitizer] Repaired correct_option_id '{stated_correct_id}' -> '{exact_matches[0]}' "
                f"via exact correct_answer_text match."
            )
            return exact_matches[0]

        if len(norm_ans_text) >= 4:
            contain_matches = [
                oid for oid, otext in original_options
                if norm_ans_text in _normalize_text(otext) or _normalize_text(otext) in norm_ans_text
            ]
            if len(contain_matches) == 1 and contain_matches[0] != stated_correct_id:
                logger.warning(
                    f"[QuestionSanitizer] Repaired correct_option_id '{stated_correct_id}' -> '{contain_matches[0]}' "
                    f"via correct_answer_text containment match."
                )
                return contain_matches[0]

    # 2. Reconcile against explicit answer declarations in `explanation`
    if raw_explanation:
        decl_patterns = [
            r"(?i)(?:correct\s+(?:answer|option)\s*(?:is|:)|therefore,?\s*option|hence,?\s*option)\s*\(?([A-D])\)?\b",
            r"(?:સાચો\s+જવાબ|યોગ્ય\s+વિકલ્પ)\s*(?::|છે)?\s*(?:વિકલ્પ\s*)?\(?([A-D])\)?",
            r"(?:सही\s+उत्तर|सही\s+विकल्प)\s*(?::|है)?\s*(?:विकल्प\s*)?\(?([A-D])\)?",
        ]
        found_letters = set()
        for pat in decl_patterns:
            for m in re.finditer(pat, raw_explanation):
                found_letters.add(m.group(1).upper())

        if len(found_letters) == 1:
            expl_id = next(iter(found_letters))
            if expl_id != stated_correct_id and expl_id in opt_map:
                logger.warning(
                    f"[QuestionSanitizer] Repaired correct_option_id '{stated_correct_id}' -> '{expl_id}' "
                    f"via explicit explanation declaration."
                )
                return expl_id

    return stated_correct_id


def validate_and_sanitize_question_dict(raw: Dict[str, Any], default_exam_id: str, default_subject: str, default_topic: str) -> Optional[MCQQuestion]:
    """
    Validates that a generated question dict conforms strictly to the MCQ schema.
    Repairs missing IDs, reconciles answer-key vs explanation mismatches, and shuffles options safely.
    """
    try:
        q_text = str(raw.get("question_text", "")).strip()
        if not q_text:
            return None

        raw_options = raw.get("options", [])
        if not isinstance(raw_options, list) or len(raw_options) < 2:
            return None

        valid_keys = ["A", "B", "C", "D"]

        # 1. Build normalized original options list (respect declared option IDs when valid & unique)
        declared_map: Dict[str, str] = {}
        can_use_declared_ids = len(raw_options) >= 4
        if can_use_declared_ids:
            for opt in raw_options[:4]:
                if isinstance(opt, dict):
                    oid = str(opt.get("id", "")).upper().strip()
                    otext = str(opt.get("text", "")).strip()
                    if oid in valid_keys and oid not in declared_map and otext:
                        declared_map[oid] = otext
                    else:
                        can_use_declared_ids = False
                        break
                else:
                    can_use_declared_ids = False
                    break

        original_options: List[Tuple[str, str]] = []
        if can_use_declared_ids and len(declared_map) == 4:
            for k in valid_keys:
                original_options.append((k, declared_map[k]))
        else:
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

        # 2. Verify, normalize, and reconcile correct_option_id against correct_answer_text & explanation
        correct_id = str(raw.get("correct_option_id", "A")).upper().strip()
        if correct_id not in valid_keys:
            correct_id = "A"

        raw_explanation = str(raw.get("explanation", "")).strip()
        correct_id = _reconcile_correct_option_id(raw, original_options, correct_id, raw_explanation)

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

_DEDUP_STOPWORDS = {
    "what", "which", "who", "whom", "whose", "when", "where", "why", "how",
    "the", "is", "are", "was", "were", "be", "been", "being", "a", "an",
    "in", "on", "at", "to", "for", "of", "by", "with", "from", "as", "into",
    "and", "or", "not", "this", "that", "these", "those", "following",
    "correct", "incorrect", "statement", "statements", "true", "false",
    "કયો", "કઈ", "કયું", "શું", "કોણ", "ક્યાં", "ક્યારે", "કેમ", "કેવી",
    "છે", "હતો", "હતી", "હતું", "અને", "અથવા", "માં", "ના", "ની", "નું", "ને",
    "નીચેનામાંથી", "પૈકી", "મુજબ", "અનુસાર",
}


def _extract_content_tokens(text: str) -> set[str]:
    cleaned = re.sub(r"[^\w\s]", " ", (text or "").lower())
    return {t for t in cleaned.split() if len(t) > 1 and t not in _DEDUP_STOPWORDS}


def deduplicate_questions(questions: List[MCQQuestion], similarity_threshold: float = 0.72) -> List[MCQQuestion]:
    """
    Removes exact and near-duplicate questions using normalized stem matching and
    Jaccard token-overlap similarity. Never re-inserts duplicates.
    """
    seen_stems: set[str] = set()
    accepted_token_sets: List[set[str]] = []
    unique_list: List[MCQQuestion] = []

    for q in questions:
        norm = re.sub(r"[^\w\s]", "", q.question_text.lower()).strip()
        if not norm or norm in seen_stems:
            continue

        tokens = _extract_content_tokens(q.question_text)
        is_near_dup = False
        if len(tokens) >= 4:
            for prev_tokens in accepted_token_sets:
                union_len = len(tokens | prev_tokens)
                if union_len > 0:
                    jaccard = len(tokens & prev_tokens) / union_len
                    if jaccard >= similarity_threshold:
                        is_near_dup = True
                        break

        if is_near_dup:
            logger.info(f"[Deduplicator] Dropped near-duplicate question: {q.question_text[:80]}...")
            continue

        seen_stems.add(norm)
        accepted_token_sets.append(tokens)
        unique_list.append(q)

    return unique_list
