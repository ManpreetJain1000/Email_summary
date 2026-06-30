"""Business analytics and reporting endpoints.

This module provides analytics endpoints for firm-level and system-wide
reporting on email summaries with role-based access control.
"""

from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.auth import require_role
from app.db.session import get_db
from app.models import Firm, Client, EmailSummary, RoleEnum

router = APIRouter()


@router.get("/firm")
async def firm_report(
    current=Depends(require_role(RoleEnum.FIRM_ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """Get summary statistics for the current firm.

    Requires FIRM_ADMIN role or higher.

    Args:
        current: Current authenticated accountant (checked for FIRM_ADMIN+ role).
        db: Database session dependency.

    Returns:
        dict: Firm ID and count of email summaries for the firm.
    """
    q = (
        select(func.count(EmailSummary.id))
        .join(Client, EmailSummary.client_id == Client.id)
        .join(Firm, Client.firm_id == Firm.id)
        .where(Firm.id == current.firm_id)
    )
    summary_count = await db.scalar(q)
    return {
        "firm_id": current.firm_id,
        "summary_count": summary_count or 0,
    }


@router.get("/global")
async def global_report(
    _current=Depends(require_role(RoleEnum.SUPERUSER)),
    db: AsyncSession = Depends(get_db),
):
    """Get summary statistics for all firms (global report).

    Requires SUPERUSER role.

    Args:
        _current: Current authenticated accountant (checked for SUPERUSER role).
        db: Database session dependency.

    Returns:
        list[dict]: List of firm statistics including ID, name, and summary count.
    """
    q = (
        select(Firm.id, Firm.name, func.count(EmailSummary.id).label("summary_count"))
        .join(Client, Client.firm_id == Firm.id)
        .join(EmailSummary, EmailSummary.client_id == Client.id)
        .group_by(Firm.id, Firm.name)
    )
    results = await db.execute(q)
    return [
        {
            "firm_id": row.id,
            "firm_name": row.name,
            "summary_count": row.summary_count,
        }
        for row in results
    ]
