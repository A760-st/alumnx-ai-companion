import time
import uuid
from collections import defaultdict
from typing import Dict, List, Optional
from fastapi import Depends, HTTPException, Header, Request, status
from jose import JWTError, jwt
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.core.database import get_db
from app.models.db_models import Profile

settings = get_settings()

# Simple in-memory sliding-window rate limiter
_rate_limit_store: Dict[str, List[float]] = defaultdict(list)


def check_rate_limit(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    window_start = now - 60.0
    timestamps = [t for t in _rate_limit_store[client_ip] if t > window_start]
    if len(timestamps) >= settings.rate_limit_per_minute:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again shortly.",
        )
    timestamps.append(now)
    _rate_limit_store[client_ip] = timestamps


def create_access_token(user_id: str, email: str) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "iat": int(time.time()),
        "exp": int(time.time()) + 86400 * 7,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def get_current_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> Profile:
    """
    Validates Bearer JWT (Supabase or local dev JWT).
    In development mode without a token, falls back to a deterministic demo user
    if explicitly requested via X-Demo-User or missing auth in dev, or rejects in prod.
    """
    if not authorization or not authorization.startswith("Bearer "):
        if settings.app_env == "development":
            demo_email = "demo@alumnx.ai"
            user = db.query(Profile).filter(Profile.email == demo_email).first()
            if not user:
                user = Profile(
                    id=str(uuid.uuid5(uuid.NAMESPACE_DNS, demo_email)),
                    email=demo_email,
                    full_name="Alumnx Demo User",
                )
                db.add(user)
                db.commit()
                db.refresh(user)
            return user
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header",
        )

    token = authorization.split(" ", 1)[1].strip()
    try:
        # Support both Supabase JWT and local HS256 JWT
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=["HS256"],
            options={"verify_aud": False},
        )
        user_id: Optional[str] = payload.get("sub")
        email: Optional[str] = payload.get("email")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token payload")
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        )

    user = db.query(Profile).filter(Profile.id == user_id).first()
    if not user:
        user = Profile(
            id=user_id,
            email=email or f"{user_id}@alumnx.ai",
            full_name=payload.get("full_name", "Alumnx User"),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user
