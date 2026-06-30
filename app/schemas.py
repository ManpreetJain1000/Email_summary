"""Pydantic schemas for request/response validation.

This module defines data validation schemas used for JSON serialization
and API request/response handling.
"""

from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from datetime import datetime


class Token(BaseModel):
    """JWT token response schema.

    Attributes:
        access_token: JWT token string for bearer authentication.
        token_type: Token type (always 'bearer').
    """

    access_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    """JWT token claims payload.

    Attributes:
        sub: Subject (user ID) encoded in the token.
        exp: Expiration timestamp.
    """

    sub: int
    exp: int


class FirmRead(BaseModel):
    """Firm data read schema.

    Attributes:
        id: Firm ID.
        name: Firm name.
    """

    id: int
    name: str

    class Config:
        """Pydantic config for ORM mode."""

        orm_mode = True


class AccountantCreate(BaseModel):
    """Accountant creation request schema.

    Attributes:
        name: Accountant's full name.
        email: Email address for login.
        password: Plain-text password (will be hashed).
    """

    name: str
    email: EmailStr
    password: str


class AccountantRead(BaseModel):
    """Accountant data read schema.

    Attributes:
        id: Accountant ID.
        name: Accountant's full name.
        email: Email address.
        role: User role (ACCOUNTANT, FIRM_ADMIN, SUPERUSER).
    """

    id: int
    name: str
    email: EmailStr
    role: str

    class Config:
        """Pydantic config for ORM mode."""

        orm_mode = True


class ClientRead(BaseModel):
    """Client data read schema.

    Attributes:
        id: Client ID.
        name: Client's display name.
        email: Client email address.
    """

    id: int
    name: str
    email: EmailStr

    class Config:
        """Pydantic config for ORM mode."""

        orm_mode = True


class EmailRead(BaseModel):
    """Email message read schema.

    Attributes:
        id: Email ID.
        client_id: Associated client ID.
        accountant_id: Associated accountant ID (if applicable).
        sender: Sender email address.
        receiver: Recipient email address.
        subject: Email subject line.
        body: Email message body.
        sent_at: Email timestamp.
    """

    id: int
    client_id: int
    accountant_id: Optional[int]
    sender: str
    receiver: str
    subject: Optional[str]
    body: str
    sent_at: datetime

    class Config:
        """Pydantic config for ORM mode."""

        orm_mode = True


class SummaryPayload(BaseModel):
    """Email summary content schema.

    Attributes:
        actors: List of people involved in the email thread.
        concluded_discussions: Topics that have been resolved.
        open_action_items: Outstanding tasks and follow-ups.
    """

    actors: List[str]
    concluded_discussions: List[str]
    open_action_items: List[str]


class SummaryRead(BaseModel):
    """Email summary with metadata read schema.

    Attributes:
        client_id: Associated client ID.
        email_count: Number of emails in the thread.
        last_refreshed: Timestamp of summary generation.
        summary: Actual summary content.
    """

    client_id: int
    email_count: int
    last_refreshed: Optional[datetime]
    summary: SummaryPayload
