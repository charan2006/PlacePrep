import re
from typing import Optional, List, Dict, Any
from uuid import UUID
from datetime import datetime, timedelta, timezone
from app.db.supabase import get_supabase_admin
from app.models.progress import UserProgress, ProgressSummary
import logging

logger = logging.getLogger(__name__)


def _parse_datetime(value: Any) -> datetime:
    """Parse a Supabase timestamp, tolerating any fractional-second length."""
    if isinstance(value, datetime):
        parsed = value
    elif not value:
        return datetime.now(timezone.utc)
    else:
        text = str(value).strip().replace("Z", "+00:00")
        match = re.search(r"\.(\d+)", text)
        if match and len(match.group(1)) not in (3, 6):
            digits = match.group(1).ljust(6, "0")[:6]
            text = text[: match.start(1)] + digits + text[match.end(1):]
        parsed = datetime.fromisoformat(text)
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


class ProgressService:
    def __init__(self):
        self.supabase = get_supabase_admin()

    async def update_progress(
        self,
        user_id: UUID,
        topic: str,
        subtopic: Optional[str] = None,
        attempted: bool = False,
        solved: bool = False,
        time_seconds: int = 0
    ) -> UserProgress:
        """Update user progress for a topic."""
        # Use empty string for NULL subtopic to match unique constraint
        subtopic_value = subtopic or ""

        # First, try to get existing progress
        existing = self.supabase.table("user_progress").select("*").eq("user_id", str(user_id)).eq("topic", topic).eq("subtopic", subtopic_value).execute()

        if existing.data:
            # Update existing record
            current = existing.data[0]
            new_attempted = current["questions_attempted"] + (1 if attempted else 0)
            new_solved = current["questions_solved"] + (1 if solved else 0)
            new_total_time = current["total_time_seconds"] + time_seconds
            new_avg_time = new_total_time / new_attempted if new_attempted > 0 else 0

            # Calculate mastery level
            if new_solved >= 20:
                mastery = "expert"
            elif new_solved >= 10:
                mastery = "proficient"
            elif new_solved >= 3:
                mastery = "learning"
            else:
                mastery = "novice"

            update_data = {
                "questions_attempted": new_attempted,
                "questions_solved": new_solved,
                "total_time_seconds": new_total_time,
                "avg_time_seconds": new_avg_time,
                "mastery_level": mastery,
                "last_practiced": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat()
            }

            result = self.supabase.table("user_progress").update(update_data).eq("id", current["id"]).execute()
        else:
            # Insert new record
            mastery = "novice"
            if solved:
                mastery = "learning"

            insert_data = {
                "user_id": str(user_id),
                "topic": topic,
                "subtopic": subtopic_value,
                "questions_attempted": 1 if attempted else 0,
                "questions_solved": 1 if solved else 0,
                "total_time_seconds": time_seconds,
                "avg_time_seconds": time_seconds if attempted else 0,
                "mastery_level": mastery,
                "last_practiced": datetime.now().isoformat()
            }

            result = self.supabase.table("user_progress").insert(insert_data).execute()

        if result.data:
            return UserProgress(**result.data[0])
        raise Exception("Failed to update progress")

    async def get_user_progress(self, user_id: UUID) -> List[Dict[str, Any]]:
        """Get all progress for a user."""
        result = self.supabase.table("user_progress").select("*").eq("user_id", str(user_id)).execute()
        return result.data

    async def get_topic_progress(self, user_id: UUID, topic: str) -> Optional[UserProgress]:
        """Get progress for a specific topic."""
        result = self.supabase.table("user_progress").select("*").eq("user_id", str(user_id)).eq("topic", topic).execute()
        if result.data:
            return UserProgress(**result.data[0])
        return None

    async def get_progress_summary(self, user_id: UUID) -> ProgressSummary:
        """Get comprehensive progress summary."""
        progress = await self.get_user_progress(user_id)

        total_attempted = sum(p["questions_attempted"] for p in progress)
        total_solved = sum(p["questions_solved"] for p in progress)

        # Calculate overall mastery
        mastery_order = {"novice": 0, "learning": 1, "proficient": 2, "expert": 3}
        avg_mastery = sum(mastery_order.get(p["mastery_level"], 0) for p in progress) / len(progress) if progress else 0
        overall_mastery = list(mastery_order.keys())[min(int(avg_mastery), 3)]

        # Topic breakdown
        topics = []
        for p in progress:
            mastery_pct = (p["questions_solved"] / p["questions_attempted"] * 100) if p["questions_attempted"] > 0 else 0
            topics.append({
                "topic": p["topic"],
                "subtopic": p.get("subtopic"),
                "questions_attempted": p["questions_attempted"],
                "questions_solved": p["questions_solved"],
                "mastery_level": p["mastery_level"],
                "mastery_percentage": round(mastery_pct, 1),
                "avg_time_seconds": p["avg_time_seconds"],
                "last_practiced": p["last_practiced"]
            })

        # Sort by mastery (weakest first)
        topics.sort(key=lambda x: mastery_order.get(x["mastery_level"], 0))

        # Weekly activity (last 8 weeks)
        weekly_activity = await self._get_weekly_activity(user_id)

        # Streaks
        streak_days = max((p.get("streak_days", 0) for p in progress), default=0)
        max_streak_days = max((p.get("max_streak_days", 0) for p in progress), default=0)

        return ProgressSummary(
            total_questions_attempted=total_attempted,
            total_questions_solved=total_solved,
            overall_mastery=overall_mastery,
            topics=topics,
            weekly_activity=weekly_activity,
            streak_days=streak_days,
            max_streak_days=max_streak_days
        )

    async def _get_weekly_activity(self, user_id: UUID) -> List[Dict[str, Any]]:
        """Get weekly activity for charts."""
        # Get practice sessions from last 8 weeks
        eight_weeks_ago = (datetime.now(timezone.utc) - timedelta(weeks=8)).isoformat()

        result = self.supabase.table("practice_sessions").select(
            "created_at, status, time_spent_seconds"
        ).eq("user_id", str(user_id)).gte("created_at", eight_weeks_ago).execute()

        # The report uses Monday–Sunday weeks in UTC, including across New Year.
        weekly = {}
        for session in result.data:
            day = _parse_datetime(session["created_at"]).astimezone(timezone.utc).date()
            monday = day - timedelta(days=day.weekday())
            if monday not in weekly:
                weekly[monday] = {
                    "week": monday.strftime("%G-W%V"), "week_start": monday.isoformat(),
                    "questions_attempted": 0, "questions_solved": 0,
                    "daily_solved": [0] * 7, "time_seconds": 0,
                }
            week = weekly[monday]
            week["questions_attempted"] += 1
            week["time_seconds"] += session.get("time_spent_seconds") or 0
            if session["status"] == "solved":
                week["questions_solved"] += 1
                week["daily_solved"][day.weekday()] += 1

        return [dict(week, time_hours=round(week["time_seconds"] / 3600, 1))
                for _, week in sorted(weekly.items())]

    async def get_weak_areas(self, user_id: UUID, limit: int = 5) -> List[Dict[str, Any]]:
        """Get user's weakest topics."""
        progress = await self.get_user_progress(user_id)

        # Filter to topics with attempts but low mastery
        weak = [
            p for p in progress
            if p["questions_attempted"] >= 1 and p["mastery_level"] in ["novice", "learning"]
        ]

        # Sort by mastery level then solve rate
        weak.sort(key=lambda x: (
            {"novice": 0, "learning": 1}.get(x["mastery_level"], 2),
            x["questions_solved"] / x["questions_attempted"] if x["questions_attempted"] > 0 else 0
        ))

        return weak[:limit]

    async def get_recommended_topics(
        self,
        user_id: UUID,
        target_topics: List[str],
        limit: int = 3
    ) -> List[str]:
        """Get recommended topics to practice next."""
        progress = await self.get_user_progress(user_id)
        progress_map = {f"{p['topic']}:{p.get('subtopic', '') or ''}": p for p in progress}

        recommendations = []
        for topic in target_topics:
            key = f"{topic}:"
            p = progress_map.get(key)
            if not p:
                recommendations.append(topic)
            elif p["mastery_level"] in ["novice", "learning"]:
                recommendations.append(topic)

        return recommendations[:limit]


# Singleton
_progress_service = None


def get_progress_service() -> ProgressService:
    global _progress_service
    if _progress_service is None:
        _progress_service = ProgressService()
    return _progress_service
