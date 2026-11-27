from typing import Optional, List, Dict, Any, Iterable
from uuid import UUID
from datetime import datetime, timezone
from app.db.supabase import get_supabase_admin
from app.models.prep_program import PrepModule, PrepModuleCreate, PrepProgram, PrepProgramCreate
from app.models.profile import Profile
from app.models.company import Company, Role
from app.services.ai_service import get_ai_service
from app.models.ai import ResumeAnalysis, JDAnalysis
import logging

logger = logging.getLogger(__name__)


class PrepProgramService:
    def __init__(self):
        self.supabase = get_supabase_admin()

    async def create_program(
        self,
        user_id: UUID,
        program: PrepProgramCreate,
        *,
        create_modules: bool = True,
        weekly_plans: Optional[List[Dict[str, Any]]] = None,
    ) -> PrepProgram:
        """Create a new prep program. Multiple programs can stay active.

        When weekly_plans is provided, modules are bulk-inserted with content
        in a single request (avoids the 60s timeout from N sequential inserts).
        """
        data = program.model_dump(mode="json")
        # Strip free-text helpers that are not columns on prep_programs
        data.pop("company_name", None)
        data.pop("role_title", None)
        data["user_id"] = str(user_id)
        data["status"] = "active"
        data["current_week"] = 1

        result = self.supabase.table("prep_programs").insert(data).execute()
        if not result.data:
            raise Exception("Failed to create prep program")

        program_obj = PrepProgram(**result.data[0])
        if weekly_plans:
            await self._bulk_create_modules(program_obj.id, weekly_plans)
        elif create_modules:
            await self._create_modules(program_obj.id, program.total_weeks)
        return program_obj

    async def _bulk_create_modules(
        self, program_id: UUID, weekly_plans: List[Dict[str, Any]]
    ) -> List[PrepModule]:
        """Insert all week modules with full content in one request."""
        rows: List[Dict[str, Any]] = []
        for i, week_plan in enumerate(weekly_plans):
            week_num = int(week_plan.get("week_number") or (i + 1))
            rows.append(
                {
                    "program_id": str(program_id),
                    "week_number": week_num,
                    "status": "in-progress" if week_num == 1 else "locked",
                    "title": week_plan.get("title", f"Week {week_num}"),
                    "description": week_plan.get("description", ""),
                    "topics": week_plan.get("topics", []),
                    "learning_objectives": week_plan.get("learning_objectives", []),
                    "estimated_hours": week_plan.get("estimated_hours", 10),
                }
            )
        if not rows:
            return []
        created = self.supabase.table("prep_modules").insert(rows).execute()
        return [PrepModule(**row) for row in (created.data or [])]

    async def list_programs(self, user_id: UUID) -> List[PrepProgram]:
        """List the user's programs and their own targets (newest first)."""
        result = (
            self.supabase.table("prep_programs")
            .select("*,company:companies(name),role:roles(title)")
            .eq("user_id", str(user_id))
            .order("created_at", desc=True)
            .execute()
        )
        return [PrepProgram(**row, company_name=(row.get("company") or {}).get("name"),
                            role_title=(row.get("role") or {}).get("title"))
                for row in result.data or []]

    def delete_program(self, program_id: UUID, user_id: UUID) -> bool:
        result = (
            self.supabase.table("prep_programs").delete()
            .eq("id", str(program_id)).eq("user_id", str(user_id)).execute()
        )
        return bool(result.data)

    async def get_program(
        self,
        user_id: UUID,
        program_id: Optional[UUID] = None,
    ) -> Optional[PrepProgram]:
        """Get a specific program, or the user's most recent active one."""
        if program_id:
            program = await self.get_program_by_id(program_id)
            if not program or str(program.user_id) != str(user_id):
                return None
            return program

        result = (
            self.supabase.table("prep_programs")
            .select("*")
            .eq("user_id", str(user_id))
            .eq("status", "active")
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        if result.data:
            return PrepProgram(**result.data[0])

        # Fall back to any program (e.g. all completed)
        result = (
            self.supabase.table("prep_programs")
            .select("*")
            .eq("user_id", str(user_id))
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        if result.data:
            return PrepProgram(**result.data[0])
        return None

    async def get_program_by_id(self, program_id: UUID) -> Optional[PrepProgram]:
        """Get prep program by ID."""
        result = self.supabase.table("prep_programs").select("*").eq("id", str(program_id)).execute()
        if result.data:
            return PrepProgram(**result.data[0])
        return None

    async def update_program(self, program_id: UUID, updates: Dict[str, Any]) -> Optional[PrepProgram]:
        """Update prep program."""
        result = self.supabase.table("prep_programs").update(updates).eq("id", str(program_id)).execute()
        if result.data:
            return PrepProgram(**result.data[0])
        return None

    async def get_modules(self, program_id: UUID) -> List[PrepModule]:
        """Get all modules for a program."""
        result = self.supabase.table("prep_modules").select("*").eq("program_id", str(program_id)).order("week_number").execute()
        return [PrepModule(**m) for m in result.data]

    async def get_module(self, module_id: UUID) -> Optional[PrepModule]:
        """Get a specific module."""
        result = self.supabase.table("prep_modules").select("*").eq("id", str(module_id)).execute()
        if result.data:
            return PrepModule(**result.data[0])
        return None

    async def get_module_with_questions(self, module_id: UUID) -> Optional[Dict[str, Any]]:
        """Get module with its questions (lazy-links from Supabase if empty)."""
        module = await self.get_module(module_id)
        if not module:
            return None

        questions = await self._load_linked_questions(module_id)
        if not questions:
            # Real-time backfill: fetch company/role/topic-matched rows from Supabase
            questions = await self._backfill_module_questions(module)

        return {
            "module": module,
            "questions": questions,
        }

    async def _load_linked_questions(self, module_id: UUID) -> List[Dict[str, Any]]:
        result = (
            self.supabase.table("module_questions")
            .select("*, questions(*)")
            .eq("module_id", str(module_id))
            .order("order_index")
            .execute()
        )
        return [r["questions"] for r in result.data if r.get("questions")]

    async def _backfill_module_questions(self, module: PrepModule) -> List[Dict[str, Any]]:
        """AI-generate + link questions when a module has none attached."""
        try:
            program = await self.get_program_by_id(module.program_id)
            if not program:
                return []
            experience_level = None
            try:
                prof = (
                    self.supabase.table("profiles")
                    .select("experience_level")
                    .eq("id", str(program.user_id))
                    .limit(1)
                    .execute()
                )
                if prof.data:
                    experience_level = prof.data[0].get("experience_level")
            except Exception:
                experience_level = None

            week_plan = {
                "topics": module.topics or [],
                "title": module.title,
                "question_counts": {},
            }
            # AI analyses company/role/difficulty for this week's topics
            pool = await self._fetch_plan_questions(
                [week_plan],
                company_id=program.company_id,
                role_id=program.role_id,
                experience_level=experience_level,
            )
            await self._assign_questions_to_module(
                module.id,
                week_plan,
                program.company_id,
                program.role_id,
                experience_level=experience_level,
                question_pool=pool,
            )
            return await self._load_linked_questions(module.id)
        except Exception as exc:
            logger.warning("Module question backfill failed: %s", exc)
            return []

    async def _assign_questions_to_module(
        self,
        module_id: UUID,
        week_plan: Dict,
        company_id: UUID,
        role_id: UUID,
        experience_level: Optional[str] = None,
        question_pool: Optional[List[Dict[str, Any]]] = None,
    ):
        """Assign topic-matched questions fetched live from Supabase.

        Ranking: company+role match → company → role → preferred difficulty → topic.
        Never uses a local question bank; never pads with off-topic filler.
        """
        from app.services.topic_bank import normalize_topic, topic_aliases_for

        question_counts = week_plan.get("question_counts", {})
        raw_topics = week_plan.get("topics", [])
        topics = [t for t in raw_topics if t]
        if not topics:
            title = (week_plan.get("title") or "").lower()
            for key in (
                "linux",
                "networking",
                "sql",
                "system-design",
                "behavioral",
                "databases",
                "devops",
                "oop",
                "git",
                "arrays",
                "javascript",
                "java",
                "react",
            ):
                if key in title or key.replace("-", " ") in title:
                    topics = [key]
                    break
        if not topics:
            topics = ["arrays"]

        difficulties = ["easy", "medium", "hard"]
        try:
            from app.services.research_service import DIFFICULTY_BY_EXPERIENCE

            difficulties = DIFFICULTY_BY_EXPERIENCE.get(
                experience_level or "fresher", difficulties
            )
        except Exception:
            pass
        preferred_difficulties = list(dict.fromkeys(difficulties))

        existing = (
            self.supabase.table("module_questions")
            .select("question_id")
            .eq("module_id", str(module_id))
            .execute()
        )
        assigned = {row["question_id"] for row in existing.data}
        order = len(assigned)
        pending_links: List[Dict[str, Any]] = []

        def _link(question_id: str) -> None:
            nonlocal order
            if question_id in assigned:
                return
            pending_links.append(
                {
                    "module_id": str(module_id),
                    "question_id": question_id,
                    "order_index": order,
                    "is_required": True,
                }
            )
            assigned.add(question_id)
            order += 1

        def _flush_links() -> None:
            if not pending_links:
                return
            try:
                self.supabase.table("module_questions").insert(pending_links).execute()
            except Exception as exc:
                logger.warning("Bulk module_questions insert failed: %s", exc)
                for row in pending_links:
                    try:
                        self.supabase.table("module_questions").insert(row).execute()
                    except Exception as inner:
                        logger.debug("Link insert failed: %s", inner)
            pending_links.clear()

        # Ensure we have a live pool (Supabase-only). If none passed, fetch for this week.
        if question_pool is None:
            week_modules = [week_plan]
            question_pool = await self._fetch_plan_questions(
                week_modules,
                company_id=company_id,
                role_id=role_id,
                experience_level=experience_level,
            )

        company_s = str(company_id)
        role_s = str(role_id)

        def _allowed_for(topic: str) -> set:
            key = normalize_topic(topic) or topic
            return {
                key,
                topic,
                normalize_topic(topic),
                *topic_aliases_for(topic),
                *topic_aliases_for(key),
            }

        def _topic_match(row: Dict[str, Any], allowed: set) -> bool:
            q_raw = (row.get("topic") or "").strip().lower()
            q_topic = normalize_topic(row.get("topic") or "")
            return q_topic in allowed or q_raw in allowed

        def _rank(row: Dict[str, Any], allowed: set) -> tuple:
            """Lower tuple sorts first: company+role > company > role > difficulty > generic."""
            is_company = 0 if str(row.get("company_id") or "") == company_s else 1
            is_role = 0 if str(row.get("role_id") or "") == role_s else 1
            diff = row.get("difficulty") or ""
            try:
                d_rank = preferred_difficulties.index(diff)
            except ValueError:
                d_rank = len(preferred_difficulties)
            # Prefer role-scoped over pure company when both match difficulty similarly
            return (is_company, is_role, d_rank)

        for topic in topics:
            key = normalize_topic(topic) or topic
            count = int(question_counts.get(topic, question_counts.get(key, 4)) or 4)
            allowed = _allowed_for(topic)
            picked = 0
            seen_ids: set = set()

            candidates = [r for r in (question_pool or []) if _topic_match(r, allowed)]
            # Deduplicate by id
            uniq: Dict[str, Dict[str, Any]] = {}
            for row in candidates:
                qid = row.get("id")
                if qid and qid not in uniq:
                    uniq[qid] = row
            ordered_rows = sorted(uniq.values(), key=lambda r: _rank(r, allowed))

            for question in ordered_rows:
                if picked >= count:
                    break
                qid = question.get("id")
                if not qid or qid in assigned or qid in seen_ids:
                    continue
                _link(qid)
                seen_ids.add(qid)
                picked += 1

        _flush_links()

    async def complete_module(self, module_id: UUID, user_id: UUID) -> Optional[PrepModule]:
        """Mark a module as completed and unlock the next week."""
        module = await self.get_module(module_id)
        if not module:
            return None

        program = await self.get_program_by_id(module.program_id)
        if not program or str(program.user_id) != str(user_id):
            raise PermissionError("Unauthorized")
        if module.status == "locked":
            raise ValueError("Module is locked")

        result = (
            self.supabase.table("prep_modules")
            .update(
                {
                    "status": "completed",
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                }
            )
            .eq("id", str(module_id))
            .execute()
        )
        if not result.data:
            return None

        updated_module = PrepModule(**result.data[0])
        next_week = module.week_number + 1

        next_result = (
            self.supabase.table("prep_modules")
            .update({"status": "in-progress"})
            .eq("program_id", str(module.program_id))
            .eq("week_number", next_week)
            .execute()
        )
        if next_result.data:
            await self.update_program(module.program_id, {"current_week": next_week})
        else:
            await self.update_program(module.program_id, {"status": "completed"})

        return updated_module

    async def generate_personalized_program(
        self,
        user_id: UUID,
        profile: Profile,
        company: Company,
        role: Role,
        resume_analysis: ResumeAnalysis,
        jd_analysis: JDAnalysis,
        total_weeks: int = 8
    ) -> PrepProgram:
        """Generate AI-powered personalized prep program.

        Plan is grounded in company, role, experience level, JD, and
        candidate skill level (resume analysis).
        """
        plan = await get_ai_service().generate_prep_plan(
            resume_analysis=resume_analysis,
            jd_analysis=jd_analysis,
            company_id=company.id,
            role_id=role.id,
            total_weeks=total_weeks,
            company_name=company.name,
            company_known_topics=company.known_topics,
            role_title=role.title,
            role_level=role.level,
            role_focus_areas=role.focus_areas,
            experience_level=profile.experience_level or jd_analysis.experience_level,
            jd_text=profile.jd_text,
            resume_text=profile.resume_text,
        )

        modules = plan.get("weekly_plan", [])

        # Create program + all week modules with content in 2 requests
        program_data = PrepProgramCreate(
            company_id=company.id,
            role_id=role.id,
            total_weeks=total_weeks,
            focus_areas=plan.get("focus_areas", {}),
            generated_by="ai",
        )
        program = await self.create_program(
            user_id,
            program_data,
            create_modules=False,
            weekly_plans=modules,
        )

        # Fetch live Supabase questions only (company + role + topic + difficulty)
        topic_pool = await self._fetch_plan_questions(
            modules,
            company_id=company.id,
            role_id=role.id,
            experience_level=profile.experience_level,
        )
        if not topic_pool:
            # Both AI and the verified-question lookup came up empty. The plan
            # is already saved; empty modules can backfill when opened later.
            return program

        module_rows = (
            self.supabase.table("prep_modules")
            .select("id, week_number")
            .eq("program_id", str(program.id))
            .execute()
        )
        by_week = {
            int(row["week_number"]): UUID(str(row["id"]))
            for row in (module_rows.data or [])
        }

        for i, week_plan in enumerate(modules):
            week_num = int(week_plan.get("week_number") or (i + 1))
            module_id = by_week.get(week_num)
            if not module_id:
                module = await self._get_or_create_module(program.id, week_num, week_plan)
                module_id = module.id
            await self._assign_questions_to_module(
                module_id,
                week_plan,
                company.id,
                role.id,
                experience_level=profile.experience_level,
                question_pool=topic_pool,
            )

        return program

    async def _fetch_plan_questions(
        self,
        modules: List[Dict[str, Any]],
        company_id: UUID,
        role_id: UUID,
        experience_level: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """AI-driven question source.

        1. LLM analyses company + role + difficulty and generates questions.
        2. Rows are persisted to Supabase only so modules can link them (FK).
        3. Returns those company/role-scoped rows (with ids) for assignment.
        """
        from app.services.topic_bank import normalize_topic, topic_aliases_for

        topics: List[str] = []
        for week in modules:
            for topic in week.get("topics", []) or []:
                if topic and topic not in topics:
                    topics.append(topic)
        if not topics:
            topics = ["arrays", "system-design", "behavioral"]

        filter_topics: List[str] = []
        for t in topics:
            for name in {t, normalize_topic(t), *topic_aliases_for(t)}:
                if name and name not in filter_topics:
                    filter_topics.append(name)

        company_row = (
            self.supabase.table("companies")
            .select("*")
            .eq("id", str(company_id))
            .limit(1)
            .execute()
        )
        role_row = (
            self.supabase.table("roles")
            .select("*")
            .eq("id", str(role_id))
            .limit(1)
            .execute()
        )
        if not company_row.data or not role_row.data:
            logger.error("Cannot AI-generate questions: company/role not found")
            return []

        from app.models.company import Company, Role
        from app.services.research_service import get_research_service

        company = Company(**company_row.data[0])
        role = Role(**role_row.data[0])
        research = get_research_service()

        # Primary path: AI analyses company/role/difficulty and emits questions.
        ai_rows = await research.generate_questions_via_ai(
            company=company,
            role=role,
            experience_level=experience_level,
            weekly_plan=modules,
        )

        # Retain target-specific generated rows, even if a later batch failed.
        rows: List[Dict[str, Any]] = [
            r
            for r in ai_rows
            if str(r.get("company_id") or "") == str(company_id)
            and str(r.get("role_id") or "") == str(role_id)
        ]

        # Supplement even partial AI results. Fetch the verified bank once per
        # plan, rather than querying every topic/difficulty combination per week.
        by_id = {r['id']: r for r in rows if r.get('id')}
        try:
            result = (
                self.supabase.table("questions")
                .select("id, topic, difficulty, company_id, role_id, title, type")
                .eq("verified", True)
                .in_("topic", filter_topics)
                .limit(1000)
                .execute()
            )
            for r in result.data or []:
                by_id.setdefault(r['id'], r)
        except Exception as exc:
            logger.warning("Fallback question fetch failed: %s", exc)
        return list(by_id.values())

    async def _create_modules(self, program_id: UUID, total_weeks: int):
        """Create empty modules for each week."""
        for week in range(1, total_weeks + 1):
            status = "in-progress" if week == 1 else "locked"
            module_data = PrepModuleCreate(
                program_id=program_id,
                week_number=week,
                title=f"Week {week}",
                description="",
                topics=[],
                learning_objectives=[],
                estimated_hours=10
            )
            data = module_data.model_dump(mode="json")
            data["status"] = status
            self.supabase.table("prep_modules").insert(data).execute()

    async def _get_or_create_module(self, program_id: UUID, week_number: int, week_plan: Dict) -> PrepModule:
        """Get an existing module and apply AI-generated content, or create it."""
        result = (
            self.supabase.table("prep_modules")
            .select("*")
            .eq("program_id", str(program_id))
            .eq("week_number", week_number)
            .execute()
        )

        updates = {
            "title": week_plan.get("title", f"Week {week_number}"),
            "description": week_plan.get("description", ""),
            "topics": week_plan.get("topics", []),
            "learning_objectives": week_plan.get("learning_objectives", []),
            "estimated_hours": week_plan.get("estimated_hours", 10),
        }

        if result.data:
            module = PrepModule(**result.data[0])
            updated = (
                self.supabase.table("prep_modules")
                .update(updates)
                .eq("id", str(module.id))
                .execute()
            )
            return PrepModule(**updated.data[0]) if updated.data else module

        insert_data = {
            "program_id": str(program_id),
            "week_number": week_number,
            "status": "in-progress" if week_number == 1 else "locked",
            **updates,
        }
        created = self.supabase.table("prep_modules").insert(insert_data).execute()
        return PrepModule(**created.data[0])


# Singleton
_prep_service = None


def get_prep_service() -> PrepProgramService:
    global _prep_service
    if _prep_service is None:
        _prep_service = PrepProgramService()
    return _prep_service
