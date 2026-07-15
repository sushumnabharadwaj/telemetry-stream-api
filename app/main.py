import logging
import sys
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import engine
from app.models import Base
from app.routes.telemetry import router as telemetry_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger("telemetry-stream-api")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Handles application startup and shutdown events.
    Creates necessary database tables on startup.
    """
    logger.info("Initializing database tables...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database initialization complete.")
    yield
    logger.info("Shutting down database connection engine...")
    await engine.dispose()
    logger.info("Shutdown sequence complete.")

# Initialize FastAPI App
app = FastAPI(
    title="Telemetry Stream API",
    description="Secure, production-ready distributed log and telemetry ingestion pipeline.",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configurations
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Router
app.include_router(telemetry_router, prefix="/api/v1")

@app.get("/health", status_code=200, summary="Check API Health Status")
async def health_check():
    """
    Simple health check endpoint for monitoring tools.
    """
    return {"status": "healthy", "service": "telemetry-stream-api"}
