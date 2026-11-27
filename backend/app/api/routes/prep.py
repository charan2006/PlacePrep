"""Personalized prep program routes."""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response

from app.api.deps import get_current_user_id
from app.db.supabase import get_supabase_admin
from app.models.ai import JDAnalysis, ResumeAnalysis
from app.models.company import Company, Role
from app.models.prep_program import PrepModule, PrepProgram, PrepProgramCreate
from app.models.profile import Profile
from app.services.ai_service import get_ai_service
from app.services.prep_service import get_prep_service
from app.services.research_service import get_research_service

router = APIRouter(prefix="/prep", tags=["prep"])


async def _get_owned_program(program_id: UUID, user_id: UUID) -> PrepProgram:
    program = await get_prep_service().get_program_by_id(program_id)
    if not program or str(program.user_id) != str(user_id):
        raise HTTPException(status_code=404, detail="Program not found")
    return program


async def _resolve_targets(
    program: PrepProgramCreate,
    profile: Profile,
) -> tuple[Company, Role]:
    """Resolve company/role from IDs or free-text names (research-backed)."""
    admin = get_supabase_admin()

    company_id = program.company_id or (
        UUID(profile.target_company) if profile.target_company else None
    )
    role_id = program.role_id or (UUID(profile.target_role) if profile.target_role else None)
    company_name = program.company_name
    role_title = program.role_title

    company: Optional[Company] = None
    if company_id:
        company_result = (
            admin.table("companies").select("*").eq("id", str(company_id)).execute()
        )
        if company_result.data:
            company = Company(**company_result.data[0])

    if not company and company_name:
        try:
            company, _, _ = await get_research_service().resolve_company(company_name)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not company:
        raise HTTPException(
            status_code=400,
            detail="Set a target company and role before generating a plan",
        )

    role: Optional[Role] = None
    if role_id:
        role_result = admin.table("roles").select("*").eq("id", str(role_id)).execute()
        if role_result.data and str(role_result.data[0]["company_id"]) == str(company.id):
            role = Role(**role_result.data[0])

    if not role and role_title:
        try:
            role = await get_research_service().resolve_role(
                company_id=company.id,
                title=role_title,
                experience_level=profile.experience_level,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not role:
        raise HTTPException(
            status_code=400,
            detail="Set a target company and role before generating a plan",
        )

    return company, role


@router.post("/generate", response_model=PrepProgram)
async def generate_prep_program(
    program: Optional[PrepProgramCreate] = None,
    user_id: UUID = Depends(get_current_user_id),
):
    """Generate a personalized prep program based on the user's profile."""
    return await generate_for_user(user_id, program or PrepProgramCreate())


async def generate_for_user(user_id: UUID, program: PrepProgramCreate):
    admin = get_supabase_admin()

    profile_result = (
        admin.table("profiles").select("*").eq("id", str(user_id)).execute()
    )
    if not profile_result.data:
        raise HTTPException(status_code=404, detail="Profile not found")
    profile = Profile(**profile_result.data[0])

    company, role = await _resolve_targets(program, profile)

    resume_analysis = (
        await get_ai_service().analyze_resume(profile.resume_text)
        if profile.resume_text
        else None
    )
    jd_analysis = (
        await get_ai_service().analyze_jd(profile.jd_text) if profile.jd_text else None
    )

    resume_analysis = resume_analysis or ResumeAnalysis(
        skills=[], tech_stack=[], projects=[], education=[], keywords=[], gaps=[]
    )
    jd_analysis = jd_analysis or JDAnalysis(
        required_skills=[],
        preferred_skills=[],
        experience_level=profile.experience_level or "fresher",
        role_type="software-engineer",
        keywords=[],
        topics=role.focus_areas,
    )

    return await get_prep_service().generate_personalized_program(
        user_id=user_id,
        profile=profile,
        company=company,
        role=role,
        resume_analysis=resume_analysis,
        jd_analysis=jd_analysis,
        total_weeks=program.total_weeks,
    )


@router.get("/programs", response_model=List[PrepProgram])
async def list_prep_programs(user_id: UUID = Depends(get_current_user_id)):
    """List all prep programs for the current user (newest first)."""
    return await get_prep_service().list_programs(user_id)


@router.get("/program", response_model=Optional[PrepProgram])
async def get_current_program(
    program_id: Optional[UUID] = None,
    user_id: UUID = Depends(get_current_user_id),
):
    """Get a selected program, or the user's most recent active one (null when none)."""
    return await get_prep_service().get_program(user_id, program_id=program_id)


@router.get("/program/{program_id}", response_model=PrepProgram)
async def get_program(program_id: UUID, user_id: UUID = Depends(get_current_user_id)):
    """Get a prep program by ID."""
    return await _get_owned_program(program_id, user_id)


@router.delete("/program/{program_id}", status_code=204)
def delete_program(program_id: UUID, user_id: UUID = Depends(get_current_user_id)) -> Response:
    if not get_prep_service().delete_program(program_id, user_id):
        raise HTTPException(status_code=404, detail="Program not found")
    return Response(status_code=204)


@router.get("/program/{program_id}/modules", response_model=List[PrepModule])
async def get_program_modules(
    program_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
):
    """Get all modules for a program."""
    await _get_owned_program(program_id, user_id)
    return await get_prep_service().get_modules(program_id)


@router.get("/modules/{module_id}")
async def get_module_with_questions(
    module_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
):
    """Get a module with its assigned questions."""
    prep_service = get_prep_service()
    module = await prep_service.get_module(module_id)
    if not module:
        raise HTTPException(status_code=404, detail="Module not found")
    await _get_owned_program(module.program_id, user_id)

    return await prep_service.get_module_with_questions(module_id)


@router.put("/modules/{module_id}/complete", response_model=PrepModule)
async def complete_module(
    module_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
):
    """Mark a module as completed and unlock the next week."""
    prep_service = get_prep_service()
    module = await prep_service.get_module(module_id)
    if not module:
        raise HTTPException(status_code=404, detail="Module not found")
    await _get_owned_program(module.program_id, user_id)

    completed = await prep_service.complete_module(module_id, user_id)
    if not completed:
        raise HTTPException(status_code=400, detail="Failed to complete module")
    return completed
