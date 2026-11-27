"""Authentication routes."""
import logging
from typing import Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr

from app.api.deps import get_current_user_id
from app.core.config import get_settings
from app.db.supabase import get_supabase, get_supabase_admin
from app.models.profile import Profile, ProfileUpdate

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr
    redirect_to: Optional[str] = None


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


class ResetPasswordRequest(BaseModel):
    access_token: str
    new_password: str


class AuthResponse(BaseModel):
    user: dict
    session: dict
    profile: Optional[Profile] = None


def _to_dict(value: Any) -> dict:
    """Best-effort conversion of Supabase auth models to plain dicts."""
    if value is None:
        return {}
    if hasattr(value, "model_dump"):
        return value.model_dump()
    if hasattr(value, "dict"):
        return value.dict()
    if isinstance(value, dict):
        return value
    return dict(getattr(value, "__dict__", {}))


def _get_profile(user_id: str, email: Optional[str] = None) -> Optional[Profile]:
    result = get_supabase_admin().table("profiles").select("*").eq("id", user_id).execute()
    if result.data:
        profile = Profile(**result.data[0])
        profile.email = email
        profile.is_admin = profile.id in get_settings().ADMIN_USER_IDS
        return profile
    return None


def _get_user_email(user_id: str) -> Optional[str]:
    try:
        response = get_supabase_admin().auth.admin.get_user_by_id(user_id)
        user = getattr(response, "user", response)
        return getattr(user, "email", None) or (
            user.get("email") if isinstance(user, dict) else None
        )
    except Exception:
        return None


@router.post("/register", response_model=AuthResponse)
async def register(request: RegisterRequest):
    """Register a new user."""
    if len(request.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")

    try:
        result = get_supabase().auth.sign_up(
            {
                "email": request.email,
                "password": request.password,
                "options": {
                    "data": {"full_name": request.full_name} if request.full_name else {}
                },
            }
        )
    except Exception as exc:
        logger.warning("Registration failed: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not result.user:
        raise HTTPException(status_code=400, detail="Registration failed")

    # The profile row is created by a database trigger, but give it a moment to
    # exist before returning so the client does not need a second request.
    profile = _get_profile(result.user.id, getattr(result.user, "email", None))
    return AuthResponse(
        user=_to_dict(result.user),
        session=_to_dict(result.session),
        profile=profile,
    )


@router.post("/login", response_model=AuthResponse)
async def login(request: LoginRequest):
    """Login user."""
    try:
        result = get_supabase().auth.sign_in_with_password(
            {"email": request.email, "password": request.password}
        )
    except Exception as exc:
        logger.info("Login failed for %s: %s", request.email, exc)
        raise HTTPException(status_code=401, detail="Invalid email or password") from exc

    if not result.user or not result.session:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    return AuthResponse(
        user=_to_dict(result.user),
        session=_to_dict(result.session),
        profile=_get_profile(result.user.id),
    )


@router.post("/logout")
async def logout():
    """Logout user (JWT sessions are closed client-side)."""
    return {"message": "Logged out successfully"}


@router.post("/refresh", response_model=AuthResponse)
async def refresh_session(request: RefreshRequest):
    """Exchange a refresh token for a new session."""
    try:
        result = get_supabase().auth.refresh_session(request.refresh_token)
    except Exception as exc:
        logger.info("Token refresh failed: %s", exc)
        raise HTTPException(status_code=401, detail="Session expired") from exc

    if not result.user or not result.session:
        raise HTTPException(status_code=401, detail="Session expired")

    return AuthResponse(
        user=_to_dict(result.user),
        session=_to_dict(result.session),
        profile=_get_profile(result.user.id),
    )


@router.post("/forgot-password")
async def forgot_password(request: ForgotPasswordRequest):
    """Send a password reset email (always responds generically)."""
    try:
        options = {"redirect_to": request.redirect_to} if request.redirect_to else None
        get_supabase().auth.reset_password_email(request.email, options)
    except Exception as exc:
        # Do not reveal whether the email exists.
        logger.info("Password reset requested for %s: %s", request.email, exc)
    return {"message": "If an account exists for that email, a reset link is on its way."}


@router.post("/change-password")
async def change_password(
    request: ChangePasswordRequest,
    user_id: UUID = Depends(get_current_user_id),
):
    """Change the password after verifying the current one."""
    if len(request.new_password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")

    admin = get_supabase_admin()
    try:
        response = admin.auth.admin.get_user_by_id(str(user_id))
        user = getattr(response, "user", response)
        email = getattr(user, "email", None)
        if not email and isinstance(user, dict):
            email = user.get("email")
        if not email:
            raise ValueError("Email not found for user")
        get_supabase().auth.sign_in_with_password(
            {"email": email, "password": request.current_password}
        )
    except Exception as exc:
        logger.info("Password change verification failed: %s", exc)
        raise HTTPException(status_code=400, detail="Current password is incorrect") from exc

    try:
        admin.auth.admin.update_user_by_id(
            str(user_id), {"password": request.new_password}
        )
    except Exception as exc:
        logger.error("Password update failed: %s", exc)
        raise HTTPException(status_code=400, detail="Failed to update password") from exc

    return {"message": "Password updated successfully"}


@router.post("/reset-password")
async def reset_password(request: ResetPasswordRequest):
    """Reset a password using a recovery token from the reset email."""
    if len(request.new_password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")

    try:
        result = get_supabase().auth.get_user(request.access_token)
    except Exception as exc:
        logger.info("Invalid recovery token: %s", exc)
        raise HTTPException(status_code=401, detail="Reset link is invalid or expired") from exc

    if not result.user:
        raise HTTPException(status_code=401, detail="Reset link is invalid or expired")

    try:
        get_supabase_admin().auth.admin.update_user_by_id(
            result.user.id, {"password": request.new_password}
        )
    except Exception as exc:
        logger.error("Password reset failed: %s", exc)
        raise HTTPException(status_code=400, detail="Failed to reset password") from exc

    return {"message": "Password reset successfully"}


@router.get("/me", response_model=Profile)
async def get_current_user(user_id: UUID = Depends(get_current_user_id)):
    """Get current user profile."""
    profile = _get_profile(str(user_id), _get_user_email(str(user_id)))
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


@router.put("/me", response_model=Profile)
async def update_profile(
    updates: ProfileUpdate,
    user_id: UUID = Depends(get_current_user_id),
):
    """Update current user profile."""
    update_data = updates.model_dump(exclude_unset=True)
    admin = get_supabase_admin()

    if update_data:
        admin.table("profiles").update(update_data).eq("id", str(user_id)).execute()

    profile = _get_profile(str(user_id), _get_user_email(str(user_id)))
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_account(user_id: UUID = Depends(get_current_user_id)):
    """Permanently delete the current user and their data."""
    try:
        get_supabase_admin().auth.admin.delete_user(str(user_id))
    except Exception as exc:
        logger.error("Failed to delete user %s: %s", user_id, exc)
        raise HTTPException(status_code=400, detail="Failed to delete account") from exc
