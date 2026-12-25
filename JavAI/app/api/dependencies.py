from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from starlette import status

from app.core.config import settings
from app.db.database import SessionLocal
from app.models.user import User


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


db_dependency = Annotated[Session, Depends(get_db)]

oauth2_bearer = OAuth2PasswordBearer(tokenUrl='auth/login')


def get_current_user(token: Annotated[str, Depends(oauth2_bearer)], db: db_dependency):
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        user_id: int = payload.get("id")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Ανεπιτυχής ταυτοποίηση."
            )
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Ανεπιτυχής ταυτοποίηση."
        )

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Ανεπιτυχής ταυτοποίηση."
        )

    return user


user_dependency = Annotated[User, Depends(get_current_user)]


def get_current_admin(current_user: user_dependency):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Απαιτείται πρόσβαση διαχειριστή."
        )
    return current_user


admin_dependency = Annotated[User, Depends(get_current_admin)]


def get_current_student(current_user: user_dependency):
    if current_user.role != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Απαιτείται πρόσβαση μαθητή."
        )
    return current_user


student_dependency = Annotated[User, Depends(get_current_student)]


def get_current_professor(current_user: user_dependency):
    if current_user.role != "professor":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Απαιτείται πρόσβαση καθηγητή."
        )
    return current_user


professor_dependency = Annotated[User, Depends(get_current_professor)]


def get_assigned_professor(professor: professor_dependency):
    if professor.taught_class is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Δεν έχετε αντιστοιχιστεί ακόμα σε τάξη. Επικοινωνήστε με τον διαχειριστή."
        )
    return professor


assigned_professor_dependency = Annotated[User, Depends(get_assigned_professor)]
