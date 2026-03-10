"""
CestaRadar – FastAPI application entry point.

Configures CORS, lifespan events, and error handlers.
"""

import logging
import os
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from api.routes import router
from database.connection import engine
from database.models import Base

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create tables on startup."""
    logger.info("Creating database tables (if not exist)…")
    Base.metadata.create_all(bind=engine)
    logger.info("API startup complete ✓")
    yield
    logger.info("API shutdown.")


app = FastAPI(
    title="CestaRadar API",
    description=(
        "API para monitoramento de preços da cesta básica no Brasil. "
        "Fornece dados de preços, produtos, supermercados e análises."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(router, prefix="", tags=["CestaRadar"])


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Erro interno do servidor. Tente novamente."},
    )


@app.get("/", tags=["Health"])
async def root():
    """Health-check endpoint."""
    return {
        "service": "CestaRadar API",
        "version": "1.0.0",
        "status": "online",
    }
