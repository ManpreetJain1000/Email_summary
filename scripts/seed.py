"""Database seeding script for development and testing.

This script populates the database with sample data including a firm,
accountants, clients, and example emails.
"""

import asyncio
import os
import sys
from datetime import datetime, timedelta, timezone
from passlib.context import CryptContext
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

# Ensure project root is on sys.path when running as a script
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from app.core.config import settings
from app.db.base import Base
from app.models import Firm, Accountant, Client, Email, RoleEnum

pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")


async def seed():
    """Seed the database with comprehensive test data.

    Creates multiple firms, accountants with all roles, clients, and
    email threads for testing role-based access, firm isolation, and
    summary generation.
    """
    DATABASE_URL = (
        settings.DATABASE_URL.replace("+psycopg2", "+asyncpg")
        if "+psycopg2" in settings.DATABASE_URL
        else settings.DATABASE_URL
    )
    engine = create_async_engine(DATABASE_URL, future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    AsyncSessionLocal = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    async with AsyncSessionLocal() as session:
        # Clear existing test data
        await session.execute(delete(Email))
        await session.execute(delete(Client))
        await session.execute(delete(Accountant))
        await session.execute(delete(Firm))
        await session.commit()
        await session.begin()

        AsyncSessionLocal = sessionmaker(
            engine, class_=AsyncSession, expire_on_commit=False
        )
        async with AsyncSessionLocal() as session:
            # Clear existing test data (safe for dev/test only)
            await session.execute(delete(Email))
            await session.execute(delete(Client))
            await session.execute(delete(Accountant))
            await session.execute(delete(Firm))
            await session.commit()
            await session.begin()

            now = datetime.now(timezone.utc)

            # ----------------- FIRM 1: Acme Accounting -----------------
            firm1 = Firm(name="Acme Accounting")
            session.add(firm1)
            await session.flush()

            # multiple accountants so threads show many actors
            a1 = Accountant(
                name="Alice Johnson",
                email="testuser_accountant01@gmail.com",
                hashed_password=pwd.hash("password123"),
                role=RoleEnum.ACCOUNTANT,
                firm_id=firm1.id,
            )
            a2 = Accountant(
                name="Bob Smith",
                email="testuser_accountant02@gmail.com",
                hashed_password=pwd.hash("password123"),
                role=RoleEnum.ACCOUNTANT,
                firm_id=firm1.id,
            )
            a3 = Accountant(
                name="Diana Cooper",
                email="testuser_firmadmin03@gmail.com",
                hashed_password=pwd.hash("password123"),
                role=RoleEnum.FIRM_ADMIN,
                firm_id=firm1.id,
            )
            session.add_all([a1, a2, a3])
            await session.flush()

            c1 = Client(name="TechStart Inc", email="contact@techstart.io", firm_id=firm1.id)
            c2 = Client(name="RetailCorp LLC", email="accounting@retailcorp.com", firm_id=firm1.id)
            c3 = Client(name="FinanceHub Co", email="finance@financehub.net", firm_id=firm1.id)
            session.add_all([c1, c2, c3])
            await session.flush()

            # TechStart - multi-accountant thread (Alice & Bob participate)
            emails = []
            emails.append(
                Email(
                    client_id=c1.id,
                    accountant_id=a1.id,
                    sender=a1.email,
                    receiver=c1.email,
                    subject="Q1 tax checklist",
                    body="Hi team, please send Q1 reports and payroll exports.",
                    sent_at=now - timedelta(days=14),
                )
            )
            emails.append(
                Email(
                    client_id=c1.id,
                    accountant_id=None,
                    sender=c1.email,
                    receiver=a1.email,
                    subject="Re: Q1 tax checklist",
                    body="We attached the revenue report; payroll follows.",
                    sent_at=now - timedelta(days=13),
                )
            )
            emails.append(
                Email(
                    client_id=c1.id,
                    accountant_id=a2.id,
                    sender=a2.email,
                    receiver=c1.email,
                    subject="Follow up - receipts",
                    body="Adding receipts and confirming a1's notes.",
                    sent_at=now - timedelta(days=12),
                )
            )
            emails.append(
                Email(
                    client_id=c1.id,
                    accountant_id=a1.id,
                    sender=a1.email,
                    receiver=c1.email,
                    subject="Final steps",
                    body="Received payroll; preparing filing.",
                    sent_at=now - timedelta(days=10),
                )
            )
            session.add_all(emails)
            await session.flush()

            # RetailCorp - short exchange
            session.add_all(
                [
                    Email(
                        client_id=c2.id,
                        accountant_id=a3.id,
                        sender=a3.email,
                        receiver=c2.email,
                        subject="Year-end reconciliation",
                        body="Please provide bank statements for 2025.",
                        sent_at=now - timedelta(days=7),
                    ),
                    Email(
                        client_id=c2.id,
                        accountant_id=None,
                        sender=c2.email,
                        receiver=a3.email,
                        subject="Re: Year-end reconciliation",
                        body="Sent bank statements.",
                        sent_at=now - timedelta(days=6),
                    ),
                ]
            )
            await session.flush()

            # FinanceHub - longer thread with alternating accountants and client
            thread = []
            for i in range(8):
                thread.append(
                    Email(
                        client_id=c3.id,
                        accountant_id=(a1.id if i % 3 == 0 else (a2.id if i % 3 == 1 else None)),
                        sender=(a1.email if i % 3 == 0 else (a2.email if i % 3 == 1 else c3.email)),
                        receiver=(c3.email if i % 3 != 2 else a1.email),
                        subject=f"Audit follow-up {i+1}",
                        body=f"Message {i+1} about audit items and action points.",
                        sent_at=now - timedelta(days=20 - i),
                    )
                )
            session.add_all(thread)
            await session.flush()

            # ----------------- FIRM 2: Global Tax Services -----------------
            firm2 = Firm(name="Global Tax Services")
            session.add(firm2)
            await session.flush()

            b1 = Accountant(
                name="Charlie Brown",
                email="testuser_accountant04@gmail.com",
                hashed_password=pwd.hash("password123"),
                role=RoleEnum.ACCOUNTANT,
                firm_id=firm2.id,
            )
            b2 = Accountant(
                name="Elena Rodriguez",
                email="testuser_firmadmin05@gmail.com",
                hashed_password=pwd.hash("password123"),
                role=RoleEnum.FIRM_ADMIN,
                firm_id=firm2.id,
            )
            session.add_all([b1, b2])
            await session.flush()

            g1 = Client(name="International Trade Co", email="accounts@intltrade.com", firm_id=firm2.id)
            g2 = Client(name="Manufacturing Plus", email="finance@mfgplus.io", firm_id=firm2.id)
            session.add_all([g1, g2])
            await session.flush()

            # International Trade - multi-accountant participation with cross posts
            session.add_all(
                [
                    Email(
                        client_id=g1.id,
                        accountant_id=b1.id,
                        sender=b1.email,
                        receiver=g1.email,
                        subject="International compliance",
                        body="Please provide foreign transaction logs and exchange rates.",
                        sent_at=now - timedelta(days=9),
                    ),
                    Email(
                        client_id=g1.id,
                        accountant_id=None,
                        sender=g1.email,
                        receiver=b1.email,
                        subject="Re: International compliance",
                        body="Sending the report today.",
                        sent_at=now - timedelta(days=8),
                    ),
                    Email(
                        client_id=g1.id,
                        accountant_id=b2.id,
                        sender=b2.email,
                        receiver=g1.email,
                        subject="Compliance follow-up",
                        body="Following up and copying internal reviewer.",
                        sent_at=now - timedelta(days=6),
                    ),
                ]
            )
            await session.flush()

            # ----------------- FIRM 3: Enterprise Advisors (for reporting scale) -----------------
            firm3 = Firm(name="Enterprise Advisors")
            session.add(firm3)
            await session.flush()

            cpa1 = Accountant(
                name="Irene Adler",
                email="testuser_accountant06@gmail.com",
                hashed_password=pwd.hash("password123"),
                role=RoleEnum.ACCOUNTANT,
                firm_id=firm3.id,
            )
            cpa2 = Accountant(
                name="Jack Turner",
                email="testuser_firmadmin07@gmail.com",
                hashed_password=pwd.hash("password123"),
                role=RoleEnum.FIRM_ADMIN,
                firm_id=firm3.id,
            )
            session.add_all([cpa1, cpa2])
            await session.flush()

            e1 = Client(name="Enterprise One", email="hello@enterpriseone.com", firm_id=firm3.id)
            e2 = Client(name="Enterprise Two", email="contact@enterprisetwo.com", firm_id=firm3.id)
            e3 = Client(name="Retail Local", email="retail@local.com", firm_id=firm3.id)
            session.add_all([e1, e2, e3])
            await session.flush()

            # Create multiple small threads to increase per-firm summary counts
            for client in (e1, e2, e3):
                session.add_all(
                    [
                        Email(
                            client_id=client.id,
                            accountant_id=cpa1.id,
                            sender=cpa1.email,
                            receiver=client.email,
                            subject="Monthly check-in",
                            body="Please send monthly P&L and bank statements.",
                            sent_at=now - timedelta(days=5),
                        ),
                        Email(
                            client_id=client.id,
                            accountant_id=None,
                            sender=client.email,
                            receiver=cpa1.email,
                            subject="Re: Monthly check-in",
                            body="Attached reports for the month.",
                            sent_at=now - timedelta(days=4),
                        ),
                    ]
                )
            await session.flush()

            # ----------------- SUPERUSERS -----------------
            su1 = Accountant(
                name="Frank Wilson",
                email="testuser_superuser08@gmail.com",
                hashed_password=pwd.hash("superpass123"),
                role=RoleEnum.SUPERUSER,
                firm_id=firm1.id,
            )
            su2 = Accountant(
                name="Grace Lee",
                email="testuser_superuser09@gmail.com",
                hashed_password=pwd.hash("superpass123"),
                role=RoleEnum.SUPERUSER,
                firm_id=firm2.id,
            )
            session.add_all([su1, su2])
            await session.flush()

            await session.commit()

            # Print a concise seeded-data summary for QA
            print("=" * 60)
            print("✅ DATABASE SEEDED: Expanded test dataset")
            print("=" * 60)
            print("\nTEST CREDENTIALS:\n")
            print("Acme (Firm 1):")
            print("  testuser_accountant01@gmail.com / password123")
            print("  testuser_accountant02@gmail.com / password123")
            print("  testuser_firmadmin03@gmail.com / password123")
            print("Global Tax (Firm 2):")
            print("  testuser_accountant04@gmail.com / password123")
            print("  testuser_firmadmin05@gmail.com / password123")
            print("Enterprise Advisors (Firm 3):")
            print("  testuser_accountant06@gmail.com / password123")
            print("  testuser_firmadmin07@gmail.com / password123")
            print("Superusers:")
            print("  testuser_superuser08@gmail.com / superpass123")
            print("  testuser_superuser09@gmail.com / superpass123")
            print("\nSUMMARY (approx):")
            print("  Firms: 3")
            print("  Accountants: multiple per firm + 2 superusers")
            print("  Clients: multiple across firms (including empty and multi-thread)")
            print("  Several threads include multiple accountants as senders — ideal for actor extraction tests")
            print("=" * 60)

if __name__ == "__main__":
    asyncio.run(seed())