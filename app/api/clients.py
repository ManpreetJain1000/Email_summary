"""Client management and email summary endpoints.

This module provides endpoints for listing clients and retrieving/refreshing
their email thread summaries with role-based access control.
"""

from loguru import logger
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.auth import get_current_accountant
from app.db.session import get_db
from app.models import Client, Email, EmailSummary, RoleEnum
from app.schemas import ClientRead, SummaryRead
from app.services.cache_service import cache_service
from app.services.summary_service import SummaryService

router = APIRouter()


@router.get("", response_model=list[ClientRead])
async def list_clients(
    current=Depends(get_current_accountant), db: AsyncSession = Depends(get_db)
):
    """List clients accessible to the current user.

    SUPERUSER sees all clients; other roles see firm-scoped clients.

    Args:
        current: Current authenticated accountant.
        db: Database session dependency.

    Returns:
        list[ClientRead]: List of accessible client records.
    """
    if current.role == RoleEnum.SUPERUSER:
        q = select(Client)
    else:
        q = select(Client).where(Client.firm_id == current.firm_id)
    r = await db.execute(q)
    clients = r.scalars().all()
    return clients


@router.get("/{client_id}/summary", response_model=SummaryRead)
async def get_summary(
    client_id: int,
    current=Depends(get_current_accountant),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve or generate email summary for a client.

    Args:
        client_id: ID of the client to summarize.
        current: Current authenticated accountant.
        db: Database session dependency.

    Returns:
        SummaryRead: Summary content with metadata.

    Raises:
        HTTPException: 404 if client not found; 403 if unauthorized; 502 if generation fails.
    """
    logger.debug("get_summary called for client {} by {}", client_id, current.email)
    
    q = select(Client).where(Client.id == client_id)
    r = await db.execute(q)
    client = r.scalars().first()
    if not client:
        logger.warning("Client {} not found", client_id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Client not found"
        )
    if current.role != RoleEnum.SUPERUSER and client.firm_id != current.firm_id:
        logger.warning("Unauthorized access to client {} by {}", client_id, current.email)
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

    svc = SummaryService(db)
    try:
        logger.debug("Calling get_summary service for client {}", client_id)
        summary = await svc.get_summary(client_id)
        logger.debug("Summary service returned for client {}: actors={}", client_id, summary.get("actors"))
    except Exception as exc:
        logger.exception("Failed to get summary for client {}: {}", client_id, type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, 
            detail=f"Failed to generate summary: {type(exc).__name__}"
        ) from exc

    # count emails and get last refreshed
    email_count = await db.scalar(
        select(func.count(Email.id)).select_from(Email).where(Email.client_id == client_id)
    )
    last_refreshed = await db.scalar(
        select(EmailSummary.last_refreshed).where(EmailSummary.client_id == client_id)
    )

    logger.info("Summary returned for client {} with {} emails", client_id, email_count)
    return {
        "client_id": client_id,
        "email_count": email_count or 0,
        "last_refreshed": last_refreshed,
        "summary": summary,
    }


@router.post("/{client_id}/summary/refresh", response_model=SummaryRead)
async def refresh_summary(
    client_id: int,
    current=Depends(get_current_accountant),
    db: AsyncSession = Depends(get_db),
):
    """Force regeneration of email summary for a client.

    Invalidates cache and regenerates summary using current emails.

    Args:
        client_id: ID of the client to refresh.
        current: Current authenticated accountant.
        db: Database session dependency.

    Returns:
        dict: Newly generated summary content.

    Raises:
        HTTPException: 404 if client not found; 403 if unauthorized; 502 if generation fails.
    """
    q = select(Client).where(Client.id == client_id)
    r = await db.execute(q)
    client = r.scalars().first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    if current.role != RoleEnum.SUPERUSER and client.firm_id != current.firm_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    svc = SummaryService(db)
    # delete cache
    await cache_service.delete(f"summary:{client_id}")
    try:
        payload = await svc.generate_summary(client_id)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Failed to refresh summary") from exc

    email_count = await db.scalar(
        select(func.count(Email.id)).select_from(Email).where(Email.client_id == client_id)
    )
    last_refreshed = await db.scalar(
        select(EmailSummary.last_refreshed).where(EmailSummary.client_id == client_id)
    )

    return {
        "client_id": client_id,
        "email_count": email_count or 0,
        "last_refreshed": last_refreshed,
        "summary": payload,
    }
