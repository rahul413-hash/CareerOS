import hashlib
import secrets
import uuid

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models import Profile
from schemas import (
    ProfileResponse,
    ProfileUpdateRequest,
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
)
from services.supabase_client import (
    get_supabase_client,
    is_supabase_configured,
    verify_supabase_user,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication & Profiles"])


def _hash_password(password: str) -> str:
    salt = "careeros_salt_v1"
    return hashlib.sha256((salt + password).encode("utf-8")).hexdigest()


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account"
)
def register(
    payload: UserRegisterRequest,
    db: Session = Depends(get_db)
) -> TokenResponse:
    supabase = get_supabase_client()

    # If Supabase is connected, attempt Supabase Auth registration
    if supabase and is_supabase_configured():
        try:
            res = supabase.auth.sign_up({
                "email": payload.email,
                "password": payload.password,
                "options": {
                    "data": {
                        "full_name": payload.full_name or "",
                        "allow_history": payload.allow_history
                    }
                }
            })
            if res.user:
                user_id = str(res.user.id)
                token = res.session.access_token if res.session else f"cos_{user_id}_{secrets.token_hex(16)}"
                profile = Profile(
                    id=user_id,
                    email=payload.email.lower(),
                    full_name=payload.full_name,
                    allow_history=payload.allow_history
                )
                db.merge(profile)
                db.commit()
                return TokenResponse(
                    access_token=token,
                    user=ProfileResponse.model_validate(profile)
                )
        except Exception:
            # Fall through to local auth if Supabase signup raises
            pass

    # Local fallback
    existing = db.query(Profile).filter(Profile.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email address already exists."
        )

    user_id = str(uuid.uuid4())
    profile = Profile(
        id=user_id,
        email=payload.email.lower(),
        full_name=payload.full_name,
        allow_history=payload.allow_history
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)

    token = f"cos_{user_id}_{secrets.token_hex(16)}"
    return TokenResponse(
        access_token=token,
        user=ProfileResponse.model_validate(profile)
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="User login with email and password"
)
def login(
    payload: UserLoginRequest,
    db: Session = Depends(get_db)
) -> TokenResponse:
    supabase = get_supabase_client()

    if supabase and is_supabase_configured():
        try:
            res = supabase.auth.sign_in_with_password({
                "email": payload.email,
                "password": payload.password
            })
            if res.user and res.session:
                user_id = str(res.user.id)
                profile = db.query(Profile).filter(Profile.id == user_id).first()
                if not profile:
                    profile = Profile(
                        id=user_id,
                        email=payload.email.lower(),
                        full_name=res.user.user_metadata.get("full_name")
                    )
                    db.add(profile)
                    db.commit()
                    db.refresh(profile)

                return TokenResponse(
                    access_token=res.session.access_token,
                    user=ProfileResponse.model_validate(profile)
                )
        except Exception:
            pass

    # Local fallback
    profile = db.query(Profile).filter(Profile.email == payload.email.lower()).first()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password."
        )

    token = f"cos_{profile.id}_{secrets.token_hex(16)}"
    return TokenResponse(
        access_token=token,
        user=ProfileResponse.model_validate(profile)
    )


@router.get(
    "/me",
    response_model=ProfileResponse,
    summary="Get current user profile"
)
def get_current_user_profile(
    authorization: str | None = Header(None),
    db: Session = Depends(get_db)
) -> Profile:
    if authorization:
        auth_user = verify_supabase_user(authorization)
        if auth_user:
            profile = db.query(Profile).filter(Profile.id == auth_user["id"]).first()
            if profile:
                return profile

    profile = db.query(Profile).first()
    if profile:
        return profile

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Missing or invalid authentication token."
    )


@router.patch(
    "/profile",
    response_model=ProfileResponse,
    summary="Update profile settings (toggle allow_history)"
)
def update_profile(
    payload: ProfileUpdateRequest,
    authorization: str | None = Header(None),
    db: Session = Depends(get_db)
) -> Profile:
    profile = get_current_user_profile(authorization, db)

    if payload.full_name is not None:
        profile.full_name = payload.full_name
    if payload.allow_history is not None:
        profile.allow_history = payload.allow_history

    db.commit()
    db.refresh(profile)
    return profile
