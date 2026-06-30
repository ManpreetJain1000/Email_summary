"""Integration tests for client summary caching and refresh behavior."""

import asyncio
from datetime import datetime, timezone

import pytest
from httpx import AsyncClient
from passlib.context import CryptContext
from sqlalchemy import delete

from app.main import app
from app.db.session import AsyncSessionLocal
from app.models import Accountant, Client, Email, EmailSummary, Firm, RoleEnum
from app.services.cache_service import cache_service

pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")


@pytest.fixture
async def test_client_data():
    async with AsyncSessionLocal() as db:
        firm = Firm(name="Test Firm Summary")
        db.add(firm)
        await db.flush()

        accountant = Accountant(
            name="Refresh Admin",
            email="refresh-admin@example.com",
            hashed_password=pwd_ctx.hash("password"),
            role=RoleEnum.FIRM_ADMIN,
            firm_id=firm.id,
        )
        db.add(accountant)
        await db.flush()

        client = Client(
            name="Refresh Client",
            email="refresh-client@example.com",
            firm_id=firm.id,
        )
        db.add(client)
        await db.flush()

        emails = [
            Email(
                client_id=client.id,
                sender=accountant.email,
                receiver=client.email,
                subject="Initial message",
                body="Please provide receipts.",
                sent_at=datetime.now(timezone.utc),
            ),
            Email(
                client_id=client.id,
                sender=client.email,
                receiver=accountant.email,
                subject="Re: Initial message",
                body="Receipts attached.",
                sent_at=datetime.now(timezone.utc),
            ),
        ]
        db.add_all(emails)
        await db.commit()

        try:
            yield {
                "firm": firm,
                "accountant": accountant,
                "client": client,
                "initial_email_count": len(emails),
            }
        finally:
            await cache_service.delete(f"summary:{client.id}")
            await db.execute(delete(EmailSummary).where(EmailSummary.client_id == client.id))
            await db.execute(delete(Email).where(Email.client_id == client.id))
            await db.execute(delete(Client).where(Client.id == client.id))
            await db.execute(delete(Accountant).where(Accountant.id == accountant.id))
            await db.execute(delete(Firm).where(Firm.id == firm.id))
            await db.commit()


async def get_auth_token(email: str, password: str) -> str:
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/login", json={"email": email, "password": password}
        )
        response.raise_for_status()
        return response.json()["access_token"]


@pytest.mark.asyncio
async def test_refresh_summary_updates_email_count_and_last_refreshed(test_client_data):
    token = await get_auth_token(test_client_data["accountant"].email, "password")
    headers = {"Authorization": f"Bearer {token}"}
    client_id = test_client_data["client"].id

    async with AsyncClient(app=app, base_url="http://test") as api_client:
        first_response = await api_client.get(
            f"/api/clients/{client_id}/summary", headers=headers
        )
        assert first_response.status_code == 200

        first_data = first_response.json()
        assert first_data["email_count"] == test_client_data["initial_email_count"]
        assert first_data["last_refreshed"] is not None
        assert first_data["summary"]["actors"]

        await asyncio.sleep(1)

        async with AsyncSessionLocal() as db:
            new_email = Email(
                client_id=client_id,
                sender=test_client_data["client"].email,
                receiver=test_client_data["accountant"].email,
                subject="Follow-up",
                body="Please confirm the final numbers.",
                sent_at=datetime.now(timezone.utc),
            )
            db.add(new_email)
            await db.commit()

        refresh_response = await api_client.post(
            f"/api/clients/{client_id}/summary/refresh", headers=headers
        )
        assert refresh_response.status_code == 200

        refreshed_data = refresh_response.json()
        assert refreshed_data["email_count"] == test_client_data["initial_email_count"] + 1
        assert refreshed_data["last_refreshed"] is not None
        assert refreshed_data["last_refreshed"] != first_data["last_refreshed"]
        assert refreshed_data["summary"]["actors"]

        cached = await cache_service.get(f"summary:{client_id}")
        assert cached is not None
        assert cached["actors"] == refreshed_data["summary"]["actors"]
