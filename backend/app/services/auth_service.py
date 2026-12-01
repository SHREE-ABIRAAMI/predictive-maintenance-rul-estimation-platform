"""
Phase 7: Enterprise Authentication, RBAC & Audit Logging Service.
Implements RFC 7519 HS256 JWT tokens and PBKDF2-HMAC-SHA256 salted password hashing
with zero external crypto dependencies, plus database-backed user accounts and audit logs.
"""

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from enum import Enum
from typing import Any, Callable, Dict, Iterable, List, Optional
from fastapi import Depends, Header, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal, get_db
from app.models.entities import AuditLogRecord, UserRecord


class UserRole(str, Enum):
    OPERATOR = "OPERATOR"
    RELIABILITY_ENGINEER = "RELIABILITY_ENGINEER"
    CHIEF_ENGINEER = "CHIEF_ENGINEER"
    ADMIN = "ADMIN"


class AuthenticatedUser(BaseModel):
    username: str
    full_name: str
    role: UserRole
    is_authenticated: bool = True


DEFAULT_USERS = [
    ("chief_engineer", "Chief Maintenance Engineer", UserRole.CHIEF_ENGINEER.value, "PredictMaint!Chief2026"),
    ("reliability_eng", "Senior Reliability Engineer", UserRole.RELIABILITY_ENGINEER.value, "PredictMaint!Eng2026"),
    ("operator", "Fleet Operations Specialist", UserRole.OPERATOR.value, "PredictMaint!Ops2026"),
]


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def hash_password(password: str, salt: Optional[str] = None) -> str:
    salt_hex = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_hex.encode("utf-8"), 120_000)
    return f"pbkdf2_sha256${salt_hex}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algo, salt_hex, expected_hex = stored_hash.split("$", 2)
        if algo != "pbkdf2_sha256":
            return False
        candidate = hash_password(password, salt=salt_hex).split("$", 2)[2]
        return hmac.compare_digest(candidate, expected_hex)
    except Exception:
        return False


class AuthService:
    def __init__(self):
        self.secret_key = os.getenv("SECRET_KEY", "predictmaint-dev-secret-key-change-in-production")
        self.token_ttl_seconds = int(os.getenv("JWT_TTL_SECONDS", "28800"))

    @property
    def enforce_auth(self) -> bool:
        return os.getenv("ENFORCE_AUTH", "false").strip().lower() in ("1", "true", "yes")

    def create_access_token(self, user: UserRecord) -> str:
        now = int(time.time())
        header = {"alg": "HS256", "typ": "JWT"}
        payload = {
            "sub": user.username,
            "name": user.full_name,
            "role": user.role,
            "iat": now,
            "exp": now + self.token_ttl_seconds,
        }
        signing_input = (
            f"{_b64url_encode(json.dumps(header, separators=(',', ':')).encode())}."
            f"{_b64url_encode(json.dumps(payload, separators=(',', ':')).encode())}"
        )
        sig = hmac.new(
            self.secret_key.encode("utf-8"),
            signing_input.encode("utf-8"),
            hashlib.sha256,
        ).digest()
        return f"{signing_input}.{_b64url_encode(sig)}"

    def decode_token(self, token: str) -> Dict[str, Any]:
        parts = token.split(".")
        if len(parts) != 3:
            raise ValueError("Malformed JWT token")
        signing_input = f"{parts[0]}.{parts[1]}"
        expected_sig = hmac.new(
            self.secret_key.encode("utf-8"),
            signing_input.encode("utf-8"),
            hashlib.sha256,
        ).digest()
        actual_sig = _b64url_decode(parts[2])
        if not hmac.compare_digest(expected_sig, actual_sig):
            raise ValueError("Invalid JWT signature")
        payload = json.loads(_b64url_decode(parts[1]).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            raise ValueError("JWT token expired")
        return payload

    async def ensure_default_users(self, db: AsyncSession) -> None:
        for username, full_name, role, raw_pw in DEFAULT_USERS:
            res = await db.execute(select(UserRecord).where(UserRecord.username == username))
            if not res.scalars().first():
                db.add(
                    UserRecord(
                        username=username,
                        full_name=full_name,
                        role=role,
                        password_hash=hash_password(raw_pw),
                        is_active=True,
                    )
                )
        await db.commit()

    async def authenticate_user(self, db: AsyncSession, username: str, password: str) -> Optional[UserRecord]:
        await self.ensure_default_users(db)
        res = await db.execute(select(UserRecord).where(UserRecord.username == username))
        user = res.scalars().first()
        if not user or not user.is_active:
            return None
        if not verify_password(password, user.password_hash):
            return None
        return user

    async def record_audit(
        self,
        db: Optional[AsyncSession],
        actor_username: str,
        actor_role: str,
        action: str,
        resource: str,
        audit_status: str = "SUCCESS",
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        async def _write(session: AsyncSession):
            session.add(
                AuditLogRecord(
                    actor_username=actor_username,
                    actor_role=actor_role,
                    action=action,
                    resource=resource,
                    status=audit_status,
                    details=details or {},
                )
            )
            await session.commit()

        if db is not None:
            await _write(db)
        else:
            async with AsyncSessionLocal() as session:
                await _write(session)

    async def list_audit_logs(self, db: AsyncSession, limit: int = 100) -> List[Dict[str, Any]]:
        res = await db.execute(
            select(AuditLogRecord).order_by(desc(AuditLogRecord.created_at), desc(AuditLogRecord.id)).limit(limit)
        )
        return [
            {
                "id": r.id,
                "actor_username": r.actor_username,
                "actor_role": r.actor_role,
                "action": r.action,
                "resource": r.resource,
                "status": r.status,
                "details": r.details,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in res.scalars().all()
        ]


auth_service = AuthService()


async def get_optional_user(
    authorization: Optional[str] = Header(default=None),
) -> Optional[AuthenticatedUser]:
    """Parses Bearer token if supplied; raises 401 if malformed/expired."""
    if not authorization:
        if auth_service.enforce_auth:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required. Provide Bearer token.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return None

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header format.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = auth_service.decode_token(token)
        return AuthenticatedUser(
            username=payload["sub"],
            full_name=payload.get("name", payload["sub"]),
            role=UserRole(payload["role"]),
            is_authenticated=True,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or expired token: {e}",
            headers={"WWW-Authenticate": "Bearer"},
        )


def require_roles(*allowed_roles: UserRole) -> Callable:
    """
    FastAPI dependency enforcing RBAC:
    - If Bearer token is present, strictly validates role in allowed_roles (403 on mismatch).
    - If no Bearer token is present and ENFORCE_AUTH=true, returns 401.
    - If no Bearer token is present and ENFORCE_AUTH=false (dev/legacy tests), returns unauthenticated dev context.
    """
    allowed_set = {r.value for r in allowed_roles}

    async def _dependency(
        user: Optional[AuthenticatedUser] = Depends(get_optional_user),
        db: AsyncSession = Depends(get_db),
    ) -> AuthenticatedUser:
        if user is None:
            return AuthenticatedUser(
                username="dev-anonymous",
                full_name="Local Dev Context",
                role=UserRole.CHIEF_ENGINEER,
                is_authenticated=False,
            )

        if user.role.value not in allowed_set and user.role != UserRole.ADMIN:
            await auth_service.record_audit(
                db=db,
                actor_username=user.username,
                actor_role=user.role.value,
                action="RBAC_ACCESS_DENIED",
                resource=f"required_roles={sorted(allowed_set)}",
                audit_status="DENIED",
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user.role.value}' lacks permission. Required: {sorted(allowed_set)}",
            )
        return user

    return _dependency

