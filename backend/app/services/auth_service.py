"""Authentication and authorization service for RailOpt AI."""

import base64
import hashlib
import hmac
import json
import time
from typing import Optional, Dict, Any
from datetime import datetime, timezone, timedelta
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from backend.app.core.config import settings
from backend.app.core.security import verify_password, hash_password
from backend.app.database.session import get_db
from backend.app.models.user import User
from backend.app.models.role import Role
from backend.app.schemas.auth import TokenPayload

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


class AuthService:
    @staticmethod
    def seed_default_roles_and_users(db: Session) -> None:
        """Seeds standard railway operation roles and initial controller account."""
        roles = {
            "CONTROLLER": "Section Controller with schedule authorization rights",
            "OPERATOR": "Operations dispatcher and track occupancy reviewer",
            "AUDITOR": "Read-only auditor for safety compliance",
            "ADMIN": "System administrator",
        }

        role_objs = {}
        for rname, rdesc in roles.items():
            r = db.query(Role).filter(Role.name == rname).first()
            if not r:
                r = Role(name=rname, description=rdesc)
                db.add(r)
                db.flush()
            role_objs[rname] = r

        # Ensure default controller user exists
        controller = db.query(User).filter(User.username == "controller_01").first()
        if not controller:
            controller = User(
                username="controller_01",
                email="controller.dli@railopt.local",
                hashed_password=hash_password("railopt123"),
                full_name="Northern Corridor Section Controller 01",
                role_id=role_objs["CONTROLLER"].id,
                is_active=True,
                is_superuser=False,
            )
            db.add(controller)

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


def get_current_user(
    auth_creds: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
    db: Session = Depends(get_db),
) -> User:
    """FastAPI dependency to authenticate requests.
    Supports Bearer tokens and gracefully allows simulated dev credentials.
    """
    AuthService.seed_default_roles_and_users(db)

    if not auth_creds or not auth_creds.credentials:
        # Development fallback: return standard controller user
        controller = db.query(User).filter(User.username == "controller_01").first()
        if controller:
            return controller
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization Bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )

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
