import uuid
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import create_access_token, get_current_user
from app.models.db_models import Profile
from app.schemas.api_schemas import AuthTokenRequest, AuthTokenResponse

router = APIRouter()


@router.post("/token", response_model=AuthTokenResponse)
def issue_dev_token(body: AuthTokenRequest, db: Session = Depends(get_db)):
    """Issues a signed JWT for local/dev authentication or testing."""
    user = db.query(Profile).filter(Profile.email == body.email).first()
    if not user:
        user = Profile(
            id=str(uuid.uuid4()),
            email=body.email,
            full_name=body.full_name,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    token = create_access_token(user.id, user.email)
    return AuthTokenResponse(
        access_token=token,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
    )


@router.get("/me")
def get_me(user: Profile = Depends(get_current_user)):
    return {"id": user.id, "email": user.email, "full_name": user.full_name}
