"""Progress tracking routes."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import get_current_user_id
from app.models.progress import ProgressSummary
from app.services.progress_service import get_progress_service

router = APIRouter(prefix="/progress", tags=["progress"])


@router.get("", response_model=ProgressSummary)
async def get_progress_summary(user_id: UUID = Depends(get_current_user_id)):
    """Get a comprehensive progress summary."""
    return await get_progress_service().get_progress_summary(user_id)


@router.get("/weak-areas")
async def get_weak_areas(
    user_id: UUID = Depends(get_current_user_id),
    limit: int = Query(5, ge=1, le=20),
):
    """Get the user's weakest topics."""
    return await get_progress_service().get_weak_areas(user_id, limit)


@router.get("/recommendations")
async def get_recommendations(
    topics: str,
    user_id: UUID = Depends(get_current_user_id),
    limit: int = Query(3, ge=1, le=10),
):
    """Get recommended topics to practice next."""
    topic_list = [topic.strip() for topic in topics.split(",") if topic.strip()]
    return await get_progress_service().get_recommended_topics(user_id, topic_list, limit)


@router.get("/topic/{topic}")
async def get_topic_progress(topic: str, user_id: UUID = Depends(get_current_user_id)):
    """Get progress for a specific topic."""
    progress = await get_progress_service().get_topic_progress(user_id, topic)
    if not progress:
        raise HTTPException(status_code=404, detail="No progress for this topic")
    return progress
