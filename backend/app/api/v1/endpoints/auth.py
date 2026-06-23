from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.base import get_db
from app.schemas.schemas import Token, UserLogin
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/login", response_model=Token, summary="Login and get JWT token")
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    return auth_service.login(db, credentials)
