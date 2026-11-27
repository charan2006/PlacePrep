from fastapi import APIRouter, Depends, HTTPException, Query
from uuid import UUID
from typing import Optional, List
from app.db.supabase import get_supabase_admin
from app.models.question import Question, QuestionCreate, QuestionSubmit, QuestionResponse
from app.services.question_service import get_question_service
from app.services.ai_service import get_ai_service
from app.models.ai import QuestionGenerationRequest

router = APIRouter(prefix="/questions", tags=["questions"])


@router.get("", response_model=List[Question])
async def list_questions(
    company_id: Optional[UUID] = None,
    role_id: Optional[UUID] = None,
    topic: Optional[str] = None,
    difficulty: Optional[str] = Query(None, pattern="^(easy|medium|hard)$"),
    type: Optional[str] = Query(None, pattern="^(coding|system-design|behavioral|sql|mcq)$"),
    verified_only: bool = True,
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0)
):
    """List questions with filters."""
    service = get_question_service()
    questions = await service.list_questions(
        company_id=company_id,
        role_id=role_id,
        topic=topic,
        difficulty=difficulty,
        type=type,
        verified_only=verified_only,
        limit=limit,
        offset=offset
    )
    return questions


@router.get("/topics", response_model=List[str])
async def get_topics(company_id: Optional[UUID] = None):
    """Get distinct topics."""
    service = get_question_service()
    return await service.get_topics(company_id)


@router.get("/{question_id}", response_model=Question)
async def get_question(question_id: UUID):
    """Get question by ID."""
    service = get_question_service()
    question = await service.get_question(question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    return question


@router.get("/{question_id}/solution")
async def get_solution(question_id: UUID):
    """Get solution and explanation."""
    service = get_question_service()
    solution = await service.get_solution(question_id)
    if not solution:
        raise HTTPException(status_code=404, detail="Question not found")
    return solution


@router.post("/{question_id}/submit", response_model=QuestionResponse)
async def submit_solution(question_id: UUID, submission: QuestionSubmit):
    """Submit code solution."""
    service = get_question_service()
    try:
        return await service.submit_solution(question_id, submission.code, submission.language)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# Admin routes for question management
@router.post("", response_model=Question)
async def create_question(question: QuestionCreate):
    """Create a new question (admin)."""
    service = get_question_service()
    return await service.create_question(question)


@router.post("/generate", response_model=List[Question])
async def generate_questions(request: QuestionGenerationRequest):
    """Generate questions using AI (admin)."""
    service = get_question_service()
    return await service.generate_questions(request)