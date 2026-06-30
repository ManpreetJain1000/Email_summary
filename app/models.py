"""SQLAlchemy ORM models for the email summarization system.

This module defines database models for firms, accountants, clients,
emails, and email summaries with relationships and constraints.
"""

import enum
from typing import Any

from sqlalchemy import (
    Column,
    Enum,
    ForeignKey,
    Integer,
    Index,
    String,
    Text,
    DateTime,
    func as sqlalchemy_func,
)
from sqlalchemy.orm import relationship

from app.db.base import Base

func: Any = sqlalchemy_func


class RoleEnum(str, enum.Enum):
    """Enumeration of user role types in the system.

    Attributes:
        ACCOUNTANT: Standard accountant with firm-level access.
        FIRM_ADMIN: Firm administrator with reporting capabilities.
        SUPERUSER: System administrator with global access.
    """

    ACCOUNTANT = "ACCOUNTANT"
    FIRM_ADMIN = "FIRM_ADMIN"
    SUPERUSER = "SUPERUSER"


class Firm(Base):
    """Represents an accounting firm.

    A firm groups accountants and their associated clients for
    multi-tenant account management.

    Attributes:
        id: Primary key.
        name: Firm's display name.
        created_at: Timestamp of record creation.
        updated_at: Timestamp of last update.
        accountants: Relationship to associated Accountant records.
        clients: Relationship to associated Client records.
    """

    __tablename__ = "firms"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    accountants = relationship("Accountant", back_populates="firm")
    clients = relationship("Client", back_populates="firm")


class Accountant(Base):
    """Represents an accountant user in the system.

    Attributes:
        id: Primary key.
        firm_id: Foreign key to associated Firm.
        name: Accountant's display name.
        email: Unique email address used for login.
        hashed_password: Bcrypt-hashed password.
        role: User role (ACCOUNTANT, FIRM_ADMIN, or SUPERUSER).
        created_at: Timestamp of record creation.
        updated_at: Timestamp of last update.
        firm: Relationship to parent Firm.
        emails: Relationship to Email records authored by this accountant.
    """

    __tablename__ = "accountants"

    id = Column(Integer, primary_key=True, index=True)
    firm_id = Column(
        Integer, ForeignKey("firms.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False, unique=True, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(Enum(RoleEnum), nullable=False, default=RoleEnum.ACCOUNTANT)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    firm = relationship("Firm", back_populates="accountants")
    emails = relationship("Email", back_populates="accountant")


class Client(Base):
    """Represents a client of a firm.

    Attributes:
        id: Primary key.
        firm_id: Foreign key to associated Firm.
        name: Client's display name.
        email: Unique email address for the client.
        created_at: Timestamp of record creation.
        updated_at: Timestamp of last update.
        firm: Relationship to parent Firm.
        emails: Relationship to Email records involving this client.
        summary: Relationship to a single EmailSummary record.
    """

    __tablename__ = "clients"

    id = Column(Integer, primary_key=True, index=True)
    firm_id = Column(
        Integer, ForeignKey("firms.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False, unique=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    firm = relationship("Firm", back_populates="clients")
    emails = relationship("Email", back_populates="client")
    summary = relationship("EmailSummary", back_populates="client", uselist=False)


class Email(Base):
    """Represents an email message in a client's thread.

    Attributes:
        id: Primary key.
        client_id: Foreign key to associated Client.
        accountant_id: Optional foreign key to the sending Accountant.
        sender: Email address of the sender.
        receiver: Email address of the recipient.
        subject: Email subject line.
        body: Email message body.
        sent_at: Timestamp when the email was sent.
        client: Relationship to associated Client.
        accountant: Relationship to associated Accountant (if applicable).
    """

    __tablename__ = "emails"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(
        Integer,
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    accountant_id = Column(
        Integer,
        ForeignKey("accountants.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    sender = Column(String(255), nullable=False)
    receiver = Column(String(255), nullable=False)
    subject = Column(String(512), nullable=True)
    body = Column(Text, nullable=False)
    sent_at = Column(DateTime(timezone=True), nullable=False, index=True)

    client = relationship("Client", back_populates="emails")
    accountant = relationship("Accountant", back_populates="emails")

    __table_args__ = (Index("ix_emails_client_sent_at", "client_id", "sent_at"),)


class EmailSummary(Base):
    """Stores encrypted AI-generated summary of a client's emails.

    Attributes:
        id: Primary key.
        client_id: Foreign key to associated Client (unique).
        encrypted_summary: Fernet-encrypted JSON summary.
        email_count: Number of emails summarized.
        last_refreshed: Timestamp of summary generation/update.
        created_at: Timestamp of record creation.
        updated_at: Timestamp of last update.
        client: Relationship to associated Client.
    """

    __tablename__ = "email_summaries"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(
        Integer,
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    encrypted_summary = Column(Text, nullable=False)
    email_count = Column(Integer, nullable=False, default=0)
    last_refreshed = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    client = relationship("Client", back_populates="summary")
