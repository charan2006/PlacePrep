"""Company and role routes (public read-only + research-backed resolve/search)."""
from typing import List
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query

from app.db.supabase import get_supabase_admin
from app.models.ai import (
    CompanyResolveRequest,
    RoleResolveRequest,
    RoleSearchRequest,
)
from app.models.company import (
    Company,
    CompanySearchResult,
    Role,
    RoleSuggestion,
)
from app.services.research_service import get_research_service

router = APIRouter(prefix="/companies", tags=["companies"])


@router.get("", response_model=List[Company])
async def list_companies(
    active_only: bool = Query(True),
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0),
):
    """List all companies."""
    query = get_supabase_admin().table("companies").select("*")
    if active_only:
        query = query.eq("is_active", True)
    result = query.order("name").range(offset, offset + limit - 1).execute()
    return [Company(**c) for c in result.data]


@router.get("/search", response_model=List[Company])
async def search_companies(q: str = Query("", max_length=200)):
    """Fast local company name suggestions for the search bar."""
    return await get_research_service().search_companies(q)


@router.post("/resolve", response_model=CompanySearchResult)
async def resolve_company(payload: CompanyResolveRequest):
    """Verify any real-world company via web+LLM and save it if new."""
    try:
        company, research, is_new = await get_research_service().resolve_company(
            payload.name
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502, detail=f"Company research failed: {exc}"
        ) from exc
    return CompanySearchResult(company=company, research=research, is_new=is_new)


@router.post("/role-suggestions", response_model=List[RoleSuggestion])
async def suggest_roles(payload: RoleSearchRequest):
    """Search all roles for a company (DB catalog + live technical web research)."""
    company_name = payload.company_name or ""
    company_id = payload.company_id
    if company_id and not company_name:
        result = (
            get_supabase_admin()
            .table("companies")
            .select("name")
            .eq("id", str(company_id))
            .execute()
        )
        if result.data:
            company_name = result.data[0]["name"]

    # Free-text role search still works before a company is chosen
    # (generic technical roles); company-scoped when id/name provided.
    try:
        return await get_research_service().suggest_roles(
            company_name=company_name,
            query=payload.query,
            company_id=company_id,
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Role search failed: {exc}") from exc


@router.get("/{company_id}/roles", response_model=List[Role])
async def get_company_roles(company_id: UUID):
    """Get every role for a company."""
    result = (
        get_supabase_admin()
        .table("roles")
        .select("*")
        .eq("company_id", str(company_id))
        .order("title")
        .execute()
    )
    return [Role(**r) for r in result.data]


@router.get("/{company_id}/roles/search", response_model=List[RoleSuggestion])
async def search_company_roles(
    company_id: UUID,
    q: str = Query("", max_length=200),
):
    """Search every role for a company (full catalog + live technical research)."""
    company = (
        get_supabase_admin()
        .table("companies")
        .select("name")
        .eq("id", str(company_id))
        .limit(1)
        .execute()
    )
    company_name = company.data[0]["name"] if company.data else ""
    return await get_research_service().suggest_roles(
        company_name=company_name,
        query=q,
        company_id=company_id,
    )


@router.post("/roles/resolve", response_model=Role)
async def resolve_role(payload: RoleResolveRequest):
    """Create/fetch a free-text role and attach real-time technical focus areas."""
    try:
        return await get_research_service().resolve_role(
            company_id=payload.company_id,
            title=payload.title,
            level=payload.level,
            focus_areas=payload.focus_areas,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Role resolve failed: {exc}") from exc


@router.get("/slug/{slug}", response_model=Company)
async def get_company_by_slug(slug: str):
    """Get company by slug."""
    result = (
        get_supabase_admin()
        .table("companies")
        .select("*")
        .eq("slug", slug)
        .eq("is_active", True)
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Company not found")
    return Company(**result.data[0])


@router.get("/{company_id}", response_model=Company)
async def get_company(company_id: UUID):
    """Get company by ID."""
    result = (
        get_supabase_admin()
        .table("companies")
        .select("*")
        .eq("id", str(company_id))
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Company not found")
    return Company(**result.data[0])
