from fastapi import APIRouter, Depends, HTTPException, status, Header
from fastapi.security import OAuth2PasswordBearer
from typing import Optional
from app.models.schemas import UserRegister, UserLogin, UserResponse, Token
from app.core.security import (
    verify_password, get_password_hash, create_access_token, decode_access_token,
    is_legacy_password_hash,
)
from app.core.database import db

router = APIRouter(prefix="/api/auth", tags=["Auth"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)

async def get_current_user(
    token: Optional[str] = Depends(oauth2_scheme),
    x_access_token: Optional[str] = Header(None)
) -> dict:
    auth_token = token or x_access_token

    if not auth_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated. Please sign in to access this feature.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_access_token(auth_token)
    if not payload or "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or invalid token. Please sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user_id = payload["sub"]
    user = await db.find_one("users", {"id": user_id})
    if not user:
        user = await db.find_one("users", {"_id": user_id})

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found. Please sign in again."
        )
    return user

@router.post("/register", response_model=Token)
async def register(payload: UserRegister):
    existing = await db.find_one("users", {"email": payload.email.lower()})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user_doc = {
        "email": payload.email.lower(),
        "password_hash": get_password_hash(payload.password),
        "full_name": payload.full_name
    }
    created = await db.insert_one("users", user_doc)
    user_id = str(created.get("id") or created.get("_id"))

    user_resp = UserResponse(
        id=user_id,
        email=created["email"],
        full_name=created["full_name"],
        created_at=created.get("created_at", "")
    )

    access_token = create_access_token(data={"sub": user_id, "email": created["email"]})
    return Token(access_token=access_token, token_type="bearer", user=user_resp)

@router.post("/login", response_model=Token)
async def login(payload: UserLogin):
    user = await db.find_one("users", {"email": payload.email.lower()})
    if not user or not verify_password(payload.password, user.get("password_hash", "")):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")

    # Accounts created before the BCrypt fix can sign in once and are then upgraded.
    if is_legacy_password_hash(user.get("password_hash", "")):
        await db.update_one("users", {"id": str(user.get("id") or user.get("_id"))}, {
            "password_hash": get_password_hash(payload.password)
        })

    user_id = str(user.get("id") or user.get("_id"))
    user_resp = UserResponse(
        id=user_id,
        email=user["email"],
        full_name=user["full_name"],
        created_at=user.get("created_at", "")
    )

    access_token = create_access_token(data={"sub": user_id, "email": user["email"]})
    return Token(access_token=access_token, token_type="bearer", user=user_resp)

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    user_id = str(current_user.get("id") or current_user.get("_id"))
    return UserResponse(
        id=user_id,
        email=current_user["email"],
        full_name=current_user["full_name"],
        created_at=current_user.get("created_at", "")
    )
