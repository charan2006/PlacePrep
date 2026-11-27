"""Mock exam routes."""
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_current_user_id
from app.models.exam import ExamAnswerSubmit, ExamAttempt, ExamResults, MockExam, MockExamCreate
from app.services.exam_service import get_exam_service

router = APIRouter(prefix="/exams", tags=["exams"])


@router.post("/generate", response_model=MockExam)
async def generate_exam(
    exam: MockExamCreate,
    user_id: UUID = Depends(get_current_user_id),
):
    """Generate a new mock exam for the current user."""
    try:
        return await get_exam_service().generate_exam(
            user_id=user_id,
            program_id=exam.program_id,
            time_limit_minutes=exam.time_limit_minutes,
            question_count=exam.question_count,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("", response_model=List[MockExam])
async def get_user_exams(user_id: UUID = Depends(get_current_user_id)):
    """Get all exams for the current user."""
    return await get_exam_service().get_user_exams(user_id)


@router.get("/{exam_id}")
async def get_exam(exam_id: UUID, user_id: UUID = Depends(get_current_user_id)):
    """Get exam details. Questions are only returned once the exam has started."""
    exam_service = get_exam_service()
    exam = await exam_service.get_exam(exam_id)
    if not exam or str(exam.user_id) != str(user_id):
        raise HTTPException(status_code=404, detail="Exam not found")

    if exam.status == "scheduled":
        return {"exam": exam, "questions": []}

    data = await exam_service.get_exam_with_questions(exam_id)
    if not data:
        raise HTTPException(status_code=404, detail="Exam not found")
    return data


@router.post("/{exam_id}/start", response_model=MockExam)
async def start_exam(exam_id: UUID, user_id: UUID = Depends(get_current_user_id)):
    """Start an exam."""
    exam = await get_exam_service().start_exam(exam_id, user_id)
    if not exam:
        raise HTTPException(status_code=400, detail="Cannot start exam")
    return exam


@router.post("/{exam_id}/submit", response_model=ExamAttempt)
async def submit_exam_answer(
    exam_id: UUID,
    attempt: ExamAnswerSubmit,
    user_id: UUID = Depends(get_current_user_id),
):
    """Submit an answer for one exam question."""
    try:
        return await get_exam_service().submit_answer(
            exam_id=exam_id,
            question_id=attempt.question_id,
            user_code=attempt.user_code,
            language=attempt.language,
            user_id=user_id,
            time_spent_seconds=attempt.time_spent_seconds,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{exam_id}/complete", response_model=ExamResults)
async def complete_exam(exam_id: UUID, user_id: UUID = Depends(get_current_user_id)):
    """Complete an exam and return results."""
    try:
        return await get_exam_service().complete_exam(exam_id, user_id)
    except PermissionError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{exam_id}/results", response_model=ExamResults)
async def get_exam_results(exam_id: UUID, user_id: UUID = Depends(get_current_user_id)):
    """Get results of a completed exam."""
    try:
        return await get_exam_service().get_results(exam_id, user_id)
    except PermissionError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
