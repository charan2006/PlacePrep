"""Practice session routes."""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import get_current_user_id
from app.db.supabase import get_supabase_admin
from app.models.practice import (
    PracticeSession,
    PracticeSessionCreate,
    PracticeSessionUpdate,
    PracticeSubmit,
)
from app.models.question import QuestionResponse
from app.services.question_service import get_question_service

router = APIRouter(prefix="/practice", tags=["practice"])


@router.post("", response_model=PracticeSession)
async def create_practice_session(
    session: PracticeSessionCreate,
    user_id: UUID = Depends(get_current_user_id),
):
    """Create (or resume) a practice session for a question."""
    supabase = get_supabase_admin()
    question = await get_question_service().get_question(session.question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    # Resume an existing in-progress attempt instead of piling up sessions.
    existing_query = (
        supabase.table("practice_sessions")
        .select("*")
        .eq("user_id", str(user_id))
        .eq("question_id", str(session.question_id))
        .eq("status", "in-progress")
    )
    if session.module_id:
        existing_query = existing_query.eq("module_id", str(session.module_id))
    existing = existing_query.order("created_at", desc=True).limit(1).execute()
    if existing.data:
        return PracticeSession(**existing.data[0])

    data = session.model_dump(mode="json")
    data["user_id"] = str(user_id)
    data["status"] = "in-progress"

    result = supabase.table("practice_sessions").insert(data).execute()
    if not result.data:
        raise HTTPException(status_code=400, detail="Failed to create practice session")
    return PracticeSession(**result.data[0])


@router.get("/sessions", response_model=List[PracticeSession])
async def get_practice_sessions(
    user_id: UUID = Depends(get_current_user_id),
    question_id: Optional[UUID] = None,
    module_id: Optional[UUID] = None,
    limit: int = Query(50, le=100),
):
    """Get the current user's practice sessions."""
    query = (
        get_supabase_admin()
        .table("practice_sessions")
        .select("*")
        .eq("user_id", str(user_id))
    )
    if question_id:
        query = query.eq("question_id", str(question_id))
    if module_id:
        query = query.eq("module_id", str(module_id))

    result = query.order("created_at", desc=True).limit(limit).execute()
    return [PracticeSession(**s) for s in result.data]


@router.get("/sessions/{session_id}", response_model=PracticeSession)
async def get_practice_session(
    session_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
):
    """Get a specific practice session."""
    result = (
        get_supabase_admin()
        .table("practice_sessions")
        .select("*")
        .eq("id", str(session_id))
        .eq("user_id", str(user_id))
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Session not found")
    return PracticeSession(**result.data[0])


@router.put("/sessions/{session_id}", response_model=PracticeSession)
async def update_practice_session(
    session_id: UUID,
    updates: PracticeSessionUpdate,
    user_id: UUID = Depends(get_current_user_id),
):
    """Update a practice session (autosave code, status, etc.)."""
    supabase = get_supabase_admin()
    existing = (
        supabase.table("practice_sessions")
        .select("*")
        .eq("id", str(session_id))
        .eq("user_id", str(user_id))
        .execute()
    )
    if not existing.data:
        raise HTTPException(status_code=404, detail="Session not found")

    update_data = updates.model_dump(exclude_unset=True, mode="json")
    if update_data:
        result = (
            supabase.table("practice_sessions")
            .update(update_data)
            .eq("id", str(session_id))
            .execute()
        )
        if result.data:
            return PracticeSession(**result.data[0])

    return PracticeSession(**existing.data[0])


@router.post("/sessions/{session_id}/submit", response_model=QuestionResponse)
async def submit_practice_solution(
    session_id: UUID,
    submission: PracticeSubmit,
    user_id: UUID = Depends(get_current_user_id),
):
    """Run the submitted code against the question's test cases."""
    supabase = get_supabase_admin()
    question_service = get_question_service()

    session_result = (
        supabase.table("practice_sessions")
        .select("*")
        .eq("id", str(session_id))
        .eq("user_id", str(user_id))
        .execute()
    )
    if not session_result.data:
        raise HTTPException(status_code=404, detail="Session not found")

    session = PracticeSession(**session_result.data[0])
    question = await question_service.get_question(session.question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    test_results = await question_service.run_tests(
        question, submission.code, submission.language
    )
    passed_count = sum(1 for r in test_results if r.get("passed"))
    total_count = len(test_results)
    passed = total_count > 0 and passed_count == total_count
    execution_time = sum(r.get("execution_time_ms", 0) for r in test_results)
    memory_used = max((r.get("memory_used_mb", 0) for r in test_results), default=0)

    ai_feedback = await question_service.generate_feedback(
        question.id, submission.code, submission.language, test_results, passed
    )

    updates = {
        "user_code": submission.code,
        "language": submission.language,
        "status": "solved" if passed else "attempted",
        "passed_testcases": passed_count,
        "total_testcases": total_count,
        "test_results": test_results,
        "ai_feedback": ai_feedback,
        "time_spent_seconds": submission.time_spent_seconds,
    }
    supabase.table("practice_sessions").update(updates).eq("id", str(session_id)).execute()

    from app.services.progress_service import get_progress_service

    await get_progress_service().update_progress(
        user_id=user_id,
        topic=question.topic,
        subtopic=question.subtopic,
        attempted=True,
        solved=passed,
        time_seconds=submission.time_spent_seconds,
    )

    return QuestionResponse(
        passed=passed,
        passed_testcases=passed_count,
        total_testcases=total_count,
        test_results=test_results,
        execution_time_ms=execution_time,
        memory_used_mb=memory_used,
        ai_feedback=ai_feedback,
    )
