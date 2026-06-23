from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.models import User
from app.core.security import verify_password, create_access_token
from app.schemas.schemas import UserLogin, Token


def login(db: Session, credentials: UserLogin) -> Token:
    user = db.query(User).filter(User.email == credentials.email).first()

    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token = create_access_token(
        data={"sub": str(user.id), "role": user.role.value}
    )
    return Token(access_token=token)
