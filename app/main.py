"""FastAPI application factory and health check endpoint.

This module creates and configures the main FastAPI application instance,
includes all API routers, and provides health check functionality.
"""

from fastapi import FastAPI
from app.api.router import router as api_router
from app.core.config import settings

app = FastAPI(title=settings.PROJECT_NAME)
app.include_router(api_router, prefix="/api")


@app.get("/healthz")
async def health():
    """Health check endpoint for monitoring and orchestration.

    Returns:
        dict: A dictionary with status information.
    """
    return {"status": "ok"}
