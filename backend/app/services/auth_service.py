"""Authentication and authorization service for RailOpt AI."""

import base64
import hashlib
import hmac
import json
import os
import time
from typing import Optional, Dict, Any, Callable
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from backend.app.core.config import settings
from backend.app.core.security import verify_password, hash_password
from backend.app.database.session import get_db
from backend.app.models.user import User
from backend.app.models.role import Role
from backend.app.models.audit_log import AuditLog

security_bearer = HTTPBearer(auto_error=False)


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(s: str) -> bytes:
    padding = "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(s + padding)


def create_access_token(data: Dict[str, Any], expires_minutes: Optional[int] = None) -> str:
    """Generates standard HS256 JWT token without external dependencies."""
    exp_mins = expires_minutes or settings.ACCESS_TOKEN_EXPIRE_MINUTES
    now = int(time.time())
    exp = now + (exp_mins * 60)

    header = {"alg": "HS256", "typ": "JWT"}
    payload = {**data, "iat": now, "exp": exp}

    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))

    msg = f"{header_b64}.{payload_b64}".encode("utf-8")
    sig = hmac.new(settings.SECRET_KEY.encode("utf-8"), msg, hashlib.sha256).digest()
    sig_b64 = _b64url_encode(sig)

    return f"{header_b64}.{payload_b64}.{sig_b64}"


def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    """Validates and decodes HS256 JWT token."""
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None

        header_b64, payload_b64, sig_b64 = parts
        msg = f"{header_b64}.{payload_b64}".encode("utf-8")
        expected_sig = hmac.new(settings.SECRET_KEY.encode("utf-8"), msg, hashlib.sha256).digest()
        provided_sig = _b64url_decode(sig_b64)

        if not hmac.compare_digest(expected_sig, provided_sig):
            return None

        payload_bytes = _b64url_decode(payload_b64)
        payload = json.loads(payload_bytes.decode("utf-8"))

        now = int(time.time())
        if "exp" in payload and payload["exp"] < now:
            return None

        return payload
    except Exception:
        return None


def record_audit_log(
    db: Session,
    action: str,
    entity_type: str,
    entity_id: Optional[str] = None,
    user_id: Optional[int] = None,
    details: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
) -> AuditLog:
    """Persists an audit trail entry for critical data ingestion and RBAC actions."""
    log = AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details or {},
        ip_address=ip_address,
    )
    db.add(log)
    db.flush()
    return log


class AuthService:
    @staticmethod
    def seed_default_roles_and_users(db: Session) -> None:
        """Seeds standard railway operation roles and initial accounts across all 4 RBAC roles."""
        roles = {
            "CONTROLLER": "Section Controller with schedule review and dataset approval rights",
            "OPERATOR": "Operations dispatcher with dataset upload and track inspection rights",
            "AUDITOR": "Read-only auditor for safety compliance and ingestion history",
            "ADMIN": "System administrator with full data source and configuration rights",
        }

        role_objs = {}
        for rname, rdesc in roles.items():
            r = db.query(Role).filter(Role.name == rname).first()
            if not r:
                r = Role(name=rname, description=rdesc)
                db.add(r)
                db.flush()
            role_objs[rname] = r

        default_demo_pwd = os.getenv("RAILOPT_DEMO_PASSWORD", "railopt123")
        seed_users = [
            {
                "username": "controller_01",
                "email": "controller.dli@railopt.local",
                "full_name": "Northern Corridor Section Controller 01",
                "role": "CONTROLLER",
                "is_superuser": False,
            },
            {
                "username": "admin_01",
                "email": "admin@railopt.local",
                "full_name": "RailOpt Platform Administrator",
                "role": "ADMIN",
                "is_superuser": True,
            },
            {
                "username": "operator_01",
                "email": "operator.dli@railopt.local",
                "full_name": "Corridor Operations Dispatcher 01",
                "role": "OPERATOR",
                "is_superuser": False,
            },
            {
                "username": "auditor_01",
                "email": "auditor@railopt.local",
                "full_name": "Railway Safety Compliance Auditor",
                "role": "AUDITOR",
                "is_superuser": False,
            },
        ]

        created_any = False
        for udata in seed_users:
            existing = db.query(User).filter(User.username == udata["username"]).first()
            if not existing:
                u = User(
                    username=udata["username"],
                    email=udata["email"],
                    hashed_password=hash_password(default_demo_pwd),
                    full_name=udata["full_name"],
                    role_id=role_objs[udata["role"]].id,
                    is_active=True,
                    is_superuser=udata["is_superuser"],
                )
                db.add(u)
                created_any = True

        if created_any:
            db.commit()
        else:
            db.commit()

    @staticmethod
    def authenticate_user(username: str, password: str, db: Session) -> Optional[User]:
        AuthService.seed_default_roles_and_users(db)
        user = db.query(User).filter(User.username == username).first()
        if not user or not user.is_active:
            return None
        if not verify_password(password, user.hashed_password):
            return None
        return user


auth_service = AuthService()


def _resolve_token_user(auth_creds: Optional[HTTPAuthorizationCredentials], db: Session) -> Optional[User]:
    if not auth_creds or not auth_creds.credentials:
        return None
    payload = decode_access_token(auth_creds.credentials)
    if not payload or "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user = db.query(User).filter(User.username == payload["sub"]).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account inactive or not found",
        )
    return user


def get_current_user(
    auth_creds: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
    db: Session = Depends(get_db),
) -> User:
    """FastAPI dependency to authenticate requests (with dev fallback for Phase 3 compatibility)."""
    AuthService.seed_default_roles_and_users(db)
    user = _resolve_token_user(auth_creds, db)
    if user:
        return user

    controller = db.query(User).filter(User.username == "controller_01").first()
    if controller:
        return controller
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Missing Authorization Bearer token",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_strict_current_user(
    auth_creds: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
    db: Session = Depends(get_db),
) -> User:
    """Strict FastAPI dependency requiring a valid Bearer JWT token (no dev fallback)."""
    AuthService.seed_default_roles_and_users(db)
    user = _resolve_token_user(auth_creds, db)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required: provide a valid Bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require_roles(*allowed_roles: str) -> Callable[..., User]:
    """Explicit RBAC dependency enforcing role membership on protected endpoints."""
    allowed_set = {r.upper() for r in allowed_roles}

    def _role_checker(current_user: User = Depends(get_strict_current_user)) -> User:
        role_name = current_user.role.name.upper() if current_user.role else ""
        if role_name not in allowed_set:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions: role '{role_name or 'NONE'}' is not authorized. Required: {sorted(allowed_set)}",
            )
        return current_user

    return _role_checker
