from fastapi import APIRouter, Depends, HTTPException
from psycopg.errors import UniqueViolation
from pwdlib import PasswordHash
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session

from db import get_session
from models import User, UserCreate, UserPublic

from sqlmodel import select

from models import LoginRequest, TokenResponse
from security import create_access_token, get_current_user



router = APIRouter(prefix="/auth", tags=["Auth"])
password_hasher = PasswordHash.recommended()
DUMMY_HASH = password_hasher.hash("dummy-value-for-login-check")

@router.post("/register", response_model=UserPublic, status_code=201)
def register_user(data: UserCreate, session: Session = Depends(get_session)):
    username = data.username.strip()
    if not username:
        raise HTTPException(status_code=422, detail="Username cannot be blank")

    password = data.password.get_secret_value()
    if not 15 <= len(password) <= 128:
        raise HTTPException(
            status_code=422,
            detail="Password must be 15 to 128 characters",
        )

    user = User(
        username=username,
        password_hash=password_hasher.hash(password),
    )
    session.add(user)

    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        if (
            isinstance(exc.orig, UniqueViolation)
            and exc.orig.diag.constraint_name == "uq_users_username"
        ):
            raise HTTPException(
                status_code=409, detail="Username already exists"
            ) from exc
        raise

    session.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, session: Session = Depends(get_session)):
    statement = select(User).where(User.username == data.username.strip())
    user = session.exec(statement).one_or_none()

    stored_hash = user.password_hash if user is not None else DUMMY_HASH
    password_ok = password_hasher.verify(
        data.password.get_secret_value(),
        stored_hash,
    )

    if user is None or not password_ok:
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return TokenResponse(access_token=create_access_token(user))


@router.get("/me", response_model=UserPublic)
def read_me(current_user: User = Depends(get_current_user)):
    return current_user

