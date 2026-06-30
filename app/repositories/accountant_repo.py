"""Database repository for Accountant model queries.

This module provides data access functions for retrieving accountant records
from the database.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models import Accountant


async def get_accountant_by_email(db: AsyncSession, email: str) -> Accountant | None:
    """Retrieve an accountant by email address.

    Args:
        db: Async database session.
        email: Email address to search for.

    Returns:
        Accountant: Matching accountant record or None if not found.
    """
    q = select(Accountant).where(Accountant.email == email)
    r = await db.execute(q)
    return r.scalars().first()


async def get_accountant_by_id(db: AsyncSession, id: int) -> Accountant | None:
    """Retrieve an accountant by ID.

    Args:
        db: Async database session.
        id: Accountant ID to retrieve.

    Returns:
        Accountant: Matching accountant record or None if not found.
    """
    q = select(Accountant).where(Accountant.id == id)
    r = await db.execute(q)
    return r.scalars().first()
