"""Authentication and authorization endpoints and utilities.

This module provides JWT-based authentication with Bearer token support,
user authentication, role-based access control, and token creation.
"""

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import jwt, JWTError
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.db.session import get_db
from app.models import Accountant, RoleEnum
from app.repositories.accountant_repo import (
    get_accountant_by_email,
    get_accountant_by_id,
)
from app.schemas import Token

pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
router = APIRouter()
security = HTTPBearer()


class LoginIn(BaseModel):
    """Login request payload.

    Attributes:
        email: User email address.
        password: Plain-text password.
    """

    email: str
    password: str


async def authenticate(db: AsyncSession, email: str, password: str):
    """Verify email and password credentials.

    Args:
        db: Database session.
        email: Email address to authenticate.
        password: Plain-text password to verify.

    Returns:
        Accountant: Authenticated accountant object or None if credentials invalid.
    """
    acct = await get_accountant_by_email(db, email)
    if not acct:
        return None
    if not pwd_ctx.verify(password, acct.hashed_password):
        return None
    return acct


@router.post("/login", response_model=Token)
async def login(payload: LoginIn, db: AsyncSession = Depends(get_db)):
    """User login endpoint.

    Authenticates user credentials and returns a JWT access token.

    Args:
        payload: Login credentials (email and password).
        db: Database session dependency.

    Returns:
        Token: JWT access token for subsequent authenticated requests.

    Raises:
        HTTPException: If credentials are invalid (401 Unauthorized).
    """
    acct = await authenticate(db, payload.email, payload.password)
    if not acct:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials"
        )

    expire = datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    to_encode = {
        "sub": str(acct.id),
        "exp": int(expire.timestamp()),
        "role": acct.role.value,
    }
    token = jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return {"access_token": token, "token_type": "bearer"}


async def get_current_accountant(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
):
    """Extract and validate JWT from Bearer token.

    Args:
        credentials: HTTP Bearer token from Authorization header.
        db: Database session dependency.

    Returns:
        Accountant: Authenticated accountant object.

    Raises:
        HTTPException: If token is invalid or accountant not found (401 Unauthorized).
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    token = credentials.credentials
    try:
        payload = jwt.decode(
            token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM]
        )
        acct_id = int(payload.get("sub"))
    except (JWTError, Exception):
        raise credentials_exception

    acct = await get_accountant_by_id(db, acct_id)
    if acct is None:
        raise credentials_exception
    return acct


def require_role(min_role: RoleEnum):
    """Dependency factory for role-based access control.

    Args:
        min_role: Minimum required role for access.

    Returns:
        Callable: Dependency function that checks user role.

    Raises:
        HTTPException: If user role is insufficient (403 Forbidden).
    """

    async def _require(current: Accountant = Depends(get_current_accountant)):
        role_order = {
            RoleEnum.ACCOUNTANT: 1,
            RoleEnum.FIRM_ADMIN: 2,
            RoleEnum.SUPERUSER: 3,
        }
        if role_order[current.role] < role_order[min_role]:
            raise HTTPException(status_code=403, detail="Insufficient privileges")
        return current

    return _require
