# agent/Blueprint_Manager/service.py
# Blueprint resolution, subject weight calculation, and allocation planning.

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple
from model.blueprint_schema import ExamBlueprint, BlueprintSummary
from config.blueprint_store import get_blueprint, list_blueprint_summaries, register_custom_blueprint
from config.logger import logger
from constants import DEFAULT_CHUNK_SIZE, MAX_TOTAL_QUESTIONS

class BlueprintService:
    """Service to handle Gujarat exam blueprints, syllabi, and question allocation plans."""

    @staticmethod
    def get_all_summaries() -> List[BlueprintSummary]:
        """Returns summary list of all available exam blueprints."""
        return list_blueprint_summaries()

    @staticmethod
    def get_blueprint_by_id(exam_id: str) -> Optional[ExamBlueprint]:
        """Fetches full blueprint model for a given exam."""
        return get_blueprint(exam_id)

    @staticmethod
    def create_dynamic_custom_blueprint(
        exam_id: str,
        title: str,
        subject_name: str,
        topics: List[str],
        question_count: int,
        marks_per_q: float = 1.0,
        negative_marks: float = 0.25,
        duration_minutes: int = 60,
        languages: Optional[List[str]] = None
    ) -> ExamBlueprint:
        """Dynamically generates and registers a custom exam blueprint in memory."""
        from model.blueprint_schema import ExamRuleConfig, SubjectBlueprint, TopicNode

        topic_objs = []
        for idx, top in enumerate(topics or []):
            top_clean = top.strip()
            if top_clean:
                topic_objs.append(
                    TopicNode(
                        id=f"top_{idx+1}",
                        name=top_clean,
                        name_gu=top_clean,
                        weightage_hint="High"
                    )
                )
        if not topic_objs:
            topic_objs = [TopicNode(id="top_all", name=subject_name, name_gu=subject_name, weightage_hint="High")]

        subject_obj = SubjectBlueprint(
            id="custom_subject_1",
            name=subject_name,
            name_gu=subject_name,
            default_question_count=question_count,
            marks_per_question=marks_per_q,
            topics=topic_objs
        )

        rules = ExamRuleConfig(
            negative_marking=negative_marks,
            marks_per_correct=marks_per_q,
            unattempted_penalty=0.0,
            duration_minutes=duration_minutes or max(15, question_count * 1),
            pass_percentage=40.0
        )

        bp = ExamBlueprint(
            exam_id=exam_id,
            title=title,
            title_gu=title,
            conducting_body="Candidate Custom Paper",
            notification_cycle="2026 Custom",
            version="1.0",
            stage="custom",
            total_questions=question_count,
            total_marks=float(question_count * marks_per_q),
            rules=rules,
            supported_languages=languages or ["gu", "en", "hi"],
            subjects=[subject_obj]
        )

        register_custom_blueprint(bp)
        return bp

    @staticmethod
    def get_topics_for_exam(exam_id: str) -> Dict[str, Any]:
        """Returns hierarchical topic tree for dropdown selection and guardrailing."""
        bp = get_blueprint(exam_id)
        if not bp:
            return {}

        taxonomy = {
            "exam_id": bp.exam_id,
            "title": bp.title,
            "subjects": []
        }

        for subj in bp.subjects:
            subj_data = {
                "id": subj.id,
                "name": subj.name,
                "name_gu": subj.name_gu,
                "default_question_count": subj.default_question_count,
                "topics": [t.model_dump() for t in subj.topics]
            }
            taxonomy["subjects"].append(subj_data)

        return taxonomy

    @staticmethod
    def create_question_allocation_plan(
        exam_id: str,
        mode: str = "official",
        target_total_questions: Optional[int] = None,
        subject_overrides: Optional[Dict[str, int]] = None,
        language: str = "gu",
        difficulty: str = "medium",
        chunk_size: int = DEFAULT_CHUNK_SIZE
    ) -> List[Dict[str, Any]]:
        """
        Calculates question distribution across subjects and splits into chunks for parallel worker workers.

        Returns a list of chunk execution tasks:
        [
            {
                "chunk_index": 0,
                "exam_id": "gpsc_class_1_2",
                "subject_id": "gujarat_history",
                "subject_name": "History of Gujarat and India",
                "topic_id": "solanki_dynasty",
                "topic_name": "Solanki & Vaghela Era",
                "count": 5,
                "marks_per_q": 1.0,
                "negative_marks": 0.33,
                "language": "gu",
                "difficulty": "medium"
            },
            ...
        ]
        """
        bp = get_blueprint(exam_id)
        if not bp:
            raise ValueError(f"Exam '{exam_id}' is not supported or blueprint not found.")

        # Determine subject counts
        subject_allocations: Dict[str, int] = {}

        if mode == "custom" and subject_overrides:
            for subj in bp.subjects:
                # Direct match
                if subj.id in subject_overrides:
                    subject_allocations[subj.id] = max(1, subject_overrides[subj.id])
                elif subj.name in subject_overrides:
                    subject_allocations[subj.id] = max(1, subject_overrides[subj.name])
                else:
                    # Case-insensitive or partial match
                    for k, v in subject_overrides.items():
                        if k.lower() in subj.id.lower() or k.lower() in subj.name.lower() or subj.name.lower() in k.lower():
                            subject_allocations[subj.id] = max(1, v)
                            break
            # If none matched, allocate to first subject
            if not subject_allocations and bp.subjects:
                first_subj = bp.subjects[0]
                first_val = next(iter(subject_overrides.values()), 10)
                subject_allocations[first_subj.id] = max(1, first_val)
        elif mode == "custom" and target_total_questions:
            # Hamilton-Hare Largest Remainder Proportional Apportionment:
            # Guarantees exact target question count distribution with zero drift and zero negative allocations.
            total_default = sum(s.default_question_count for s in bp.subjects) or 1
            quotas = []
            for subj in bp.subjects:
                exact_quota = (subj.default_question_count / total_default) * target_total_questions
                base_count = int(exact_quota)
                remainder = exact_quota - base_count
                quotas.append({
                    "subj_id": subj.id,
                    "default": subj.default_question_count,
                    "base": base_count,
                    "remainder": remainder
                })

            allocated = sum(q["base"] for q in quotas)
            needed = target_total_questions - allocated

            # Sort by remainder descending, tie-breaking by higher default weight
            quotas.sort(key=lambda x: (x["remainder"], x["default"]), reverse=True)
            for i in range(min(needed, len(quotas))):
                quotas[i]["base"] += 1

            for q in quotas:
                subject_allocations[q["subj_id"]] = q["base"]
        else:
            # Official blueprint pattern
            for subj in bp.subjects:
                subject_allocations[subj.id] = subj.default_question_count

        # Build chunk worker tasks
        tasks: List[Dict[str, Any]] = []
        chunk_index = 0

        for subj in bp.subjects:
            total_subj_questions = subject_allocations.get(subj.id, 0)
            if total_subj_questions <= 0:
                continue

            # Distribute across available topics in subject
            topics_list = subj.topics if subj.topics else [{"id": "general", "name": subj.name, "name_gu": subj.name_gu}]
            topic_count = len(topics_list)

            # Questions per topic
            base_q_per_topic = total_subj_questions // topic_count
            remainder = total_subj_questions % topic_count

            for t_idx, topic in enumerate(topics_list):
                q_for_topic = base_q_per_topic + (1 if t_idx < remainder else 0)
                if q_for_topic <= 0:
                    continue

                # Split this topic's questions into worker chunks of size `chunk_size`
                num_chunks = math.ceil(q_for_topic / chunk_size)
                remaining_for_topic = q_for_topic

                t_id = topic.id if hasattr(topic, "id") else topic.get("id", "general")
                t_name = topic.name if hasattr(topic, "name") else topic.get("name", subj.name)

                for c in range(num_chunks):
                    batch_count = min(chunk_size, remaining_for_topic)
                    tasks.append({
                        "chunk_index": chunk_index,
                        "exam_id": bp.exam_id,
                        "subject_id": subj.id,
                        "subject_name": subj.name,
                        "subject_name_gu": subj.name_gu,
                        "topic_id": t_id,
                        "topic_name": t_name,
                        "count": batch_count,
                        "marks_per_q": subj.marks_per_question,
                        "negative_marks": bp.rules.negative_marking,
                        "language": language,
                        "difficulty": difficulty
                    })
                    remaining_for_topic -= batch_count
                    chunk_index += 1

        logger.info(f"Planned {len(tasks)} parallel worker chunks for exam {exam_id} ({sum(t['count'] for t in tasks)} total questions).")
        return tasks

blueprint_service = BlueprintService()
