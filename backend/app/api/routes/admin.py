"""Administration endpoints. Authorization is mandatory for the entire router."""
import logging
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, EmailStr, Field, SecretStr

from app.api.deps import require_admin
from app.api.routes.prep import generate_for_user
from app.core.config import get_settings
from app.db.supabase import get_supabase_admin
from app.models.prep_program import PrepProgram, PrepProgramCreate
from app.models.progress import ProgressSummary
from app.services.prep_service import get_prep_service
from app.services.progress_service import get_progress_service

router = APIRouter(prefix='/admin', tags=['admin'], dependencies=[Depends(require_admin)])
logger = logging.getLogger(__name__)


class DirectoryUser(BaseModel):
    id: UUID
    email: str | None
    full_name: str | None
    created_at: datetime
    is_admin: bool


class NewUser(BaseModel):
    email: EmailStr
    password: SecretStr
    full_name: str = Field(min_length=1, max_length=150)


class UserReport(BaseModel):
    progress: ProgressSummary
    programs: list[PrepProgram]


class NewProgram(BaseModel):
    company_id: UUID
    role_id: UUID
    total_weeks: int = Field(default=8, ge=1, le=16)


def directory_user(user, name, admins):
    return DirectoryUser(id=user.id, email=user.email, full_name=name, created_at=user.created_at,
                         is_admin=UUID(str(user.id)) in admins)


@router.get('/users', response_model=list[DirectoryUser])
def list_users(page: int = Query(1, ge=1), per_page: int = Query(25, ge=1, le=100)):
    db = get_supabase_admin()
    users = db.auth.admin.list_users(page=page, per_page=per_page)
    if not users:
        return []
    profiles = db.table('profiles').select('id,full_name').in_('id', [str(u.id) for u in users]).execute()
    names = {p['id']: p['full_name'] for p in profiles.data}
    admins = get_settings().ADMIN_USER_IDS
    return [directory_user(u, names.get(str(u.id)), admins) for u in users]


@router.post('/users', response_model=DirectoryUser, status_code=201)
def add_user(body: NewUser, actor: UUID = Depends(require_admin)):
    password = body.password.get_secret_value()
    if len(password) < 8 or len(password) > 128 or not body.full_name.strip():
        raise HTTPException(422, 'Enter a name and a password between 8 and 128 characters')
    try:
        result = get_supabase_admin().auth.admin.create_user({
            'email': str(body.email), 'password': password, 'email_confirm': True,
            'user_metadata': {'full_name': body.full_name.strip()},
        })
    except Exception as exc:
        if getattr(exc, 'code', None) in ('email_exists', 'user_already_exists') or getattr(exc, 'status', None) == 422:
            raise HTTPException(422, 'Account could not be created. Check the email and password; the account may already exist.') from exc
        raise HTTPException(502, 'The authentication service could not create this account') from exc
    logger.info('Admin %s created user %s', actor, result.user.id)
    return directory_user(result.user, body.full_name.strip(), get_settings().ADMIN_USER_IDS)


@router.get('/users/{user_id}', response_model=UserReport)
async def user_report(user_id: UUID):
    profile = get_supabase_admin().table('profiles').select('id').eq('id', str(user_id)).execute()
    if not profile.data:
        raise HTTPException(404, 'User profile not found')
    return UserReport(progress=await get_progress_service().get_progress_summary(user_id),
                      programs=await get_prep_service().list_programs(user_id))


@router.post('/users/{user_id}/programs', response_model=PrepProgram, status_code=201)
async def create_program(user_id: UUID, body: NewProgram, actor: UUID = Depends(require_admin)):
    program = await generate_for_user(user_id, PrepProgramCreate(**body.model_dump()))
    logger.info('Admin %s generated program %s for user %s', actor, program.id, user_id)
    return program


@router.delete('/users/{user_id}', status_code=204)
def delete_user(user_id: UUID, actor: UUID = Depends(require_admin)) -> Response:
    if user_id == actor or user_id in get_settings().ADMIN_USER_IDS:
        raise HTTPException(403, 'Administrator accounts cannot be deleted here')
    try:
        get_supabase_admin().auth.admin.delete_user(str(user_id))
    except Exception as exc:
        if getattr(exc, 'status', None) == 404 or getattr(exc, 'code', None) == 'user_not_found':
            raise HTTPException(404, 'User not found') from exc
        raise HTTPException(502, 'The authentication service could not delete this account') from exc
    logger.info('Admin %s deleted user %s', actor, user_id)
    return Response(status_code=204)
