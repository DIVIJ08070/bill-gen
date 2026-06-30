"""FastAPI application entry point."""
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from src.api.v1 import api_router
from src.core.config import settings
from src.core.database import init_db
from src.middleware.cors import setup_cors


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure storage directories exist.
    os.makedirs(os.path.join(settings.storage_dir, "invoices"), exist_ok=True)
    os.makedirs(os.path.join(settings.storage_dir, "logos"), exist_ok=True)
    # Create tables for first-run / dev. Use Alembic for production migrations.
    await init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Billing backend API — auth, customers, products, invoices (with PDF), "
        "payments, subscription plans & subscriptions, company profile, and "
        "dashboard analytics."
    ),
    lifespan=lifespan,
)

setup_cors(app)
app.include_router(api_router)


@app.get("/", tags=["Health"])
async def root():
    return {"name": settings.app_name, "version": settings.app_version, "docs": "/docs"}


@app.get("/health", tags=["Health"])
async def health():
    return JSONResponse({"status": "ok"})
