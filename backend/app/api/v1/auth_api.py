"""
Phase 7: Authentication, RBAC & Audit Log REST API.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.entities import UserRecord
from app.services.auth_service import (
    AuthenticatedUser,
    UserRole,
    auth_service,
    get_optional_user,
    hash_password,
    require_roles,
)

auth_router = APIRouter(prefix="/api/v1/auth", tags=["Enterprise Security, RBAC & Audit"])


class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterUserRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    full_name: str = Field(min_length=2, max_length=128)
    password: str = Field(min_length=8, max_length=128)
    role: UserRole = UserRole.OPERATOR


@auth_router.get("/status")
async def auth_status(user: Optional[AuthenticatedUser] = Depends(get_optional_user)):
    return {
        "enforce_auth": auth_service.enforce_auth,
        "authenticated": bool(user and user.is_authenticated),
        "current_user": user.model_dump() if user else None,
        "roles": [r.value for r in UserRole],
    }


@auth_router.post("/login")
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    user = await auth_service.authenticate_user(db, req.username, req.password)
    if not user:
        await auth_service.record_audit(
            db=db,
            actor_username=req.username,
            actor_role="UNKNOWN",
            action="LOGIN_FAILED",
            resource="/api/v1/auth/login",
            audit_status="DENIED",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    token = auth_service.create_access_token(user)
    await auth_service.record_audit(
        db=db,
        actor_username=user.username,
        actor_role=user.role,
        action="LOGIN",
        resource="/api/v1/auth/login",
        audit_status="SUCCESS",
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": auth_service.token_ttl_seconds,
        "user": {
            "username": user.username,
            "full_name": user.full_name,
            "role": user.role,
        },
    }


@auth_router.post("/register")
async def register_user(
    req: RegisterUserRequest,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_roles(UserRole.CHIEF_ENGINEER, UserRole.ADMIN)),
):
    await auth_service.ensure_default_users(db)
    existing = await db.execute(select(UserRecord).where(UserRecord.username == req.username))
    if existing.scalars().first():
        raise HTTPException(status_code=409, detail=f"Username '{req.username}' already exists")

    record = UserRecord(
        username=req.username,
        full_name=req.full_name,
        role=req.role.value,
        password_hash=hash_password(req.password),
        is_active=True,
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)

    await auth_service.record_audit(
        db=db,
        actor_username=current_user.username,
        actor_role=current_user.role.value,
        action="USER_CREATED",
        resource=f"/api/v1/auth/users/{record.username}",
        audit_status="SUCCESS",
        details={"role": record.role},
    )
    return {
        "username": record.username,
        "full_name": record.full_name,
        "role": record.role,
        "is_active": record.is_active,
    }


@auth_router.get("/me")
async def get_me(current_user: Optional[AuthenticatedUser] = Depends(get_optional_user)):
    if not current_user:
        return {
            "username": "dev-anonymous",
            "full_name": "Local Dev Context",
            "role": UserRole.CHIEF_ENGINEER.value,
            "is_authenticated": False,
        }
    return current_user.model_dump()


@auth_router.get("/users")
async def list_users(
    db: AsyncSession = Depends(get_db),
    _user: AuthenticatedUser = Depends(require_roles(UserRole.CHIEF_ENGINEER, UserRole.ADMIN)),
):
    await auth_service.ensure_default_users(db)
    res = await db.execute(select(UserRecord).order_by(UserRecord.id))
    return {
        "users": [
            {
                "id": u.id,
                "username": u.username,
                "full_name": u.full_name,
                "role": u.role,
                "is_active": u.is_active,
            }
            for u in res.scalars().all()
        ]
    }


@auth_router.get("/audit-logs")
async def get_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    _user: AuthenticatedUser = Depends(
        require_roles(UserRole.RELIABILITY_ENGINEER, UserRole.CHIEF_ENGINEER, UserRole.ADMIN)
    ),
):
    logs = await auth_service.list_audit_logs(db=db, limit=limit)
    return {"audit_logs": logs, "count": len(logs)}

