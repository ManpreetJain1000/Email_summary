"""Main API router aggregating all sub-routers.

This module combines authentication, client management, and reporting
routes under the /api prefix.
"""

from fastapi import APIRouter
from app.api import auth, clients, reports

router = APIRouter()
router.include_router(auth.router, prefix="", tags=["auth"])
router.include_router(clients.router, prefix="/clients", tags=["clients"])
router.include_router(reports.router, prefix="/reports", tags=["reports"])
