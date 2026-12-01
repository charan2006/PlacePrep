"""Mock exam business logic."""
import logging
import random
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

from app.db.supabase import get_supabase_admin
from app.models.exam import ExamAttempt, ExamResults, MockExam
from app.models.question import Question
from app.services.ai_service import get_ai_service
from app.services.progress_service import get_progress_service
from app.services.question_service import get_question_service

logger = logging.getLogger(__name__)


class ExamService:
    def __init__(self):
        self.supabase = get_supabase_admin()
        self.question_service = get_question_service()
        self.ai_service = get_ai_service()
        self.progress_service = get_progress_service()

    async def generate_exam(
        self,
        user_id: UUID,
        program_id: Optional[UUID] = None,
        time_limit_minutes: int = 120,
        question_count: int = 10,
    ) -> MockExam:
        """Create a mock exam calibrated to the user's progress."""
        progress = await self.progress_service.get_user_progress(user_id)

        company_id = None
        role_id = None
        topics: List[str] = []

        if program_id:
            from app.services.prep_service import get_prep_service

            prep_service = get_prep_service()
            program = await prep_service.get_program_by_id(program_id)
            if program and str(program.user_id) == str(user_id):
                company_id = program.company_id
                role_id = program.role_id
                modules = await prep_service.get_modules(program_id)
                for module in modules:
                    topics.extend(module.topics)
                topics = sorted(set(topics))

        candidates = await self._select_exam_questions(
            company_id=company_id,
            topics=topics,
            progress=progress,
            count=question_count,
        )

        # De-duplicate while preserving order, then top up with general questions.
        seen = set()
        selected: List[Question] = []
        for question in candidates:
            if question.id not in seen:
                seen.add(question.id)
                selected.append(question)
            if len(selected) >= question_count:
                break

        if len(selected) < question_count:
            extra = await self.question_service.list_questions(
                company_id=company_id,
                verified_only=True,
                limit=question_count * 3,
            )
            for question in extra:
                if question.id not in seen:
                    seen.add(question.id)
                    selected.append(question)
                if len(selected) >= question_count:
                    break

        if not selected:
            raise ValueError("No questions available. Seed the question bank first.")

        random.shuffle(selected)
        selected = selected[:question_count]
        question_ids = [str(q.id) for q in selected]

        data = {
            "program_id": str(program_id) if program_id else None,
            "time_limit_minutes": time_limit_minutes,
            "user_id": str(user_id),
            "questions": question_ids,
            "question_order": question_ids,
            "status": "scheduled",
        }

        result = self.supabase.table("mock_exams").insert(data).execute()
        if not result.data:
            raise RuntimeError("Failed to create exam")
        return MockExam(**result.data[0])

    async def get_exam(self, exam_id: UUID) -> Optional[MockExam]:
        result = (
            self.supabase.table("mock_exams").select("*").eq("id", str(exam_id)).execute()
        )
        if result.data:
            return MockExam(**result.data[0])
        return None

    async def get_exam_with_questions(self, exam_id: UUID) -> Optional[Dict[str, Any]]:
        exam = await self.get_exam(exam_id)
        if not exam:
            return None

        questions = []
        for question_id in exam.question_order:
            question = await self.question_service.get_question(question_id)
            if question:
                data = question.model_dump(mode="json")
                data.pop("solution", None)
                data.pop("explanation", None)
                questions.append(data)

        return {"exam": exam, "questions": questions}

    async def start_exam(self, exam_id: UUID, user_id: UUID) -> Optional[MockExam]:
        exam = await self.get_exam(exam_id)
        if not exam or str(exam.user_id) != str(user_id):
            return None
        if exam.status == "in-progress":
            return exam
        if exam.status != "scheduled":
            return None

        result = (
            self.supabase.table("mock_exams")
            .update(
                {
                    "status": "in-progress",
                    "started_at": datetime.now(timezone.utc).isoformat(),
                }
            )
            .eq("id", str(exam_id))
            .execute()
        )
        if result.data:
            return MockExam(**result.data[0])
        return None

    async def submit_answer(
        self,
        exam_id: UUID,
        question_id: UUID,
        user_code: str,
        language: str,
        user_id: UUID,
        time_spent_seconds: int = 0,
    ) -> ExamAttempt:
        exam = await self.get_exam(exam_id)
        if not exam or str(exam.user_id) != str(user_id):
            raise PermissionError("Exam not found")
        if exam.status != "in-progress":
            raise ValueError("Exam is not in progress")
        if question_id not in exam.questions:
            raise ValueError("Question does not belong to this exam")

        existing = (
            self.supabase.table("exam_attempts")
            .select("*")
            .eq("exam_id", str(exam_id))
            .eq("question_id", str(question_id))
            .execute()
        )
        if existing.data:
            raise ValueError("Question already submitted")

        question = await self.question_service.get_question(question_id)
        if not question:
            raise ValueError("Question not found")

        test_results = await self.question_service.run_tests(question, user_code, language)
        passed_count = sum(1 for r in test_results if r.get("passed"))
        total_count = len(test_results)
        passed = total_count > 0 and passed_count == total_count

        data = {
            "exam_id": str(exam_id),
            "question_id": str(question_id),
            "user_code": user_code,
            "language": language,
            "passed": passed,
            "passed_testcases": passed_count,
            "total_testcases": total_count,
            "test_results": test_results,
            "time_spent_seconds": time_spent_seconds,
        }
        result = self.supabase.table("exam_attempts").insert(data).execute()
        if not result.data:
            raise RuntimeError("Failed to save attempt")
        return ExamAttempt(**result.data[0])

    async def complete_exam(self, exam_id: UUID, user_id: UUID) -> ExamResults:
        exam = await self.get_exam(exam_id)
        if not exam or str(exam.user_id) != str(user_id):
            raise PermissionError("Exam not found")
        if exam.status == "completed":
            return await self.get_results(exam_id, user_id)
        if exam.status != "in-progress":
            raise ValueError("Exam is not in progress")

        attempts_result = (
            self.supabase.table("exam_attempts")
            .select("*")
            .eq("exam_id", str(exam_id))
            .execute()
        )
        attempts = [ExamAttempt(**a) for a in attempts_result.data]

        total_questions = len(exam.questions)
        passed_questions = sum(1 for a in attempts if a.passed)

        topic_scores: Dict[str, Dict[str, int]] = {}
        for attempt in attempts:
            question = await self.question_service.get_question(attempt.question_id)
            if not question:
                continue
            topic_scores.setdefault(question.topic, {"passed": 0, "total": 0})
            topic_scores[question.topic]["total"] += 1
            if attempt.passed:
                topic_scores[question.topic]["passed"] += 1

        topic_percentages = {
            topic: round(data["passed"] / data["total"] * 100, 1)
            for topic, data in topic_scores.items()
            if data["total"] > 0
        }
        overall_score = (
            round(passed_questions / total_questions * 100, 1) if total_questions else 0.0
        )

        feedback_data = await self.ai_service.generate_exam_feedback(
            {
                "overall_score": overall_score,
                "topic_scores": topic_percentages,
                "passed_questions": passed_questions,
                "total_questions": total_questions,
                "attempts": [a.model_dump(mode="json") for a in attempts],
            }
        )

        self.supabase.table("mock_exams").update(
            {
                "status": "completed",
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "score": topic_percentages,
                "overall_score": overall_score,
                "feedback": feedback_data.get("feedback", ""),
            }
        ).eq("id", str(exam_id)).execute()

        for attempt in attempts:
            question = await self.question_service.get_question(attempt.question_id)
            if question:
                await self.progress_service.update_progress(
                    user_id=user_id,
                    topic=question.topic,
                    subtopic=question.subtopic,
                    attempted=True,
                    solved=attempt.passed,
                    time_seconds=attempt.time_spent_seconds,
                )

        return ExamResults(
            exam_id=exam_id,
            overall_score=overall_score,
            topic_scores=topic_percentages,
            total_questions=total_questions,
            passed_questions=passed_questions,
            time_taken_minutes=self._time_taken_minutes(exam),
            feedback=feedback_data.get("feedback", ""),
            strengths=feedback_data.get("strengths", []),
            weaknesses=feedback_data.get("weaknesses", []),
            recommendations=feedback_data.get("recommendations", []),
        )

    async def get_results(self, exam_id: UUID, user_id: UUID) -> ExamResults:
        """Reconstruct results for an already completed exam."""
        exam = await self.get_exam(exam_id)
        if not exam or str(exam.user_id) != str(user_id):
            raise PermissionError("Exam not found")
        if exam.status != "completed":
            raise ValueError("Exam not completed")

        attempts_result = (
            self.supabase.table("exam_attempts")
            .select("*")
            .eq("exam_id", str(exam_id))
            .execute()
        )
        attempts = [ExamAttempt(**a) for a in attempts_result.data]
        topic_scores = {k: float(v) for k, v in (exam.score or {}).items()}
        passed_questions = sum(1 for a in attempts if a.passed)

        strengths = [t for t, s in topic_scores.items() if s >= 80]
        weaknesses = [t for t, s in topic_scores.items() if s < 60]
        recommendations = [
            f"Practice more {topic.replace('-', ' ')} problems" for topic in weaknesses
        ]

        return ExamResults(
            exam_id=exam_id,
            overall_score=float(exam.overall_score or 0),
            topic_scores=topic_scores,
            total_questions=len(exam.questions),
            passed_questions=passed_questions,
            time_taken_minutes=self._time_taken_minutes(exam),
            feedback=exam.feedback or "",
            strengths=strengths,
            weaknesses=weaknesses,
            recommendations=recommendations,
        )

    async def get_user_exams(self, user_id: UUID) -> List[MockExam]:
        result = (
            self.supabase.table("mock_exams")
            .select("*")
            .eq("user_id", str(user_id))
            .order("created_at", desc=True)
            .execute()
        )
        return [MockExam(**e) for e in result.data]

    @staticmethod
    def _time_taken_minutes(exam: MockExam) -> float:
        if not exam.started_at:
            return 0.0
        end = exam.completed_at or datetime.now(timezone.utc)
        if exam.started_at.tzinfo is None:
            started = exam.started_at.replace(tzinfo=timezone.utc)
        else:
            started = exam.started_at
        return round(max((end - started).total_seconds(), 0) / 60, 1)

    async def _select_exam_questions(
        self,
        company_id: Optional[UUID],
        topics: List[str],
        progress: List[Dict[str, Any]],
        count: int,
    ) -> List[Question]:
        """Select questions calibrated to the user's mastery (40/40/20 mix)."""
        mastery = {p["topic"]: p.get("mastery_level", "novice") for p in progress}
        selected: List[Question] = []

        current_count = max(int(count * 0.4), 1)
        stretch_count = max(int(count * 0.4), 1)
        review_count = max(count - current_count - stretch_count, 1)

        async def fetch(topic: Optional[str], difficulty: str, limit: int) -> List[Question]:
            questions = await self.question_service.list_questions(
                company_id=company_id,
                topic=topic,
                difficulty=difficulty,
                verified_only=True,
                limit=limit,
            )
            if not questions and company_id:
                questions = await self.question_service.list_questions(
                    topic=topic,
                    difficulty=difficulty,
                    verified_only=True,
                    limit=limit,
                )
            if not questions and topic:
                # Topic known but nothing verified for it yet: fall back to the
                # difficulty rather than leaving a hole in the exam.
                questions = await self.question_service.list_questions(
                    difficulty=difficulty,
                    verified_only=True,
                    limit=limit,
                )
            return questions

        if not topics:
            # The Exams page generates without a program_id, so `topics` is
            # empty and the loop below never runs — every exam used to degrade
            # to "latest verified questions" with no difficulty balance.
            mastered = sum(
                1 for p in progress
                if p.get("mastery_level") in ("proficient", "expert")
            )
            strong = bool(progress) and mastered >= max(1, len(progress) // 2)
            mix = (
                [("medium", current_count), ("hard", stretch_count), ("easy", review_count)]
                if strong
                else [("easy", current_count), ("medium", stretch_count), ("medium", review_count)]
            )
            for difficulty, limit in mix:
                selected.extend(await fetch(None, difficulty, limit))
                if len(selected) >= count * 2:
                    break
            return selected

        for topic in topics:
            level = mastery.get(topic, "novice")
            difficulties = (
                [("easy", current_count), ("medium", stretch_count), ("easy", review_count)]
                if level in ("novice", "learning")
                else [("medium", current_count), ("hard", stretch_count), ("easy", review_count)]
            )
            for difficulty, limit in difficulties:
                selected.extend(await fetch(topic, difficulty, limit))

        return selected


_exam_service: Optional[ExamService] = None


def get_exam_service() -> ExamService:
    global _exam_service
    if _exam_service is None:
        _exam_service = ExamService()
    return _exam_service
